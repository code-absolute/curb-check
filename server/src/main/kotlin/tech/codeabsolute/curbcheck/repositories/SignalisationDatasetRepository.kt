package tech.codeabsolute.curbcheck.repositories

import tech.codeabsolute.curbcheck.domain.models.SignalisationDataset

interface SignalisationDatasetRepository {

    fun replace(dataset: SignalisationDataset): SignalisationDataset

    fun current(): SignalisationDataset?
}
