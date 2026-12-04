package tech.codeabsolute.curbcheck.domain.services

import tech.codeabsolute.curbcheck.models.HelloWorld
import tech.codeabsolute.curbcheck.repositories.HelloWorldRepository

class HelloWorldServiceImpl(
    private val helloWorldRepository: HelloWorldRepository
) : HelloWorldService {

    override suspend fun greet(): HelloWorld {
        val databaseInfo = helloWorldRepository.checkDatabaseConnection()
        return HelloWorld(databaseInfo)
    }
}