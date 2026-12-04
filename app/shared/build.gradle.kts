import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidMultiplatformLibrary)
    alias(libs.plugins.composeMultiplatform)
    alias(libs.plugins.composeCompiler)
    alias(libs.plugins.kotlinSerialization)
    id("io.insert-koin.compiler.plugin").version("1.1.0")
    id("org.openapi.generator").version("7.23.0")

}

tasks.withType<org.openapitools.generator.gradle.plugin.tasks.GenerateTask>().configureEach {
    outputs.upToDateWhen { false }
    outputs.cacheIf { false }
}


openApiGenerate {
    generatorName = "kotlin"

    inputSpec.set(
        layout.projectDirectory.file(
            "src/commonMain/composeResources/files/openapi/curb_check_api.yaml"
        ).asFile.toURI().toString()
    )
    configFile.set(
        layout.projectDirectory.file("src/commonMain/composeResources/files/openapi/config.json")
            .asFile.toURI().toString()
    )
    outputDir.set(layout.buildDirectory.dir("generated/openapi"))
    cleanupOutput.set(true)
    typeMappings.set(
        mapOf(
            "number+decimal" to "java.math.BigDecimal"
        )
    )
}

koinCompiler {
    compileSafety = false
}

kotlin {
    listOf(
        iosArm64(),
        iosSimulatorArm64()
    ).forEach { iosTarget ->
        iosTarget.binaries.framework {
            baseName = "Shared"
            isStatic = true
        }
    }

    js {
        browser()
    }

//    @OptIn(ExperimentalWasmDsl::class)
//    wasmJs {
//        browser()
//    }

    android {
        namespace = "tech.codeabsolute.curbcheck.app.shared"
        compileSdk = libs.versions.android.compileSdk.get().toInt()
        minSdk = libs.versions.android.minSdk.get().toInt()

        compilerOptions {
            jvmTarget = JvmTarget.JVM_11
        }
        androidResources {
            enable = true
        }
        withHostTest {
            isIncludeAndroidResources = true
        }
    }

    sourceSets {
        commonMain.configure {
            kotlin.srcDir(
                layout.buildDirectory.dir("generated/openapi/src/commonMain/kotlin")
                    .map { it.asFile.toString() })
        }

        androidMain.dependencies {
            implementation(libs.compose.uiToolingPreview)
            implementation("org.maplibre.gl:android-sdk:13.3.1")

            implementation("io.ktor:ktor-client-okhttp:3.5.1")

            implementation("io.insert-koin:koin-android")
        }

        commonMain.dependencies {
            api(projects.core)
            implementation(libs.compose.runtime)
            implementation(libs.compose.foundation)
            implementation(libs.compose.material3)
            implementation(libs.compose.ui)
            implementation(libs.compose.components.resources)
            implementation(libs.compose.uiToolingPreview)
            implementation(libs.androidx.lifecycle.viewmodelCompose)
            implementation(libs.androidx.lifecycle.runtimeCompose)
            implementation(libs.maplibre.compose)
            implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")
            implementation("com.squareup.okio:okio:3.17.0")

            implementation("io.ktor:ktor-client-core:3.5.1")
            implementation("io.ktor:ktor-client-content-negotiation:3.5.1")
            implementation("io.ktor:ktor-serialization-kotlinx-json:3.5.1")

            implementation(project.dependencies.platform("io.insert-koin:koin-bom:4.2.2"))
            implementation("io.insert-koin:koin-annotations")
            implementation("io.insert-koin:koin-core")
            implementation("io.insert-koin:koin-compose")
            implementation("io.insert-koin:koin-compose-viewmodel")
            implementation("io.insert-koin:koin-compose-viewmodel-navigation")
        }
        commonTest.dependencies {
            implementation(libs.kotlin.test)

            implementation("io.insert-koin:koin-test")
        }
        jsMain.dependencies {
            implementation(libs.wrappers.browser)
        }
        iosMain.dependencies {
            implementation("io.ktor:ktor-client-darwin:3.5.1")
        }
    }
}

koinCompiler {
    userLogs = true
}

dependencies {
    androidRuntimeClasspath(libs.compose.uiTooling)
}