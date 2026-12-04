package tech.codeabsolute.curbcheck.domain

interface CsvFileReader {

    fun read(): List<LinkedHashMap<String, String>>
}