package tech.codeabsolute.curbcheck.repositories

import tech.codeabsolute.curbcheck.database.DatabaseClient

class HelloWorldRepositoryImpl(
    private val databaseClient: DatabaseClient
) : HelloWorldRepository {

    override suspend fun checkDatabaseConnection(): String {
        return databaseClient.pingDatabase("admin")
    }
}
