/**
 * Noir Assistant — tahap 4.
 *
 * Dua kendala toolchain yang diatasi di file ini (lihat BUILD-REPORT.md):
 * 1. Init script Gradle di GRADLE_USER_HOME (milik setup Flutter) menghapus
 *    semua repo dari pluginManagement dan hanya menyisakan repo Maven lokal.
 *    Blok buildscript di bawah ini menambahkan kembali repo remote sebagai
 *    fallback untuk classpath AGP (SUDAH terbukti bisa mengambil artefak
 *    dari remote).
 * 2. AGP 9.1.0 tidak lagi membutuhkan plugin Kotlin terpisah (dukungan
 *    Kotlin sudah built-in sejak AGP 9.0) — plugin Kotlin TIDAK diterapkan
 *    di sini. Kotlin 2.2.21 dipakai untuk stdlib karena varian jar-nya
 *    lengkap di repo lokal (2.4.0 kekurangan varian -gradle813).
 */
buildscript {
    repositories {
        maven { url = uri("file:///home/hatch/workspace/tools/local-maven-repo") }
        google()
        mavenCentral()
    }
    // AGP 9.1.0 membundel Kotlin 2.2.10, tapi repo lokal hanya punya jar
    // polos 2.2.10 (tanpa varian -gradle813 yang dibutuhkan Gradle 9.3).
    // Paksa ke 2.2.21 — patch line yang sama, varian -gradle813 lengkap.
    configurations.getByName("classpath") {
        resolutionStrategy {
            force(
                "org.jetbrains.kotlin:kotlin-gradle-plugin:2.2.21",
                "org.jetbrains.kotlin:kotlin-gradle-plugin-api:2.2.21",
                "org.jetbrains.kotlin:fus-statistics-gradle-plugin:2.2.21",
                "org.jetbrains.kotlin:kotlin-stdlib:2.2.21",
            )
        }
    }
}

plugins {
    // Marker AGP 9.1.0 ADA di repo lokal, jadi bisa lewat plugins {}.
    id("com.android.application") version "9.1.0"
}

android {
    namespace = "id.noirstudio.assistant"
    compileSdk = 36

    defaultConfig {
        applicationId = "id.noirstudio.assistant"
        minSdk = 31          // Android 12 — GSI PE 12.1 di OPPO A31
        targetSdk = 34
        versionCode = 1
        versionName = "0.4.0-stage4"
    }

    buildTypes {
        debug {
            applicationIdSuffix = ".debug"
            isDebuggable = true
        }
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    // Tahap 4: tanpa AndroidX, tanpa view binding — UI dibangun dari kode.
    buildFeatures {
        viewBinding = false
        compose = false
        aidl = false
        resValues = false
        shaders = false
    }
}

// jvmTarget 17 untuk kompilasi Kotlin (dukungan Kotlin built-in AGP 9.0+).
tasks.withType<org.jetbrains.kotlin.gradle.tasks.KotlinCompile>().configureEach {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}

dependencies {
    // Hanya Kotlin stdlib. Semua API Android dipakai langsung dari framework.
    implementation("org.jetbrains.kotlin:kotlin-stdlib:2.2.21")
}
