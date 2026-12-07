package tech.codeabsolute.curbcheck.services

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import tech.codeabsolute.curbcheck.domain.SignalisationCsvParser
import tech.codeabsolute.curbcheck.domain.SignalisationCsvSource
import tech.codeabsolute.curbcheck.domain.models.DatasetRefreshResult
import tech.codeabsolute.curbcheck.domain.models.DatasetStatus
import tech.codeabsolute.curbcheck.domain.models.SignalisationDataset
import tech.codeabsolute.curbcheck.domain.services.DatasetService
import tech.codeabsolute.curbcheck.repositories.SignalisationDatasetRepository
import java.time.Instant

/**
 * Refreshes the in-memory SIGNALEC dataset.
 *
 * The download stream is closed as soon as parsing finishes, so the raw CSV
 * lives only for the duration of one refresh. Refreshes are serialized: a
 * second call waits for the first instead of downloading twice.
 */
class DatasetServiceImpl(
    private val source: SignalisationCsvSource,
    private val parser: SignalisationCsvParser,
    private val repository: SignalisationDatasetRepository,
) : DatasetService {

    private val refreshMutex = Mutex()

    override suspend fun refresh(): DatasetRefreshResult = withContext(Dispatchers.IO) {
        refreshMutex.withLock {
            val startedAt = System.nanoTime()

            val parsed = source.open().use { parser.parse(it) }

            val dataset = SignalisationDataset(
                panels = parsed.panels,
                sourceRows = parsed.sourceRows,
                loadedAt = Instant.now(),
            )
            repository.replace(dataset)

            DatasetRefreshResult(
                panels = dataset.panels.size,
                poles = dataset.poleCount,
                sourceRows = dataset.sourceRows,
                loadedAt = dataset.loadedAt.toString(),
                durationMs = (System.nanoTime() - startedAt) / 1_000_000,
            )
        }
    }

    override fun status(): DatasetStatus {
        val dataset = repository.current()
            ?: return DatasetStatus(loaded = false)

        return DatasetStatus(
            loaded = true,
            panels = dataset.panels.size,
            poles = dataset.poleCount,
            sourceRows = dataset.sourceRows,
            loadedAt = dataset.loadedAt.toString(),
        )
    }
}
