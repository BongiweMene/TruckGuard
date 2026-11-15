"""Illustrative route data and geometry helpers.

The waypoints are approximate coordinates of towns along the N2 and are joined by straight
segments. This is a SCHEMATIC route, not a navigable road geometry.
"""
from __future__ import annotations

import math

WAYPOINTS: list[tuple[str, float, float]] = [
    ("Cape Town Harbor", -33.9180, 18.4350),
    ("Somerset West", -34.0780, 18.8430),
    ("Swellendam", -34.0230, 20.4420),
    ("Riversdale", -34.0930, 21.2610),
    ("Mossel Bay", -34.1830, 22.1460),
    ("George", -33.9630, 22.4610),
    ("Knysna", -34.0360, 23.0470),
    ("Plettenberg Bay", -34.0530, 23.3720),
    ("Humansdorp", -34.0320, 24.7710),
    ("Port Elizabeth Depot", -33.9610, 25.6020),
]

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def route_points() -> list[tuple[float, float]]:
    return [(lat, lon) for _, lat, lon in WAYPOINTS]


def route_length_km() -> float:
    pts = route_points()
    return sum(haversine_m(*pts[i], *pts[i + 1]) for i in range(len(pts) - 1)) / 1000.0


def point_at_fraction(fraction: float) -> tuple[float, float]:
    """Position along the schematic route for fraction in [0, 1]."""
    fraction = min(1.0, max(0.0, float(fraction)))
    pts = route_points()
    seg = [haversine_m(*pts[i], *pts[i + 1]) for i in range(len(pts) - 1)]
    target = fraction * sum(seg)
    walked = 0.0
    for i, length in enumerate(seg):
        if walked + length >= target or i == len(seg) - 1:
            t = 0.0 if length == 0 else (target - walked) / length
            lat = pts[i][0] + t * (pts[i + 1][0] - pts[i][0])
            lon = pts[i][1] + t * (pts[i + 1][1] - pts[i][1])
            return lat, lon
        walked += length
    return pts[-1]


def distance_to_route_m(lat: float, lon: float) -> float:
    """Approximate shortest distance from a point to the schematic route (local flat projection)."""
    pts = route_points()
    lat0 = math.radians(lat)
    kx = math.cos(lat0) * math.pi / 180 * EARTH_RADIUS_M
    ky = math.pi / 180 * EARTH_RADIUS_M

    def xy(p: tuple[float, float]) -> tuple[float, float]:
        return ((p[1] - lon) * kx, (p[0] - lat) * ky)

    best = float("inf")
    for a, b in zip(pts[:-1], pts[1:]):
        (ax, ay), (bx, by) = xy(a), xy(b)
        dx, dy = bx - ax, by - ay
        denom = dx * dx + dy * dy
        t = 0.0 if denom == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / denom))
        px, py = ax + t * dx, ay + t * dy
        best = min(best, math.hypot(px, py))
    return best


def offset_point(lat: float, lon: float, east_km: float, north_km: float) -> tuple[float, float]:
    dlat = north_km / 111.32
    dlon = east_km / (111.32 * math.cos(math.radians(lat)))
    return lat + dlat, lon + dlon
