package tech.codeabsolute.curbcheck.infrastructure

import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.serialization.json.JsonObject
import org.koin.core.annotation.Singleton
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry
import org.maplibre.spatialk.geojson.LineString
import org.maplibre.spatialk.geojson.dsl.featureCollectionOf
import tech.codeabsolute.curbcheck.domain.SegmentsRemoteDataSource
import tech.codeabsolute.curbcheck.domain.SegmentsRepository

@Singleton
class SegmentsRepositoryImpl(
    private val segmentsRemoteDataSource: SegmentsRemoteDataSource
) : SegmentsRepository {

    override fun getSegmentsWithinBoundingBox(boundingBox: BoundingBox): Flow<FeatureCollection<Geometry, JsonObject>> =
        flow {

            val result = segmentsRemoteDataSource.getSegmentsWithinBoundingBox(boundingBox)

            result.fold(
                onSuccess = { featureCollection ->
                    emit(featureCollection)
                },
                onFailure = { exception ->
                    println("getSegmentsWithinBoundingBox failed $exception")
                    emit(featureCollectionOf<Geometry, JsonObject>())
                }
            )
        }
}
