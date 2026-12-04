package tech.codeabsolute.curbcheck.domain

import kotlinx.coroutines.flow.Flow
import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry
import org.maplibre.spatialk.geojson.LineString

interface SegmentsRepository {

    fun getSegmentsWithinBoundingBox(boundingBox: BoundingBox): Flow<FeatureCollection<Geometry, JsonObject>>
}
