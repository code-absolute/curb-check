package tech.codeabsolute.curbcheck

import android.os.Build
import okio.FileSystem

class AndroidPlatform : Platform {
    override val name: String = "Android ${Build.VERSION.SDK_INT}"
}

actual fun getPlatform(): Platform = AndroidPlatform()
