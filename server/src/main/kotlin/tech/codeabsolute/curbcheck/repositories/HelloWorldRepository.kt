package tech.codeabsolute.curbcheck.repositories

interface HelloWorldRepository {
    suspend fun checkDatabaseConnection(): String
}
