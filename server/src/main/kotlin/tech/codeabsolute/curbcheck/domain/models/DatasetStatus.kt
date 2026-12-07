package tech.codeabsolute.curbcheck.domain.models

import kotlinx.serialization.Serializable

@Serializable
data class DatasetStatus(
    val loaded: Boolean,
    val panels: Int = 0,
    val poles: Int = 0,
    val sourceRows: Int = 0,
    val loadedAt: String? = null,
)

@Serializable
data class DatasetRefreshResult(
    val panels: Int,
    val poles: Int,
    val sourceRows: Int,
    val loadedAt: String,
    val durationMs: Long,
)
