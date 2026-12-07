package tech.codeabsolute.curbcheck.domain.models

import kotlinx.serialization.Serializable

/** What the app currently holds, without exposing the panels themselves. */
@Serializable
data class DatasetStatus(
    val loaded: Boolean,
    val panels: Int = 0,
    val poles: Int = 0,
    val sourceRows: Int = 0,
    val loadedAt: String? = null,
)

/** Summary of one download-and-parse run. */
@Serializable
data class DatasetRefreshResult(
    val panels: Int,
    val poles: Int,
    val sourceRows: Int,
    val loadedAt: String,
    val durationMs: Long,
)
