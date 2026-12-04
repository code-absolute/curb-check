package tech.codeabsolute.curbcheck

import io.kotest.assertions.asClue
import io.kotest.assertions.assertSoftly
import io.kotest.core.spec.BeforeTest
import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe
import io.ktor.client.request.get
import io.ktor.client.statement.bodyAsText
import io.ktor.http.HttpStatusCode
import io.ktor.server.testing.testApplication

val resetDatabase: BeforeTest = {
    println("resetDatabase")
}

class ApplicationKoTest : FreeSpec({

    beforeTest(resetDatabase)

    "App start" - {
        "my first test" {
            1 + 2 shouldBe 3
        }

        "hello world" {
            testApplication {
                application {
                    module()
                }
                val response = client.get("/")

                response.asClue {
                    assertSoftly {
                        it.status shouldBe HttpStatusCode.OK
                        it.bodyAsText() shouldBe "Hello, Ktor!"
                    }
                }
            }
        }
    }
})
