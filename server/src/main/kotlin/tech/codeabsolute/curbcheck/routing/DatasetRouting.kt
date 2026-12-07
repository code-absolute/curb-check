package tech.codeabsolute.curbcheck.routing

import io.ktor.http.HttpStatusCode
import io.ktor.server.application.Application
import io.ktor.server.application.log
import io.ktor.server.plugins.di.dependencies
import io.ktor.server.response.respond
import io.ktor.server.routing.get
import io.ktor.server.routing.post
import io.ktor.server.routing.routing
import kotlinx.serialization.Serializable
import tech.codeabsolute.curbcheck.domain.services.DatasetService

@Serializable
private data class DatasetError(val error: String)

fun Application.datasetRouting() {

    val service: DatasetService by dependencies

    routing {
        get("/dataset/status") {
            call.respond(service.status())
        }

        post("/dataset/refresh") {
            try {
                call.respond(service.refresh())
            } catch (exception: Exception) {
                log.error("SIGNALEC dataset refresh failed", exception)
                call.respond(
                    HttpStatusCode.BadGateway,
                    DatasetError(exception.message ?: "dataset refresh failed"),
                )
            }
        }
    }
}
