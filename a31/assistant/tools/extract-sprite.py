#!/usr/bin/env python3
"""Rebuild the Noir pixel sprite (48x99, <=28 colors) from the source asset.

Source: ~/workspace/avatars/saved/noir-pixelart.webp (1600x1600, white bg).
The original noirSprites.js (48x99, 28-color palette) was lost with the
noir-studio repo; this regenerates the same shape of data from the same
character asset: palette + indexed pixels, embedded as Kotlin code, no
runtime image dependency.

Steps: tight bbox of non-white pixels -> fit into 48x99 preserving aspect
(nearest neighbour) -> reserve 1 palette slot for the eye blue (median cut
would otherwise drown the small blue eye area) -> quantize the rest to
27 colors -> near-white becomes transparent -> emit NoirSprite.kt with
full + blink (eyes closed) pixel arrays.
"""
from PIL import Image

SRC = "/home/hatch/workspace/avatars/saved/noir-pixelart.webp"
OUT_KT = "/home/hatch/workspace/scratch/noiros/noir-assistant-app/app/src/main/java/id/noirstudio/assistant/NoirSprite.kt"
OUT_PREVIEW = "/home/hatch/workspace/scratch/noiros/noir-assistant-app/tools/sprite-preview.png"
OUT_PREVIEW_BLINK = "/home/hatch/workspace/scratch/noiros/noir-assistant-app/tools/sprite-preview-blink.png"

W, H = 48, 99
MAX_COLORS = 28
WHITE_T = 235  # channel threshold for "background white" -> transparent

def is_blue(r, g, b):
    return b > 120 and (b - r) > 40 and (b - g) > 15

def is_white(r, g, b):
    return r >= WHITE_T and g >= WHITE_T and b >= WHITE_T

im = Image.open(SRC).convert("RGB")
px = im.load()
w, h = im.size

minx, miny, maxx, maxy = w, h, -1, -1
for y in range(0, h, 2):
    for x in range(0, w, 2):
        r, g, b = px[x, y]
        if not is_white(r, g, b):
            minx, miny, maxx, maxy = min(minx, x), min(miny, y), max(maxx, x), max(maxy, y)
print(f"source {w}x{h} bbox {maxx-minx+1}x{maxy-miny+1} ratio {(maxx-minx+1)/(maxy-miny+1):.3f} (target {W/H:.3f})")

crop = im.crop((minx, miny, maxx + 1, maxy + 1))
scale = min(W / crop.width, H / crop.height)
nw, nh = max(1, round(crop.width * scale)), max(1, round(crop.height * scale))
small = crop.resize((nw, nh), Image.NEAREST)
canvas = Image.new("RGB", (W, H), (255, 255, 255))
canvas.paste(small, ((W - nw) // 2, (H - nh) // 2))
print(f"resized to {nw}x{nh}, offset ({(W-nw)//2},{(H-nh)//2})")

# eye blue: average of blue-ish pixels in the 48x99 canvas
cp = canvas.load()
blues = [(cp[x, y]) for y in range(H) for x in range(W) if is_blue(*cp[x, y])]
if blues:
    er = sum(c[0] for c in blues) // len(blues)
    eg = sum(c[1] for c in blues) // len(blues)
    eb = sum(c[2] for c in blues) // len(blues)
else:
    er, eg, eb = 0xA9, 0xC6, 0xE8
print(f"eye-blue sampled from {len(blues)} px: #{er:02X}{eg:02X}{eb:02X}")

# quantize non-blue, non-white pixels to 27 colors
work = canvas.copy()
wp = work.load()
for y in range(H):
    for x in range(W):
        if is_blue(*wp[x, y]) or is_white(*wp[x, y]):
            wp[x, y] = (255, 0, 255)  # marker: excluded from quantization
q = work.quantize(colors=MAX_COLORS - 1, method=Image.Quantize.MEDIANCUT)
pal = q.getpalette()[:(MAX_COLORS - 1) * 3]
palette_rgb = [(pal[i*3], pal[i*3+1], pal[i*3+2]) for i in range(MAX_COLORS - 1)]
EYE_IDX = MAX_COLORS - 1
palette_rgb.append((er, eg, eb))

def nearest(r, g, b):
    best, bd = 0, 1 << 62
    for i, (pr, pg, pb) in enumerate(palette_rgb[:MAX_COLORS - 1]):
        d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
        if d < bd:
            best, bd = i, d
    return best

idx = []
for y in range(H):
    for x in range(W):
        r, g, b = cp[x, y]
        if is_white(r, g, b):
            idx.append(0)  # placeholder, replaced by transparent index below
        elif is_blue(r, g, b):
            idx.append(EYE_IDX)
        else:
            idx.append(nearest(r, g, b))

# transparent: first palette entry that is near-white; force entry 0 to white
argb = []
for i, (r, g, b) in enumerate(palette_rgb):
    argb.append(0xFF000000 | (r << 16) | (g << 8) | b)
# entry 0 is reserved as transparent
argb[0] = 0x00000000
trans_idx = 0
pix = bytes((trans_idx if is_white(*cp[i % W, i // W]) else v) for i, v in enumerate(idx))
eye_count = sum(1 for v in pix if v == EYE_IDX)
darkest = min((i for i in range(1, MAX_COLORS) if i != EYE_IDX),
              key=lambda i: (argb[i] & 0xFFFFFF))
blink = bytes((darkest if v == EYE_IDX else v) for v in pix)
used = sorted(set(pix))
print(f"opaque palette entries used: {len([u for u in used if u != trans_idx])} of {MAX_COLORS - 1} + eye slot")
print(f"eye pixels: {eye_count}; darkest face color idx {darkest} = #{argb[darkest] & 0xFFFFFF:06X}")
print("opaque palette:", [f"#{argb[i] & 0xFFFFFF:06X}" for i in used if i != trans_idx])

def rows(data):
    return "\n".join("        " + ", ".join(str(b) for b in data[y*W:(y+1)*W]) + ","
                     for y in range(H))

kt = f"""package id.noirstudio.assistant

/**
 * Noir pixel sprite, regenerated from the original character asset
 * (avatars/saved/noir-pixelart.webp) after noir-studio/src/noirSprites.js
 * was lost. Same shape as the spec: {W}x{H}, {MAX_COLORS}-color palette,
 * pixel data embedded as code, no runtime image dependency.
 *
 * Regenerated by tools/extract-sprite.py. Do not hand-edit; re-run the script.
 */
object NoirSprite {{
    const val WIDTH = {W}
    const val HEIGHT = {H}
    /** Rows 0..[BUBBLE_CROP_ROWS) = head + upper body, used by the bubble. */
    const val BUBBLE_CROP_ROWS = 56
    /** Palette index of the eye blue (used by the blink frame). */
    const val EYE_INDEX = {EYE_IDX}

    /** ARGB palette. Index {trans_idx} is fully transparent (background). */
    val PALETTE = intArrayOf(
        {", ".join(f"0x{c:08X}.toInt()" for c in argb)},
    )

    /** Full-body pixels, row-major, palette indices. */
    val PIXELS = byteArrayOf(
{rows(pix)}
    )

    /** Same frame with the eyes closed (idle blink). */
    val PIXELS_BLINK = byteArrayOf(
{rows(blink)}
    )
}}
"""
with open(OUT_KT, "w") as f:
    f.write(kt)
print(f"wrote {OUT_KT} ({len(kt)} bytes)")

def preview(data, path):
    img = Image.new("RGBA", (W, H))
    ip = img.load()
    for y in range(H):
        for x in range(W):
            c = argb[data[y * W + x]]
            ip[x, y] = ((c >> 16) & 255, (c >> 8) & 255, c & 255, (c >> 24) & 255)
    img = img.resize((W * 6, H * 6), Image.NEAREST)
    bg = Image.new("RGBA", img.size, (40, 40, 48, 255))
    bg.alpha_composite(img)
    bg.convert("RGB").save(path)
    print(f"wrote {path}")

preview(pix, OUT_PREVIEW)
preview(blink, OUT_PREVIEW_BLINK)
