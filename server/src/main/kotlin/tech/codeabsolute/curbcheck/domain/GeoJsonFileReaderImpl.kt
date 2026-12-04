package tech.codeabsolute.curbcheck.domain

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry

class GeoJsonFileReaderImpl: GeoJsonFileReader {

     override fun readFile(filePath: String): FeatureCollection<Geometry, JsonObject> {

        val resourceStream =
            this::class.java.classLoader.getResourceAsStream(filePath)
        val jsonStringFromResource = resourceStream?.bufferedReader()?.use { it.readText() }
            ?: throw IllegalStateException("Resource file not found")

        val json = Json {
            ignoreUnknownKeys = true
        }

        return json.decodeFromString<FeatureCollection<Geometry, JsonObject>>(
            jsonStringFromResource
        )
    }
}
