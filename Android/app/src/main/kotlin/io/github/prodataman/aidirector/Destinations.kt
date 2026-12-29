package io.github.prodataman.aidirector

import androidx.compose.runtime.Composable
import io.github.prodataman.aidirector.ui.AboutScreen
import io.github.prodataman.aidirector.ui.FinishedScreen
import io.github.prodataman.aidirector.ui.MakeVideoScreen
import io.github.prodataman.aidirector.ui.ReceiveScreen
import io.github.prodataman.aidirector.ui.ReviewState
import io.github.prodataman.aidirector.ui.SendScreen

@Composable
fun Destinations(graph: AppGraph, screen: Screen, reviews: MutableMap<String, ReviewState>, go: (Screen) -> Unit, back: () -> Unit) {
    when (screen) {
        is Screen.Send -> SendScreen(graph, reviews.getOrPut(screen.id) { ReviewState(graph, screen.id) }, back)
        Screen.Receive -> ReceiveScreen(graph, { go(Screen.Finished) }, back)
        Screen.Finished -> FinishedScreen(graph, back)
        is Screen.MakeVideo -> MakeVideoScreen(graph, reviews.getOrPut(screen.id) { ReviewState(graph, screen.id) },
            finished = { back(); go(Screen.Finished) }, back = back)
        Screen.About -> AboutScreen(back)
        else -> Unit
    }
}
