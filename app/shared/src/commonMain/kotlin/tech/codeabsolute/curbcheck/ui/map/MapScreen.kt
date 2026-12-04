package tech.codeabsolute.curbcheck.ui.map

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.safeContentPadding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import org.koin.compose.viewmodel.koinViewModel
import org.maplibre.compose.camera.CameraPosition
import org.maplibre.compose.camera.rememberCameraState
import org.maplibre.compose.expressions.dsl.const
import org.maplibre.compose.layers.CircleLayer
import org.maplibre.compose.layers.LineLayer
import org.maplibre.compose.map.MaplibreMap
import org.maplibre.compose.sources.rememberGeoJsonSource
import org.maplibre.compose.style.BaseStyle
import org.maplibre.compose.util.ClickResult
import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.Position
import tech.codeabsolute.curbcheck.ui.common.ContentPreview

@Composable
fun MapScreen(
    viewModel: MapScreenViewModel = koinViewModel()
) {

    val screenState by viewModel.screenState.collectAsStateWithLifecycle()

    MapScreenContent(screenState, viewModel::onEvent)
}

@Composable
private fun MapScreenContent(
    screenState: ScreenState,
    onEvent: (BoundingBox) -> Unit
) {

    val cameraState = rememberCameraState(
        CameraPosition(
            target = Position(
                -73.54663955277141,
                45.581155611893536
            ), zoom = 15.0
        )
    )

    LaunchedEffect(cameraState.isCameraMoving) {
        if (!cameraState.isCameraMoving && cameraState.position.zoom >= 14) {
            val projection = cameraState.awaitProjection()
            val boundingBox = projection.queryVisibleBoundingBox()

            onEvent(boundingBox)
        }
    }

    var schedule by remember { mutableStateOf("Nothing selected") }

    Column(modifier = Modifier.navigationBarsPadding()) {
        MaplibreMap(
            modifier = Modifier.safeContentPadding().fillMaxWidth().weight(1f),
            baseStyle = screenState.mapBaseStyle,
            cameraState = cameraState
        ) {

            screenState.routeGeoJsonData?.let { geoJsonData ->

                val streetSegmentsSource = rememberGeoJsonSource(
                    data = geoJsonData
                )

                CircleLayer(
                    id = "routes-circle-layer",
                    source = streetSegmentsSource,
                    color = const(Color.Red),
                    radius = const(5.dp),
                    onClick = { features ->

                        val clickFeature = features.firstOrNull()
                        val featureId = clickFeature?.id

                        schedule =
                            clickFeature?.properties?.get("SCHEDULE")?.toString() ?: "No info"

                        ClickResult.Consume
                    }
                )

                LineLayer(
                    id = "routes-line-layer",
                    source = streetSegmentsSource,
                    color = const(Color.Blue),
                    width = const(4.dp),
                )
            }
        }

        Text(text = schedule, modifier = Modifier.fillMaxWidth())
    }
}

@Preview
@Composable
private fun MapScreenContentPreview() {
    ContentPreview {
        MapScreenContent(
            screenState = ScreenState(
                mapBaseStyle = BaseStyle.Empty,
            ),
            onEvent = {}
        )
    }
}
