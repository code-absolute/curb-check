package tech.codeabsolute.curbcheck.domain

import com.jsoizo.kotlincsv.csvReader
import com.jsoizo.kotlincsv.reader.readAllFromFile
import com.jsoizo.kotlincsv.reader.withHeader

class CsvFileReaderImpl : CsvFileReader {

    val filePath = "signalisation_stationnement.csv"
    val reader = csvReader()

    override fun read(): List<LinkedHashMap<String, String>> {

        val file = this::class.java.classLoader.getResource(filePath)?.file
            ?: error("$filePath is not on the classpath. Run scripts/fetch-signalisation.sh (or ./gradlew :server:fetchSignalisation) first.")

        val rows = reader.readAllFromFile(file).asSequence()
        return rows.withHeader().toList()
    }
}
