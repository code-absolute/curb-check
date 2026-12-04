package tech.codeabsolute.curbcheck.dto

import kotlinx.datetime.Clock
import kotlinx.datetime.LocalDateTime
import kotlinx.datetime.TimeZone
import kotlinx.datetime.toLocalDateTime
import kotlinx.serialization.Contextual
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject
import org.bson.types.ObjectId
import org.maplibre.spatialk.geojson.Feature
import org.maplibre.spatialk.geojson.Geometry
import org.maplibre.spatialk.geojson.Point

@Serializable
data class StreetSegmentDocument(
    @SerialName("_id")
    @Contextual val id: ObjectId = ObjectId(),
    val streetId: String,
    val streetName: String,
    val lineString: Geometry,
    val parkingSings: List<Feature<Point, JsonObject>>,
    @Contextual val lastUpdateDate: LocalDateTime = Clock.System.now().toLocalDateTime(TimeZone.UTC)
) {
    companion object {
        const val COLLECTION_NAME = "street_segments"
    }
}
