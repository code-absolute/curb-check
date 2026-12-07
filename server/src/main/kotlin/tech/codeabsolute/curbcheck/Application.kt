package tech.codeabsolute.curbcheck

import io.github.cdimascio.dotenv.dotenv
import io.ktor.server.application.Application
import io.ktor.server.netty.EngineMain
import tech.codeabsolute.curbcheck.config.installKtorPlugins
import tech.codeabsolute.curbcheck.di.coreDI
import tech.codeabsolute.curbcheck.routing.datasetRouting
import tech.codeabsolute.curbcheck.routing.greetingRouting
import tech.codeabsolute.curbcheck.routing.helloWorldRouting
import tech.codeabsolute.curbcheck.routing.swaggerRouting

fun main(args: Array<String>) {
    injectDotEnv()
    EngineMain.main(args)
}

private fun injectDotEnv() {
    val dotenv = dotenv { ignoreIfMissing = true }
    dotenv.entries().forEach { entry ->
        System.setProperty(entry.key, entry.value)
    }
}

fun Application.module() {
    installKtorPlugins()
    coreDI(environment)
    swaggerRouting()
    helloWorldRouting()
    greetingRouting()
    datasetRouting()
}
