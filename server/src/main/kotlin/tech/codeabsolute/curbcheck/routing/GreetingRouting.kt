package tech.codeabsolute.curbcheck.routing

import com.mongodb.kotlin.client.coroutine.MongoClient
import io.ktor.http.HttpStatusCode
import io.ktor.server.application.Application
import io.ktor.server.plugins.di.dependencies
import io.ktor.server.request.receive
import io.ktor.server.resources.post
import io.ktor.server.response.respond
import io.ktor.server.routing.Routing
import io.ktor.server.routing.routing
import kotlinx.coroutines.flow.filter
import kotlinx.coroutines.flow.toList
import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.Feature
import org.maplibre.spatialk.geojson.LineString
import org.maplibre.spatialk.geojson.MultiLineString
import org.maplibre.spatialk.geojson.dsl.featureCollectionOf
import org.maplibre.spatialk.geojson.toJson
import tech.codeabsolute.curbcheck.Paths
import tech.codeabsolute.curbcheck.containsPosition
import tech.codeabsolute.curbcheck.domain.services.GreetingService
import tech.codeabsolute.curbcheck.dto.StreetSegmentDocument
import tech.codeabsolute.curbcheck.models.BoundingBoxRequest
import tech.codeabsolute.curbcheck.models.StreetSegmentsResponse

fun Application.greetingRouting() {

    val service: GreetingService by dependencies

    routing {
        getHelloWorld(service)
    }
}

private fun Routing.getHelloWorld(service: GreetingService) {
//    get<Paths.getHelloWorld> {
//
//        val response = service.greet()
//
//        MongoClientConnectionExample.pingMongoDB()
//
//        call.respond(response)
//    }

    post<Paths.getStreetSegments> {

        val boundingBoxRequest = call.receive<BoundingBoxRequest>()

        val coordinates = boundingBoxRequest.coordinates

        if (coordinates == null) {
            call.respond(HttpStatusCode.BadRequest, "Missing bounding box")
        } else {
            val boundingBox = BoundingBox(
                west = coordinates.get(0),
                south = coordinates.get(1),
                east = coordinates.get(2),
                north = coordinates.get(3)
            )

            val connectionUri = "mongodb://localhost:27017"
            MongoClient.create(connectionUri).use { mongoClient ->

                val database = mongoClient.getDatabase("curb_check")
                val collection = database.getCollection<StreetSegmentDocument>("street_segments")

                val inboundSegments = collection.find().filter { segment ->
                    val geometry = segment.lineString
                    when (geometry) {
                        is LineString -> {
                            geometry.coordinates.any {
                                boundingBox.containsPosition(it)
                            }
                        }

                        is MultiLineString -> {
                            geometry.coordinates.any {
                                it.any { position ->
                                    boundingBox.containsPosition(position)
                                }
                            }
                        }

                        else -> false
                    }

                }.toList()

                println("Successfully got inbound segments: $inboundSegments")

                val parkingSignsFeatures = inboundSegments.flatMap {
                    it.parkingSings
                }

                val streetSegmentsFeatures = inboundSegments.mapNotNull {
                    (it.lineString as? LineString)?.let { lineString ->
                        Feature(
                            lineString,
                            properties = JsonObject(mapOf())
                        )
                    }
                }

                val combinedFeatures = parkingSignsFeatures + streetSegmentsFeatures

                val streetSegmentsFeatureCollection = featureCollectionOf(
                    *combinedFeatures.toTypedArray()
                )

                val response = StreetSegmentsResponse(
                    featureCollection = streetSegmentsFeatureCollection.toJson(),
                    streetSegments = listOf()
                )

                call.respond(response)
            }
        }
    }
}
