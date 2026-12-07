package tech.codeabsolute.curbcheck.di

import io.ktor.server.application.Application
import io.ktor.server.application.ApplicationEnvironment
import io.ktor.server.plugins.di.dependencies
import tech.codeabsolute.curbcheck.config.AppConfig
import tech.codeabsolute.curbcheck.database.DatabaseClient
import tech.codeabsolute.curbcheck.database.MongoDatabaseClient
import tech.codeabsolute.curbcheck.domain.GeoJsonFileReader
import tech.codeabsolute.curbcheck.domain.GeoJsonFileReaderImpl
import tech.codeabsolute.curbcheck.domain.MontrealSignalisationCsvSource
import tech.codeabsolute.curbcheck.domain.SignalisationCsvParser
import tech.codeabsolute.curbcheck.domain.SignalisationCsvSource
import tech.codeabsolute.curbcheck.domain.services.DatasetService
import tech.codeabsolute.curbcheck.domain.services.GreetingService
import tech.codeabsolute.curbcheck.domain.services.HelloWorldService
import tech.codeabsolute.curbcheck.domain.services.HelloWorldServiceImpl
import tech.codeabsolute.curbcheck.repositories.HelloWorldRepository
import tech.codeabsolute.curbcheck.repositories.HelloWorldRepositoryImpl
import tech.codeabsolute.curbcheck.repositories.InMemorySignalisationDatasetRepository
import tech.codeabsolute.curbcheck.repositories.SignalisationDatasetRepository
import tech.codeabsolute.curbcheck.repositories.StreetSegmentsRepository
import tech.codeabsolute.curbcheck.repositories.StreetSegmentsRepositoryImpl
import tech.codeabsolute.curbcheck.services.DatasetServiceImpl
import tech.codeabsolute.curbcheck.services.GreetingServiceImpl

fun Application.coreDI(environment: ApplicationEnvironment) = dependencies {

    provide<ApplicationEnvironment> { environment }

    provide(AppConfig::class)
    provide<GeoJsonFileReader>(GeoJsonFileReaderImpl::class)
    provide<GreetingService>(GreetingServiceImpl::class)
    provide<HelloWorldService>(HelloWorldServiceImpl::class)
    provide<HelloWorldRepository>(HelloWorldRepositoryImpl::class)
    provide<StreetSegmentsRepository>(StreetSegmentsRepositoryImpl::class)

    provide<SignalisationCsvSource> {
        MontrealSignalisationCsvSource(
            url = environment.config.propertyOrNull("signalisation.url")?.getString()
                ?: MontrealSignalisationCsvSource.DEFAULT_URL
        )
    }
    provide(SignalisationCsvParser::class)
    provide<SignalisationDatasetRepository>(InMemorySignalisationDatasetRepository::class)
    provide<DatasetService>(DatasetServiceImpl::class)

    provide<DatabaseClient>(MongoDatabaseClient::class)
}
