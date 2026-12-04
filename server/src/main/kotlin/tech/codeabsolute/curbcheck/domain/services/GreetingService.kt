package tech.codeabsolute.curbcheck.domain.services

import tech.codeabsolute.curbcheck.models.HelloWorld

interface GreetingService {
    suspend fun greet(): HelloWorld
}