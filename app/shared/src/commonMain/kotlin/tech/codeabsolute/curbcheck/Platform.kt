package tech.codeabsolute.curbcheck

interface Platform {
    val name: String
}

expect fun getPlatform(): Platform