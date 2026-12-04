package tech.codeabsolute.curbcheck

import org.maplibre.spatialk.geojson.BoundingBox
import org.maplibre.spatialk.geojson.Point
import org.maplibre.spatialk.geojson.Position

fun BoundingBox.containsPosition(p: Position): Boolean {
    return p.longitude in west..east && p.latitude in south..north
}

fun BoundingBox.containsPoint(p: Point): Boolean {
    return p.longitude in west..east && p.latitude in south..north
}
