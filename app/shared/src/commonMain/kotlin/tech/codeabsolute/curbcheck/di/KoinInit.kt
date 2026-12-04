package tech.codeabsolute.curbcheck.di

import org.koin.core.KoinApplication
import org.koin.dsl.KoinAppDeclaration
import org.koin.dsl.includes
import org.koin.plugin.module.dsl.startKoin

fun initKoin(config: KoinAppDeclaration? = null): KoinApplication {

    val isMock = false

    return startKoin<CurbCheckApp> {
        includes(config)
        if (isMock) {
            modules(mockModule)
        }
    }
}
