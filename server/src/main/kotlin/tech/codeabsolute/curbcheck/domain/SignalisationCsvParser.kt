package tech.codeabsolute.curbcheck.domain

import com.jsoizo.kotlincsv.csvReader
import com.jsoizo.kotlincsv.reader.read
import tech.codeabsolute.curbcheck.domain.models.SignalisationPanel
import java.io.InputStream

/** The panels kept from the extract and how many CSV rows were read. */
data class ParsedSignalisation(
    val panels: List<SignalisationPanel>,
    val sourceRows: Int,
)

/**
 * Transforms the SIGNALEC CSV into [SignalisationPanel]s.
 *
 * The stream is consumed row by row, so the raw CSV is never materialized
 * as a whole. Rows that are not `Réel` (planned, removed, archived) and rows
 * without coordinates are dropped.
 */
class SignalisationCsvParser {

    fun parse(input: InputStream): ParsedSignalisation =
        csvReader().read(input) { rows ->
            val rowIterator = rows.iterator()
            if (!rowIterator.hasNext()) {
                return@read ParsedSignalisation(emptyList(), 0)
            }

            val columns = rowIterator.next().map { it.trim() }
            val poleIdColumn = columns.indexOf("POTEAU_ID_POT")
            val panelIdColumn = columns.indexOf("PANNEAU_ID_PAN")
            val positionColumn = columns.indexOf("POSITION_POP")
            val textColumn = columns.indexOf("DESCRIPTION_RPA")
            val codeColumn = columns.indexOf("CODE_RPA")
            val arrowColumn = columns.indexOf("FLECHE_PAN")
            val stateColumn = columns.indexOf("DESCRIPTION_REP")
            val boroughColumn = columns.indexOf("NOM_ARROND")
            val longitudeColumn = columns.indexOf("Longitude")
            val latitudeColumn = columns.indexOf("Latitude")

            var sourceRows = 0
            val panels = ArrayList<SignalisationPanel>()

            while (rowIterator.hasNext()) {
                val row = rowIterator.next()
                sourceRows++

                if (row.getOrNull(stateColumn)?.trim() != "Réel") continue

                val longitude = row.getOrNull(longitudeColumn)?.toDoubleOrNull() ?: continue
                val latitude = row.getOrNull(latitudeColumn)?.toDoubleOrNull() ?: continue
                val poleId = row.getOrNull(poleIdColumn)?.toLongOrNull() ?: continue
                val panelId = row.getOrNull(panelIdColumn)?.toLongOrNull() ?: continue

                panels += SignalisationPanel(
                    poleId = poleId,
                    panelId = panelId,
                    position = row.getOrNull(positionColumn)?.toIntOrNull() ?: 0,
                    text = row.getOrNull(textColumn).orEmpty(),
                    code = row.getOrNull(codeColumn).orEmpty(),
                    arrowCode = row.getOrNull(arrowColumn)?.toIntOrNull() ?: 0,
                    borough = row.getOrNull(boroughColumn)?.takeIf { it.isNotBlank() },
                    longitude = longitude,
                    latitude = latitude,
                )
            }

            ParsedSignalisation(panels, sourceRows)
        }
}
