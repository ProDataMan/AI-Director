package io.github.prodataman.aidirector

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import io.github.prodataman.aidirector.ui.ReviewState

/** Send, Receive and Finished screens arrive in the next task. */
@Composable
fun Destinations(graph: AppGraph, screen: Screen, reviews: Map<String, ReviewState>, back: () -> Unit) {
    Text("Coming next: $screen")
}
