package tech.codeabsolute.curbcheck.domain

import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry

interface GeoJsonFileReader {
    fun readFile(filePath: String): FeatureCollection<Geometry, JsonObject>
}