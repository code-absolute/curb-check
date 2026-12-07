package tech.codeabsolute.curbcheck.repositories

import tech.codeabsolute.curbcheck.domain.models.SignalisationDataset

/** Holds the latest parsed SIGNALEC dataset. */
interface SignalisationDatasetRepository {

    fun replace(dataset: SignalisationDataset): SignalisationDataset

    fun current(): SignalisationDataset?
}
