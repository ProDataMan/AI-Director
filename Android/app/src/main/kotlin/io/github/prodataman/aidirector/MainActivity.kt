package io.github.prodataman.aidirector

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.remember
import io.github.prodataman.aidirector.ui.ProjectsScreen
import io.github.prodataman.aidirector.ui.ReviewScreen
import io.github.prodataman.aidirector.ui.ReviewState
import io.github.prodataman.aidirector.ui.TrimScreen

sealed interface Screen {
    data object Projects : Screen
    data class Review(val id: String) : Screen
    data class Trim(val id: String, val index: Int) : Screen
    data class Send(val id: String) : Screen
    data object Receive : Screen
    data object Finished : Screen
    data class MakeVideo(val id: String) : Screen
    data object About : Screen
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val graph = AppGraph(applicationContext)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme()) {
                Surface {
                    val stack = remember { mutableStateListOf<Screen>(Screen.Projects) }
                    val reviews = remember { mutableMapOf<String, ReviewState>() }
                    fun go(s: Screen) { stack.add(s) }
                    fun back() { if (stack.size > 1) stack.removeAt(stack.lastIndex) }
                    BackHandler(stack.size > 1) { back() }
                    when (val s = stack.last()) {
                        Screen.Projects -> { reviews.clear(); ProjectsScreen(graph, { go(Screen.Review(it)) }, { go(Screen.Receive) }, { go(Screen.Finished) }, { go(Screen.About) }) }
                        is Screen.Review -> ReviewScreen(reviews.getOrPut(s.id) { ReviewState(graph, s.id) },
                            trim = { go(Screen.Trim(s.id, it)) }, send = { go(Screen.Send(s.id)) }, make = { go(Screen.MakeVideo(s.id)) }, back = ::back)
                        is Screen.Trim -> TrimScreen(reviews.getOrPut(s.id) { ReviewState(graph, s.id) }, s.index, ::back)
                        is Screen.Send, Screen.Receive, Screen.Finished, is Screen.MakeVideo, Screen.About -> Destinations(graph, s, reviews, ::go, ::back)
                    }
                }
            }
        }
    }
}
