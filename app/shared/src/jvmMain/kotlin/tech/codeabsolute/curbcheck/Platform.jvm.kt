package tech.codeabsolute.curbcheck

class JVMPlatform: Platform {
    override val name: String = "Java ${System.getProperty("java.version")}"
}

actual fun getPlatform(): Platform = JVMPlatform()

actual val currentFileSystem: FileSystem = FileSystem.SYSTEM
