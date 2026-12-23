// Noir Assistant — tahap 4 spek v1 NoirOS (kerangka: bubble + overlay + tile).
// Native Kotlin, tanpa AndroidX, framework API saja (ringan untuk OPPO A31 4GB).
// Build offline-first: repo Maven lokal dulu, Google/Maven Central lewat proxy sebagai fallback.
pluginManagement {
    repositories {
        maven { url = uri("file:///home/hatch/workspace/tools/local-maven-repo") }
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        maven { url = uri("file:///home/hatch/workspace/tools/local-maven-repo") }
        google()
        mavenCentral()
    }
}
rootProject.name = "noir-assistant"
include(":app")
