package tech.codeabsolute.curbcheck.repositories

import tech.codeabsolute.curbcheck.domain.models.SignalisationDataset
import java.util.concurrent.atomic.AtomicReference

/**
 * In-memory holder for the parsed dataset.
 *
 * A refresh swaps the reference atomically, so readers always see a complete
 * dataset and never a half-parsed one.
 */
class InMemorySignalisationDatasetRepository : SignalisationDatasetRepository {

    private val dataset = AtomicReference<SignalisationDataset?>(null)

    override fun replace(dataset: SignalisationDataset): SignalisationDataset {
        this.dataset.set(dataset)
        return dataset
    }

    override fun current(): SignalisationDataset? = dataset.get()
}
