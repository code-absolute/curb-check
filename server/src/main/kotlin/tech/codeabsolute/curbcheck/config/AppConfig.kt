package tech.codeabsolute.curbcheck.config

import io.ktor.server.application.ApplicationEnvironment

class AppConfig(environment: ApplicationEnvironment) {

    private val config = environment.config

    val databaseUrl: String = config.property("database.url").getString()
}
