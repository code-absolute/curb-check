package tech.codeabsolute.curbcheck.config

import com.codahale.metrics.Slf4jReporter
import io.ktor.serialization.kotlinx.json.json
import io.ktor.server.application.Application
import io.ktor.server.application.install
import io.ktor.server.application.log
import io.ktor.server.metrics.dropwizard.DropwizardMetrics
import io.ktor.server.plugins.autohead.AutoHeadResponse
import io.ktor.server.plugins.compression.Compression
import io.ktor.server.plugins.contentnegotiation.ContentNegotiation
import io.ktor.server.plugins.defaultheaders.DefaultHeaders
import io.ktor.server.plugins.hsts.HSTS
import io.ktor.server.resources.Resources
import kotlinx.serialization.json.Json
import tech.codeabsolute.curbcheck.ApplicationCompressionConfiguration
import tech.codeabsolute.curbcheck.ApplicationHstsConfiguration
import java.util.concurrent.TimeUnit

fun Application.installKtorPlugins() {
    install(DefaultHeaders)
    install(DropwizardMetrics) {
        val reporter = Slf4jReporter.forRegistry(registry)
            .outputTo(this@installKtorPlugins.log)
            .convertRatesTo(TimeUnit.SECONDS)
            .convertDurationsTo(TimeUnit.MILLISECONDS)
            .build()
        reporter.start(10, TimeUnit.SECONDS)
    }
    install(ContentNegotiation) {
        json(Json {
            prettyPrint = true
            isLenient = true
        })
    }
    install(AutoHeadResponse) // see https://ktor.io/docs/autoheadresponse.html
    install(
        Compression,
        ApplicationCompressionConfiguration()
    ) // see https://ktor.io/docs/compression.html
    install(HSTS, ApplicationHstsConfiguration()) // see https://ktor.io/docs/hsts.html
    install(Resources)
}
