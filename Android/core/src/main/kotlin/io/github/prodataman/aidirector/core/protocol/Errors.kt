package io.github.prodataman.aidirector.core.protocol

import java.io.IOException

/** The peer sent something outside the v1 protocol's bounds. */
class ProtocolException(message: String) : IOException(message)

/** The session proof did not match: wrong or expired key. */
class AuthException(message: String = "The key doesn't match this computer") : IOException(message)

/** The user cancelled a transfer. */
class CancelledException : IOException("Transfer cancelled")
