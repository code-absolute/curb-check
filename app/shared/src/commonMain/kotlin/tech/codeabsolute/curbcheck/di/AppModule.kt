package tech.codeabsolute.curbcheck.di

import org.koin.core.annotation.ComponentScan
import org.koin.core.annotation.KoinApplication
import org.koin.core.annotation.Module
import org.koin.core.annotation.Singleton
import org.koin.dsl.bind
import org.koin.dsl.module
import org.koin.plugin.module.dsl.single
import tech.codeabsolute.curbcheck.api.DefaultApi
import tech.codeabsolute.curbcheck.domain.SegmentsRemoteDataSource
import tech.codeabsolute.curbcheck.infrastructure.SegmentsMockRemoteDataSource

@Module
@ComponentScan("tech.codeabsolute.curbcheck")
class AppModule

val mockModule = module {
    single<SegmentsMockRemoteDataSource>().bind<SegmentsRemoteDataSource>()
}

@KoinApplication(modules = [AppModule::class])
class CurbCheckApp

@Singleton
fun provideDefaultApi(): DefaultApi = DefaultApi(
    baseUrl = "http://192.168.0.182:8080"
)
