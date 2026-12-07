package tech.codeabsolute.curbcheck.domain

import java.io.InputStream

interface SignalisationCsvSource {

    fun open(): InputStream
}
