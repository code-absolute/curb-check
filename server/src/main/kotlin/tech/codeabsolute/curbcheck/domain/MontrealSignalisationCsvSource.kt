package tech.codeabsolute.curbcheck.domain

import java.io.InputStream
import java.net.URI
import java.net.http.HttpClient
import java.net.http.HttpRequest
import java.net.http.HttpResponse
import java.time.Duration

/**
 * Downloads the live extract from the city's open-data portal.
 *
 * The portal rejects the default curl/Java user agents, so a product
 * User-Agent is sent. The response body is handed back as a stream.
 */
class MontrealSignalisationCsvSource(
    private val url: String = DEFAULT_URL,
    private val httpClient: HttpClient = HttpClient.newBuilder()
        .connectTimeout(Duration.ofSeconds(30))
        .followRedirects(HttpClient.Redirect.NORMAL)
        .build(),
) : SignalisationCsvSource {

    override fun open(): InputStream {
        val request = HttpRequest.newBuilder(URI.create(url))
            .header("User-Agent", USER_AGENT)
            .timeout(Duration.ofMinutes(5))
            .GET()
            .build()

        val response = httpClient.send(request, HttpResponse.BodyHandlers.ofInputStream())
        if (response.statusCode() !in 200..299) {
            response.body().close()
            error("SIGNALEC download failed: HTTP ${response.statusCode()} from $url")
        }
        return response.body()
    }

    companion object {
        const val DEFAULT_URL =
            "https://donnees.montreal.ca/dataset/8ac6dd33-b0d3-4eab-a334-5a6283eb7940/resource/7f1d4ae9-1a12-46d7-953e-6b9c18c78680/download/signalisation_stationnement.csv"
        const val USER_AGENT = "curb-check/1.0"
    }
}
