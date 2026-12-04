package tech.codeabsolute.curbcheck.infrastructure

import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.koin.core.annotation.Singleton
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry
import org.maplibre.spatialk.geojson.LineString
import tech.codeabsolute.curbcheck.api.DefaultApi
import tech.codeabsolute.curbcheck.domain.SegmentsRemoteDataSource
import tech.codeabsolute.curbcheck.models.BoundingBoxRequest
import tech.codeabsolute.curbcheck.models.StreetSegmentsResponse

@Singleton
class SegmentsRemoteDataSourceImpl(
    private val defaultApi: DefaultApi
) : SegmentsRemoteDataSource {

    override suspend fun getSegmentsWithinBoundingBox(boundingBox: BoundingBox): Result<FeatureCollection<Geometry, JsonObject>> =
        try {
            val response: HttpResponse<StreetSegmentsResponse> = defaultApi.getStreetSegments(
                boundingBoxRequest = BoundingBoxRequest(coordinates = boundingBox.toList())
            )

            val featureCollection =
                Json.decodeFromString<FeatureCollection<Geometry, JsonObject>>(response.body().featureCollection)

            Result.success(featureCollection)
        } catch (e: Exception) {
            Result.failure(e)
        }
}
