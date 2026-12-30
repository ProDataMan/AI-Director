package io.github.prodataman.aidirector.core.protocol

fun ByteArray.hex(): String = joinToString("") { "%02x".format(it) }
