plugins {
    alias(libs.plugins.kotlin.jvm)
    alias(libs.plugins.kotlin.serialization)
}
kotlin { jvmToolchain(21) }
dependencies {
    implementation(libs.bctls)
    implementation(libs.serialization.json)
    testImplementation(libs.junit)
}
tasks.test {
    val reels = rootProject.projectDir.resolve("../Reels")
    // The interop tests run the real receiver: rerun them whenever it or the Python changes.
    inputs.files(reels.resolve("linux_peer.py"), reels.resolve("android_peer_check.py"), reels.resolve("director.py"))
    inputs.property("peerPython", System.getenv("PEER_PYTHON") ?: "")
    inputs.property("ci", System.getenv("CI") ?: "")
    System.getenv("CI")?.let { environment("CI", it) }
    environment("REELS_DIR", reels.canonicalPath)
    System.getenv("PEER_PYTHON")?.let { environment("PEER_PYTHON", it) }
    testLogging { events("failed"); exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL }
}
