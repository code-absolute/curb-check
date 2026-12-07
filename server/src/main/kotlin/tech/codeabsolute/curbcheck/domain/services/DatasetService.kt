package tech.codeabsolute.curbcheck.domain.services

import tech.codeabsolute.curbcheck.domain.models.DatasetRefreshResult
import tech.codeabsolute.curbcheck.domain.models.DatasetStatus

interface DatasetService {

    /** Downloads the current extract, transforms it and swaps it into memory. */
    suspend fun refresh(): DatasetRefreshResult

    /** What is held right now. */
    fun status(): DatasetStatus
}
