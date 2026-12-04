package tech.codeabsolute.curbcheck.ui

import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import tech.codeabsolute.curbcheck.ui.map.MapScreen

@Composable
fun App() {
    MaterialTheme {
        MapScreen()
    }
}
