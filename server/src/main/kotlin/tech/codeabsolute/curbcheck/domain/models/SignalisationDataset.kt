package tech.codeabsolute.curbcheck.domain.models

import java.time.Instant

/** The parsed SIGNALEC extract held in memory. */
data class SignalisationDataset(
    val panels: List<SignalisationPanel>,
    val sourceRows: Int,
    val loadedAt: Instant,
) {
    val poleCount: Int = panels.mapTo(HashSet()) { it.poleId }.size
}
