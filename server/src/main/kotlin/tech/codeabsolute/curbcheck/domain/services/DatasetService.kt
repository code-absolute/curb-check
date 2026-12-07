package tech.codeabsolute.curbcheck.domain.services

import tech.codeabsolute.curbcheck.domain.models.DatasetRefreshResult
import tech.codeabsolute.curbcheck.domain.models.DatasetStatus

interface DatasetService {

    suspend fun refresh(): DatasetRefreshResult

    fun status(): DatasetStatus
}
