"""Shared parallel-scanline fill primitive used by the fill-style generators.

Given a polygon, a line angle, and a perpendicular row spacing, return the segments
where each scan line crosses the polygon. Satin uses lines perpendicular to the major
axis (each crossing IS a stitch); long-and-short uses lines along it (each crossing is
broken into staggered stitches).
"""

from __future__ import annotations

import math

from shapely.geometry import GeometryCollection, LineString, MultiLineString, Polygon

Point = tuple[float, float]
Segment = tuple[int, Point, Point]  # (row index, start, end)


def _explode(geom) -> list[LineString]:
    if geom.is_empty:
        return []
    if isinstance(geom, LineString):
        return [geom]
    if isinstance(geom, (MultiLineString, GeometryCollection)):
        return [g for g in geom.geoms if isinstance(g, LineString) and not g.is_empty]
    return []


def scan_segments(poly: Polygon, line_angle_deg: float, spacing_mm: float) -> list[Segment]:
    theta = math.radians(line_angle_deg)
    ux, uy = math.cos(theta), math.sin(theta)  # along the scan line
    vx, vy = -uy, ux  # perpendicular (row stepping direction)

    minx, miny, maxx, maxy = poly.bounds
    corners = [(minx, miny), (minx, maxy), (maxx, miny), (maxx, maxy)]
    vproj = [cx * vx + cy * vy for cx, cy in corners]
    uproj = [cx * ux + cy * uy for cx, cy in corners]
    vmin, vmax = min(vproj), max(vproj)
    umin, umax = min(uproj), max(uproj)
    half = (umax - umin) / 2 + 1.0
    midu = (umin + umax) / 2

    segments: list[Segment] = []
    if spacing_mm <= 0:
        return segments
    row = 0
    offset = vmin + spacing_mm / 2
    while offset <= vmax:
        cx, cy = offset * vx, offset * vy
        center = (cx + midu * ux, cy + midu * uy)
        a = (center[0] - half * ux, center[1] - half * uy)
        b = (center[0] + half * ux, center[1] + half * uy)
        for seg in _explode(poly.intersection(LineString([a, b]))):
            coords = list(seg.coords)
            if len(coords) >= 2:
                segments.append((row, coords[0], coords[-1]))
        offset += spacing_mm
        row += 1
    return segments
