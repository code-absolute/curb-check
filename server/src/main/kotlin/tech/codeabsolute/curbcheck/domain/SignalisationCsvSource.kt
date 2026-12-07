package tech.codeabsolute.curbcheck.domain

import java.io.InputStream

/**
 * Streams the current SIGNALEC extract.
 *
 * The caller owns the returned stream and must close it.
 */
interface SignalisationCsvSource {

    fun open(): InputStream
}
