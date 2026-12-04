package tech.codeabsolute.curbcheck

import android.app.Application
import org.koin.android.ext.koin.androidContext
import org.koin.android.ext.koin.androidLogger
import tech.codeabsolute.curbcheck.di.initKoin

class CurbCheckApplication : Application() {

    override fun onCreate() {
        super.onCreate()

        initKoin {
            androidContext(this@CurbCheckApplication)
            androidLogger()
        }
    }
}
