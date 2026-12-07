package tech.codeabsolute.curbcheck.domain.models

/**
 * One `Réel` row of the city's SIGNALEC parking-sign inventory.
 *
 * The raw CSV row is not kept: only the fields the app needs are carried
 * forward, so the downloaded extract can be released as soon as parsing ends.
 */
data class SignalisationPanel(
    val poleId: Long,
    val panelId: Long,
    val position: Int,
    val text: String,
    val code: String,
    val arrowCode: Int,
    val borough: String?,
    val longitude: Double,
    val latitude: Double,
)
