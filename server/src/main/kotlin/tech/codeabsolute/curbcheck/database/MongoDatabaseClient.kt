package tech.codeabsolute.curbcheck.database

import com.mongodb.ConnectionString
import com.mongodb.MongoClientSettings
import com.mongodb.ServerApi
import com.mongodb.ServerApiVersion
import com.mongodb.kotlin.client.coroutine.MongoClient
import com.mongodb.kotlin.client.coroutine.MongoDatabase
import org.bson.Document
import tech.codeabsolute.curbcheck.config.AppConfig

class MongoDatabaseClient(
    private val appConfig: AppConfig,
) : DatabaseClient {

    private val mongoClient by lazy {
        val serverApi = ServerApi.builder()
            .version(ServerApiVersion.V1)
            .build()

        val mongoClientSettings = MongoClientSettings.builder()
            .applyConnectionString(ConnectionString(appConfig.databaseUrl))
            .serverApi(serverApi)
            .build()

        MongoClient.create(mongoClientSettings)
    }

    override fun getDatabase(databaseName: String): MongoDatabase? = try {
        mongoClient.getDatabase(databaseName)
    } catch (e: Exception) {
        println("Failed get database $databaseName - $e")
        null
    } finally {
        mongoClient.close()
    }

    override suspend fun pingDatabase(databaseName: String): String = try {
        val database = mongoClient.getDatabase(databaseName)
        val document = database.runCommand(Document("ping", 1))
        "Successfully pinged $databaseName database - ${document.toJson()}"
    } catch (e: Exception) {
        "Failed to ping your deployment - $e"
    } finally {
        mongoClient.close()
    }
}
