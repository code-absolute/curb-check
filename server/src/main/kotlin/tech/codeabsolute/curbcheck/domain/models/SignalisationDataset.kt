package tech.codeabsolute.curbcheck.domain.models

import java.time.Instant

/**
 * The transformed SIGNALEC extract held in memory.
 *
 * Only the parsed panels are retained; the CSV they came from is discarded
 * once [tech.codeabsolute.curbcheck.domain.SignalisationCsvParser] returns.
 */
data class SignalisationDataset(
    val panels: List<SignalisationPanel>,
    val sourceRows: Int,
    val loadedAt: Instant,
) {
    val poleCount: Int = panels.mapTo(HashSet()) { it.poleId }.size
}
