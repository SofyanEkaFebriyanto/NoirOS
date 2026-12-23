import re, os, zipfile, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------- parse sprite ----------
SRC = '/home/hatch/workspace/scratch/noiros/noir-assistant-app/app/src/main/java/id/noirstudio/assistant/NoirSprite.kt'
text = open(SRC).read()
pal_section = text[text.index('PALETTE'):text.index('PIXELS')]
pal = [int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{8})', pal_section)]
pix_m = re.search(r'PIXELS = byteArrayOf\((.*?)\)', text, re.S)
pix = [int(x) for x in re.findall(r'-?\d+', pix_m.group(1))]
W, H = 48, 99
sprite = Image.new('RGBA', (W, H))
sp = sprite.load()
for y in range(H):
    for x in range(W):
        argb = pal[pix[y*W + x]]
        sp[x, y] = ((argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF, (argb >> 24) & 0xFF)

SCALE = 10
sprite_big = sprite.resize((W*SCALE, H*SCALE), Image.NEAREST)

# ---------- layout ----------
FW, FH = 1080, 2338
GOLD = (232, 184, 75)
GOLD_DIM = (180, 140, 55)
SX = (FW - W*SCALE)//2
SY = 420
CX, CY = FW//2, SY + H*SCALE//2   # glow center

# glow layer (radial gold gradient)
yy, xx = np.mgrid[0:FH, 0:FW]
dist = np.sqrt((xx - CX)**2 + (yy - CY)**2)
R = 520
alpha = np.clip(1 - dist/R, 0, 1) ** 2 * 90
glow_arr = np.zeros((FH, FW, 4), dtype=np.uint8)
glow_arr[..., 0] = GOLD[0]; glow_arr[..., 1] = GOLD[1]; glow_arr[..., 2] = GOLD[2]
glow_arr[..., 3] = alpha.astype(np.uint8)
glow = Image.fromarray(glow_arr, 'RGBA')

# text layer (NoirOS + NOIR STUDIO), drawn once at full alpha
font_big = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 130)
font_small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 42)
text_layer = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
td = ImageDraw.Draw(text_layer)
# NoirOS
s = 'NoirOS'
bb = td.textbbox((0, 0), s, font=font_big)
tw, th = bb[2]-bb[0], bb[3]-bb[1]
td.text(((FW-tw)//2 - bb[0], 1520 - bb[1]), s, font=font_big, fill=GOLD + (255,))
# NOIR STUDIO letter-spaced
sub = 'NOIR STUDIO'
tracking = 18
widths = [td.textlength(ch, font=font_small) for ch in sub]
total = sum(widths) + tracking*(len(sub)-1)
x = (FW - total)//2
y_sub = 1700
for ch, w in zip(sub, widths):
    td.text((x, y_sub), ch, font=font_small, fill=GOLD_DIM + (255,))
    x += w + tracking

BAR_X, BAR_Y, BAR_W, BAR_H = (FW-360)//2, 1860, 360, 6

def compose(sprite_alpha, text_alpha, glow_mult, bar_frac):
    frame = Image.new('RGB', (FW, FH), (0, 0, 0))
    # glow
    g = glow.copy()
    ga = np.array(g)
    ga[..., 3] = (ga[..., 3].astype(np.float32) * glow_mult * sprite_alpha).astype(np.uint8)
    frame = Image.alpha_composite(frame.convert('RGBA'), Image.fromarray(ga, 'RGBA'))
    # sprite
    s = sprite_big.copy()
    sa = np.array(s)
    sa[..., 3] = (sa[..., 3].astype(np.float32) * sprite_alpha).astype(np.uint8)
    layer = Image.new('RGBA', (FW, FH), (0, 0, 0, 0))
    layer.paste(Image.fromarray(sa, 'RGBA'), (SX, SY))
    frame = Image.alpha_composite(frame, layer)
    # text
    t = text_layer.copy()
    ta = np.array(t)
    ta[..., 3] = (ta[..., 3].astype(np.float32) * text_alpha).astype(np.uint8)
    frame = Image.alpha_composite(frame, Image.fromarray(ta, 'RGBA'))
    # loading bar
    d = ImageDraw.Draw(frame)
    d.rectangle([BAR_X, BAR_Y, BAR_X+BAR_W, BAR_Y+BAR_H], fill=(42, 42, 42))
    if bar_frac > 0:
        d.rectangle([BAR_X, BAR_Y, BAR_X + int(BAR_W*bar_frac), BAR_Y+BAR_H], fill=GOLD)
    return frame.convert('RGB')

# ---------- frames ----------
out = '/home/hatch/workspace/scratch/noiros/bootanim-v2/bootanim'
os.makedirs(out + '/part0', exist_ok=True)
os.makedirs(out + '/part1', exist_ok=True)

# part0: 16 frames fade-in, text staggered in second half
for i in range(16):
    sa = min(1.0, i/11)
    ta = max(0.0, min(1.0, (i-8)/7))
    compose(sa, ta, 1.0, 0.0).save(f'{out}/part0/{i:03d}.png')
# part1: 24 frames loop, bar fills, gentle breathe on glow+text
for i in range(24):
    breathe = 0.92 + 0.08*(0.5 + 0.5*math.sin(2*math.pi*i/24))
    compose(1.0, breathe, breathe, (i+1)/24).save(f'{out}/part1/{i:03d}.png')

with open(out + '/desc.txt', 'w') as f:
    f.write('1080 2338 30\np 1 0 part0 #000000\np 0 0 part1 #000000\n')

# zip with STORED entries (bootanimation requirement)
zpath = '/home/hatch/workspace/scratch/noiros/bootanim-v2/noiros-bootanimation-v2.zip'
with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_STORED) as z:
    z.write(out + '/desc.txt', 'desc.txt')
    for part in ('part0', 'part1'):
        for fn in sorted(os.listdir(out + '/' + part)):
            z.write(f'{out}/{part}/{fn}', f'{part}/{fn}')
print('zip:', zpath, os.path.getsize(zpath), 'bytes')
