package tech.codeabsolute.curbcheck.domain

import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry
import org.maplibre.spatialk.geojson.LineString

interface SegmentsRemoteDataSource {

    suspend fun getSegmentsWithinBoundingBox(boundingBox: BoundingBox): Result<FeatureCollection<Geometry, JsonObject>>
}
