package tech.codeabsolute.curbcheck.repositories

import tech.codeabsolute.curbcheck.domain.models.SignalisationDataset
import java.util.concurrent.atomic.AtomicReference

class InMemorySignalisationDatasetRepository : SignalisationDatasetRepository {

    private val dataset = AtomicReference<SignalisationDataset?>(null)

    override fun replace(dataset: SignalisationDataset): SignalisationDataset {
        this.dataset.set(dataset)
        return dataset
    }

    override fun current(): SignalisationDataset? = dataset.get()
}
