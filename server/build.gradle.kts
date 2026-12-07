import org.jetbrains.kotlin.gradle.tasks.KotlinCompile

plugins {
    alias(libs.plugins.kotlinJvm)
    alias(libs.plugins.ktor)
    alias(libs.plugins.kotlinSerialization)
    id("io.kotest").version("6.2.2")
    id("org.openapi.generator").version("7.23.0")
}

group = "tech.codeabsolute.curbcheck"
version = "1.0.0"
application {
    mainClass = "tech.codeabsolute.curbcheck.ApplicationKt"
}

tasks.withType<Test>().configureEach {
    useJUnitPlatform()
}

tasks.register<Exec>("fetchSignalisation") {
    group = "data"
    description = "Download the latest SIGNALEC parking-sign inventory CSV."
    commandLine(rootProject.file("scripts/fetch-signalisation.sh").absolutePath)
}

tasks.withType<KotlinCompile>().configureEach {
    exclude("**/AppMain.kt")
}

kotlin {
    sourceSets {
        main {
            kotlin.srcDir(layout.buildDirectory.dir("generated/openapi/src/main/kotlin").map { it.asFile.toString()})
        }
    }
}

tasks.withType<org.openapitools.generator.gradle.plugin.tasks.GenerateTask>().configureEach {
    outputs.upToDateWhen { false }
    outputs.cacheIf { false }
}

openApiGenerate {
    generatorName = "kotlin-server"

    inputSpec.set(layout.projectDirectory.file(
        "src/main/resources/openapi/curb_check_api.yaml"
    ).asFile.toURI().toString())
    configFile.set(layout.projectDirectory.file("src/main/resources/openapi/config.json")
        .asFile.toURI().toString())
    outputDir.set(layout.buildDirectory.dir("generated/openapi"))
    typeMappings.set(mapOf(
        "number+decimal" to "java.math.BigDecimal"
    ))
}

dependencies {
    api(projects.core)
    implementation(libs.logback)
    implementation(libs.ktor.serverCore)
    implementation(libs.ktor.serverNetty)
    implementation("org.maplibre.spatialk:geojson:0.7.0")
    implementation("org.maplibre.spatialk:turf:0.7.0")
    testImplementation(libs.ktor.serverTestHost)
    testImplementation(libs.kotlin.testJunit)
    testImplementation("io.kotest:kotest-runner-junit5:6.2.2")
    testImplementation("io.kotest:kotest-assertions-core:6.2.2")

    implementation(platform("org.mongodb:mongodb-driver-bom:5.8.0"))
    implementation("org.mongodb:mongodb-driver-kotlin-coroutine")
    implementation("org.mongodb:bson-kotlinx")

    implementation("org.jetbrains.kotlinx:kotlinx-datetime:0.6.1")

    implementation("io.ktor:ktor-server-content-negotiation:3.5.1")
    implementation("io.ktor:ktor-server-di:3.5.1")
    implementation("io.ktor:ktor-server-swagger:3.5.1")
    implementation("io.ktor:ktor-server-routing-openapi:3.5.1")
    implementation("io.swagger.codegen.v3:swagger-codegen-generators:1.0.62")

    implementation("org.mongodb:mongodb-driver-kotlin-coroutine:5.9.0")
    implementation("org.mongodb:bson-kotlinx:5.9.0")

    implementation("ch.qos.logback:logback-classic:1.5.38")
    implementation("com.typesafe:config:1.4.9")
    implementation("io.ktor:ktor-server-auth")
    implementation("io.ktor:ktor-client-apache")
    implementation("io.ktor:ktor-server-auto-head-response")
    implementation("io.ktor:ktor-server-default-headers")
    implementation("io.ktor:ktor-server-content-negotiation")
    implementation("io.ktor:ktor-serialization-kotlinx-json:3.5.1")
    implementation("io.ktor:ktor-serialization-gson")
    implementation("io.ktor:ktor-server-resources")
    implementation("io.ktor:ktor-server-hsts")
    implementation("io.ktor:ktor-server-compression")
    implementation("io.dropwizard.metrics:metrics-core:4.2.39")
    implementation("io.ktor:ktor-server-metrics")
    implementation("io.ktor:ktor-server-netty")

    implementation("org.jetbrains.kotlinx:kotlinx-serialization-json:1.11.0")

    implementation("com.jsoizo:kotlin-csv:2.0.0")

    implementation("io.github.cdimascio:dotenv-kotlin:6.5.1")
}