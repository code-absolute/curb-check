package tech.codeabsolute.curbcheck.ui.common

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import org.koin.compose.KoinApplication
import org.koin.dsl.koinConfiguration
import org.koin.dsl.module

@Composable
fun ContentPreview(content: @Composable () -> Unit) {
    KoinApplication(
        configuration = koinConfiguration(
            declaration = { modules(previewModules) })
    ) {
        MaterialTheme {
            content()
        }
    }
}

val previewModules = module {

}
