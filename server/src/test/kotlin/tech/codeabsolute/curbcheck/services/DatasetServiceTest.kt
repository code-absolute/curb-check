package tech.codeabsolute.curbcheck.services

import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe
import tech.codeabsolute.curbcheck.domain.SignalisationCsvParser
import tech.codeabsolute.curbcheck.domain.SignalisationCsvSource
import tech.codeabsolute.curbcheck.repositories.InMemorySignalisationDatasetRepository
import java.io.InputStream

private val EXTRACT = """
POTEAU_ID_POT,POSITION_POP,PANNEAU_ID_PAN,DESCRIPTION_RPA,CODE_RPA,FLECHE_PAN,DESCRIPTION_REP,NOM_ARROND,Longitude,Latitude
41,7,1698179,\P EN TOUT TEMPS,SD-TT,2,Réel,Anjou,-73.54696,45.574396
42,1,1698181,P 15 min,SD-15,,Réel,,-73.6,45.6
""".trim()

private class FakeCsvSource : SignalisationCsvSource {
    var closed = false
    var opens = 0

    override fun open(): InputStream {
        opens++
        return object : InputStream() {
            private val delegate = EXTRACT.byteInputStream()

            override fun read(): Int = delegate.read()
            override fun read(bytes: ByteArray, offset: Int, length: Int): Int =
                delegate.read(bytes, offset, length)

            override fun close() {
                closed = true
                delegate.close()
            }
        }
    }
}

private fun service(source: FakeCsvSource, repository: InMemorySignalisationDatasetRepository) =
    DatasetServiceImpl(source, SignalisationCsvParser(), repository)

class DatasetServiceTest : FreeSpec({

    "refresh() stores the parsed panels" {
        val repository = InMemorySignalisationDatasetRepository()

        service(FakeCsvSource(), repository).refresh()

        repository.current()?.panels?.size shouldBe 2
    }

    "refresh() reports the panels and distinct poles" {
        val result = service(FakeCsvSource(), InMemorySignalisationDatasetRepository()).refresh()

        result.poles shouldBe 2
    }

    "refresh() closes the download stream" {
        val source = FakeCsvSource()

        service(source, InMemorySignalisationDatasetRepository()).refresh()

        source.closed shouldBe true
    }

    "status() reports nothing loaded before the first refresh" {
        val repository = InMemorySignalisationDatasetRepository()

        service(FakeCsvSource(), repository).status().loaded shouldBe false
    }

    "status() reports the loaded dataset after a refresh" {
        val repository = InMemorySignalisationDatasetRepository()
        val datasetService = service(FakeCsvSource(), repository)

        datasetService.refresh()

        datasetService.status().panels shouldBe 2
    }
})
