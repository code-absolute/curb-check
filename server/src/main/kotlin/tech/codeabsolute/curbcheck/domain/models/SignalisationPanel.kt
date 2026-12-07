package tech.codeabsolute.curbcheck.domain.models

/**
 * One `Réel` row of the city's SIGNALEC parking-sign inventory.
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
