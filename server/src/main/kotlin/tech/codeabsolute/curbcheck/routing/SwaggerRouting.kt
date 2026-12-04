package tech.codeabsolute.curbcheck.routing

import io.ktor.server.application.Application
import io.ktor.server.plugins.swagger.swaggerUI
import io.ktor.server.routing.routing

fun Application.swaggerRouting() {
    routing {
        swaggerUI(path = "swagger", swaggerFile = "openapi/curb_check_api.yaml") {
            version = "3.2.0"
        }
    }
}
