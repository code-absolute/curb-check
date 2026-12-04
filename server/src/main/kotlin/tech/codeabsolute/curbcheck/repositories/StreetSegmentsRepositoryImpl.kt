package tech.codeabsolute.curbcheck.repositories

import com.mongodb.client.model.Filters.eq
import com.mongodb.client.model.ReplaceOptions
import kotlinx.coroutines.flow.firstOrNull
import tech.codeabsolute.curbcheck.database.DatabaseClient
import tech.codeabsolute.curbcheck.domain.models.StreetSegment
import tech.codeabsolute.curbcheck.dto.StreetSegmentDocument

class StreetSegmentsRepositoryImpl(
    private val databaseClient: DatabaseClient
) : StreetSegmentsRepository {

    override suspend fun addStreetSegment(streetSegment: StreetSegment) {

        val collection = databaseClient.getDatabase("curb_check")
            ?.getCollection<StreetSegmentDocument>(StreetSegmentDocument.COLLECTION_NAME)
            ?: return

        val filter = eq(StreetSegmentDocument::streetId.name, streetSegment.streetId)

        val foundStreetSegment = collection.find(filter).firstOrNull()

        if (foundStreetSegment != null) {
            val replacement = StreetSegmentDocument(
                id = foundStreetSegment.id,
                streetId = streetSegment.streetId,
                streetName = streetSegment.streetName,
                lineString = streetSegment.lineString,
                parkingSings = streetSegment.parkingSigns
            )

            val replaceOptions = ReplaceOptions().upsert(true)
            val replacedStreetSegment = collection.replaceOne(filter, replacement, replaceOptions)

            println("Successfully upserted document with ID: ${replacement.id} - Modified count: ${replacedStreetSegment.modifiedCount}")
        } else {
            val document = StreetSegmentDocument(
                streetId = streetSegment.streetId,
                streetName = streetSegment.streetName,
                lineString = streetSegment.lineString,
                parkingSings = streetSegment.parkingSigns
            )

            val newDocument = collection.insertOne(document)
            println("Successfully inserted new document with ID: ${newDocument.insertedId}")
        }
    }
}
