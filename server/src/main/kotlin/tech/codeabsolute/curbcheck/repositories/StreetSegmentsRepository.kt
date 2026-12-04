package tech.codeabsolute.curbcheck.repositories

import tech.codeabsolute.curbcheck.domain.models.StreetSegment

interface StreetSegmentsRepository {
    suspend fun addStreetSegment(streetSegment: StreetSegment)
}
