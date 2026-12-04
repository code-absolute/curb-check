package tech.codeabsolute.curbcheck.domain.models

import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.Feature
import org.maplibre.spatialk.geojson.Geometry
import org.maplibre.spatialk.geojson.Point

data class StreetSegment(
    val streetId: String,
    val streetName: String,
    val lineString: Geometry,
    val parkingSigns: List<Feature<Point, JsonObject>>
)
