package tech.codeabsolute.curbcheck.domain.services

import tech.codeabsolute.curbcheck.models.HelloWorld

interface HelloWorldService {
    suspend fun greet(): HelloWorld
}