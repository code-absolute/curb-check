package tech.codeabsolute.curbcheck.database

import com.mongodb.kotlin.client.coroutine.MongoDatabase

interface DatabaseClient {
    fun getDatabase(databaseName: String): MongoDatabase?
    suspend fun pingDatabase(databaseName: String): String
}