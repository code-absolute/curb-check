package tech.codeabsolute.curbcheck.domain

import java.io.InputStream

/**
 * Streams the current SIGNALEC extract.
 *
 * The caller owns the returned stream and must close it. Implementations
 * must not buffer the whole CSV: the extract is only needed while it is
 * being parsed.
 */
interface SignalisationCsvSource {

    fun open(): InputStream
}
