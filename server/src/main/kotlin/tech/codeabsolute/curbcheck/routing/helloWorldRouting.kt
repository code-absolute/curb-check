package tech.codeabsolute.curbcheck.routing

import io.ktor.server.application.Application
import io.ktor.server.plugins.di.dependencies
import io.ktor.server.resources.get
import io.ktor.server.response.respond
import io.ktor.server.routing.Routing
import io.ktor.server.routing.routing
import tech.codeabsolute.curbcheck.Paths
import tech.codeabsolute.curbcheck.domain.services.HelloWorldService

fun Application.helloWorldRouting() {

    val service: HelloWorldService by dependencies

    routing {
        getHelloWorld(service)
    }
}

private fun Routing.getHelloWorld(service: HelloWorldService) {
    get<Paths.getHelloWorld> {
        val response = service.greet()
        call.respond(response)
    }
}