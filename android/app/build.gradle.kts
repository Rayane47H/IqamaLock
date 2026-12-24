plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "io.github.rayane47h.iqamalock"
    compileSdk = 35

    defaultConfig {
        applicationId = "io.github.rayane47h.iqamalock"
        minSdk = 26
        // 34 on purpose: from 35 on, Android no longer lets the lock come back
        // to the front after the phone's own Settings have hidden it.
        targetSdk = 34
        versionCode = 2
        versionName = "0.2.0"
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    lint {
        abortOnError = true
        disable += "OldTargetApi"
    }
}

// The city list is the same file the Windows program uses.
val cities = tasks.register<Copy>("cities") {
    from("../../iqamalock/data/cities.json.gz") { rename { "cities.bin" } }
    into("src/main/assets")
}
tasks.named("preBuild") { dependsOn(cities) }

dependencies {
    testImplementation("junit:junit:4.13.2")
}
