package tech.codeabsolute.curbcheck.services

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonPrimitive
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.Feature
import org.maplibre.spatialk.geojson.LineString
import org.maplibre.spatialk.geojson.Point
import org.maplibre.spatialk.turf.measurement.distance
import org.maplibre.spatialk.units.extensions.inMeters
import tech.codeabsolute.curbcheck.containsPoint
import tech.codeabsolute.curbcheck.domain.GeoJsonFileReader
import tech.codeabsolute.curbcheck.domain.models.StreetSegment
import tech.codeabsolute.curbcheck.domain.services.GreetingService
import tech.codeabsolute.curbcheck.models.HelloWorld
import tech.codeabsolute.curbcheck.repositories.SignalisationDatasetRepository
import tech.codeabsolute.curbcheck.repositories.StreetSegmentsRepository

class GreetingServiceImpl(
    private val signalisationDataset: SignalisationDatasetRepository,
    private val geoJsonFileReader: GeoJsonFileReader,
    private val streetSegmentsRepository: StreetSegmentsRepository
) : GreetingService {

    override suspend fun greet(): HelloWorld {

        val dataset = signalisationDataset.current()
            ?: error("No SIGNALEC dataset loaded. Call POST /dataset/refresh first.")

        val records = dataset.panels.map { panel ->

            Feature(
                Point(longitude = panel.longitude, latitude = panel.latitude),
                properties = JsonObject(
                    mapOf(
                        Pair(
                            "SCHEDULE",
                            JsonPrimitive(panel.text)
                        )
                    )
                )
            )

        }.filter { feature ->
            BoundingBox(
                -73.5518430382065,
                45.57386488175362,
                -73.54145680402861,
                45.588453976788884
            ).containsPoint(feature.geometry)
        }

        val geoJson = geoJsonFileReader.readFile("sample_geojson.json")

        val streetSegments = geoJson.features.mapNotNull { feature ->
            val streetId = feature.properties.getOrDefault("COTE_RUE_ID", null)
            val streetName = feature.properties.getOrDefault("NOM_VOIE", null)
            val lineString = feature.geometry as? LineString

            if (streetId != null && streetName != null && lineString != null) {

                val allPoints = records.mapNotNull { feature ->

                    if (distanceToLineString(feature.geometry, lineString) < 3.0) {
                        feature
                    } else {
                        null
                    }
                }

                StreetSegment(
                    streetId = streetId.jsonPrimitive.content.toString(),
                    streetName = streetName.jsonPrimitive.content,
                    lineString = lineString,
                    parkingSigns = allPoints
                )

            } else {
                null
            }
        }

        streetSegments.forEach {
            streetSegmentsRepository.addStreetSegment(it)
        }

        return HelloWorld("Added ${streetSegments.size} street segments.")
    }

    fun distanceToLineString(point: Point, lineString: LineString): Double {
        // Spatial K automatically finds the closest segment and returns the distance
        return distance(from = lineString, to = point).inMeters
    }

    fun findClosestLineString(target: Point, lines: List<LineString>): LineString? {
        if (lines.isEmpty()) return null

        var closestLine: LineString? = null
        // Spatial K's distance returns a type-safe Length object
        var minDistanceValue = Double.MAX_VALUE

        for (line in lines) {
            // Turf's distance function natively handles Point-to-LineString geographic metrics
            val currentDistance = distance(from = line, to = target)

            // Convert to a base scalar (meters) for evaluation
            val distanceInMeters = currentDistance.inMeters

            if (distanceInMeters < minDistanceValue) {
                minDistanceValue = distanceInMeters
                closestLine = line
            }
        }
        return closestLine
    }
}
