package tech.codeabsolute.curbcheck.infrastructure

import curbcheck.app.shared.generated.resources.Res
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.koin.core.annotation.Singleton
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.LineString
import tech.codeabsolute.curbcheck.domain.SegmentsRemoteDataSource

class SegmentsMockRemoteDataSource : SegmentsRemoteDataSource {

    override suspend fun getSegmentsWithinBoundingBox(boundingBox: BoundingBox): Result<FeatureCollection<LineString, JsonObject>> =
        try {

            val readBytes = Res.readBytes("files/street_segments_mock_data.json")

            val jsonString = readBytes.decodeToString()

            val featureCollection =
                Json.decodeFromString<FeatureCollection<LineString, JsonObject>>(jsonString)

            Result.success(featureCollection)
        } catch (e: Exception) {
            Result.failure(e)
        }
}
