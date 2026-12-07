package tech.codeabsolute.curbcheck.services

import io.kotest.assertions.throwables.shouldThrow
import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import org.maplibre.spatialk.geojson.FeatureCollection
import org.maplibre.spatialk.geojson.Geometry
import tech.codeabsolute.curbcheck.domain.GeoJsonFileReader
import tech.codeabsolute.curbcheck.domain.models.SignalisationDataset
import tech.codeabsolute.curbcheck.domain.models.SignalisationPanel
import tech.codeabsolute.curbcheck.domain.models.StreetSegment
import tech.codeabsolute.curbcheck.repositories.InMemorySignalisationDatasetRepository
import tech.codeabsolute.curbcheck.repositories.StreetSegmentsRepository
import java.time.Instant

private const val STREET_GEOJSON = """
{"type":"FeatureCollection","features":[
  {"type":"Feature","properties":{"COTE_RUE_ID":"1","NOM_VOIE":"Rue Test"},
   "geometry":{"type":"LineString","coordinates":[[-73.55,45.58],[-73.54,45.58]]}}
]}
"""

private class FakeGeoJsonReader : GeoJsonFileReader {
    override fun readFile(filePath: String): FeatureCollection<Geometry, JsonObject> =
        Json.decodeFromString(STREET_GEOJSON)
}

private class RecordingStreetSegmentsRepository : StreetSegmentsRepository {
    val segments = mutableListOf<StreetSegment>()

    override suspend fun addStreetSegment(streetSegment: StreetSegment) {
        segments += streetSegment
    }
}

private fun loadedDatasetRepository() = InMemorySignalisationDatasetRepository().apply {
    replace(
        SignalisationDataset(
            panels = listOf(
                SignalisationPanel(
                    poleId = 1,
                    panelId = 2,
                    position = 1,
                    text = "\\P 9h-23h",
                    code = "SU-A",
                    arrowCode = 0,
                    borough = "Anjou",
                    longitude = -73.545,
                    latitude = 45.58,
                ),
            ),
            sourceRows = 1,
            loadedAt = Instant.parse("2026-12-07T00:00:00Z"),
        ),
    )
}

class GreetingServiceTest : FreeSpec({

    "greet() stores a segment for each street side carrying a sign" {
        val segments = RecordingStreetSegmentsRepository()
        val service = GreetingServiceImpl(loadedDatasetRepository(), FakeGeoJsonReader(), segments)

        service.greet()

        segments.segments.size shouldBe 1
    }

    "greet() fails when no dataset has been loaded" {
        val service = GreetingServiceImpl(
            InMemorySignalisationDatasetRepository(),
            FakeGeoJsonReader(),
            RecordingStreetSegmentsRepository(),
        )

        shouldThrow<IllegalStateException> { service.greet() }
    }
})
