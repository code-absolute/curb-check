package tech.codeabsolute.curbcheck.ui.map

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import org.koin.core.annotation.KoinViewModel
import org.maplibre.compose.sources.GeoJsonData
import org.maplibre.compose.sources.GeoJsonSource
import org.maplibre.compose.style.BaseStyle
import org.maplibre.spatialk.geojson.BoundingBox
import tech.codeabsolute.curbcheck.api.DefaultApi
import tech.codeabsolute.curbcheck.domain.SegmentsRepository

@KoinViewModel
class MapScreenViewModel(
    private val segmentsRepository: SegmentsRepository
) : ViewModel() {

    val streetsStyleUrl = "https://tiles.openfreemap.org/styles/liberty"

    val screenState = MutableStateFlow(
        ScreenState(
            BaseStyle.Uri(streetsStyleUrl)
        )
    )

    fun onEvent(boundingBox: BoundingBox) {
        viewModelScope.launch(Dispatchers.Default) {

            segmentsRepository.getSegmentsWithinBoundingBox(boundingBox)
                .collect { featureCollection ->
                    val dataPayload = GeoJsonData.Features(featureCollection)
                    screenState.update { it.copy(routeGeoJsonData = dataPayload) }
                }

//            val geoJsonData = withContext(Dispatchers.Default) {
//                val response: HttpResponse<StreetSegmentsResponse> = defaultApi.getStreetSegments(
//                    BoundingBoxRequest(
//                        coordinates = listOf(
//                            boundingBox.west,
//                            boundingBox.south,
//                            boundingBox.east,
//                            boundingBox.north
//                        )
//                    )
//                )
//
//                val pointFeatures = mutableListOf<Feature<Point, JsonObject>>()
//
//                val features = response.body().streetSegments.map {
//
//                    pointFeatures.addAll(it.parkingSigns.map { parkingSign ->
//                        Feature(
//                            geometry = Point(
//                                parkingSign.coordinates.longitude,
//                                parkingSign.coordinates.latitude
//                            ), properties = JsonObject(
//                                mapOf(
//                                    Pair(
//                                        "SCHEDULE",
//                                        JsonPrimitive(parkingSign.schedule)
//                                    )
//                                )
//                            )
//                        )
//                    })
//
//                    val positions = it.lineString.coordinates.map { positionResponse ->
//                        Position(positionResponse.longitude, positionResponse.latitude)
//                    }
//
//                    val lineString = LineString(positions)
//                    Feature(geometry = lineString, properties = null)
//                }
//
//                val featureCollection = FeatureCollection(features = features + pointFeatures)
//                val dataPayload = GeoJsonData.Features(featureCollection)
//
//                uiState.update { it.copy(routeGeoJsonData = dataPayload) }
//
//                GeoJsonData.Features(featureCollection)
//            }
        }
    }
}

data class ScreenState(
    val mapBaseStyle: BaseStyle,
    val source: GeoJsonSource? = null,
    val routeGeoJsonData: GeoJsonData? = null
)
