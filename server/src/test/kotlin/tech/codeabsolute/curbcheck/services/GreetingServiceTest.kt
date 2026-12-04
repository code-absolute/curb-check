package tech.codeabsolute.curbcheck.services

import io.kotest.core.spec.style.FreeSpec
import io.kotest.matchers.shouldBe
import tech.codeabsolute.curbcheck.domain.services.GreetingService
import tech.codeabsolute.curbcheck.models.HelloWorld

class GreetingServiceTest : FreeSpec({

    lateinit var service: GreetingService

    beforeTest {
        service = GreetingServiceImpl()
    }

    "greet() returns greeting" {

        val expectedMessage = HelloWorld("Hello World!")

        val message = service.greet()

        message shouldBe expectedMessage
    }
})
