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
    environment("REELS_DIR", rootProject.projectDir.resolve("../Reels").canonicalPath)
    System.getenv("PEER_PYTHON")?.let { environment("PEER_PYTHON", it) }
    testLogging { events("failed"); exceptionFormat = org.gradle.api.tasks.testing.logging.TestExceptionFormat.FULL }
}
