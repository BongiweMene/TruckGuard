"""Folium maps. Base-map tiles come from an online tile server; the route, markers and popups are local."""
from __future__ import annotations

import folium
import streamlit as st

import config
from core import route_data

PLACE_COORDS = {
    "Cape Town": (-33.9180, 18.4350),
    "Cape Town Harbor": (-33.9180, 18.4350),
    "George Depot": (-33.9630, 22.4610),
    "Mossel Bay Depot": (-34.1830, 22.1460),
    "Port Elizabeth Depot": (-33.9610, 25.6020),
}
TILES = {"Light (CARTO Positron)": "CartoDB positron", "Standard (OpenStreetMap)": "OpenStreetMap", "Dark (CARTO Dark Matter)": "CartoDB dark_matter"}


def _popup(title: str, lines: list[str]) -> folium.Popup:
    body = "".join(f"<div>{line}</div>" for line in lines)
    return folium.Popup(f'<div style="font-family:Segoe UI,Arial;font-size:13px;min-width:200px"><b>{title}</b>{body}</div>', max_width=300)


def build_route_map(trip: dict | None, trucks, sim_position: tuple[float, float] | None, offset_active: bool, tile_key: str) -> folium.Map:
    pts = route_data.route_points()
    center = pts[len(pts) // 2]
    fmap = folium.Map(location=center, zoom_start=7, tiles=TILES.get(tile_key, "CartoDB positron"), control_scale=True)

    folium.PolyLine(pts, color=config.ORANGE, weight=5, opacity=0.85, dash_array="10 8",
                    tooltip="Illustrative N2 route (schematic, not a navigable road geometry)").add_to(fmap)
    for name, lat, lon in route_data.WAYPOINTS[1:-1]:
        folium.CircleMarker((lat, lon), radius=4, color=config.NAVY, fill=True, fill_color="white", fill_opacity=1,
                            tooltip=name).add_to(fmap)

    origin_name = trip["origin"] if trip else route_data.WAYPOINTS[0][0]
    dest_name = trip["destination"] if trip else route_data.WAYPOINTS[-1][0]
    o = PLACE_COORDS.get(origin_name, pts[0])
    d = PLACE_COORDS.get(dest_name, pts[-1])
    folium.Marker(o, tooltip=f"Origin: {origin_name}", popup=_popup("Origin", [origin_name]),
                  icon=folium.Icon(color="green", icon="play", prefix="fa")).add_to(fmap)
    folium.Marker(d, tooltip=f"Destination: {dest_name}", popup=_popup("Destination", [dest_name]),
                  icon=folium.Icon(color="darkblue", icon="flag-checkered", prefix="fa")).add_to(fmap)

    for _, t in trucks.iterrows():
        is_selected = trip is not None and t["truck_id"] == trip["truck_id"]
        if is_selected and sim_position is not None:
            lat, lon = sim_position
            label = "simulated position"
        else:
            lat, lon = float(t["lat"]), float(t["lon"])
            label = "last-known position (demo)"
        lines = [f'Driver: {t.get("driver_name", "n/a")}', f'Cargo: {t["cargo_type"]}', f'Status: {t["status"]}',
                 f'<i>{label}</i>']
        if is_selected and trip is not None:
            lines.insert(0, f'Trip: {trip["trip_id"]} ({trip["status"]})')
        folium.Marker(
            (lat, lon), tooltip=f'{t["truck_id"]} ({label})', popup=_popup(t["truck_id"], lines),
            icon=folium.Icon(color="red" if (is_selected and offset_active) else "orange" if is_selected else "gray",
                             icon="truck", prefix="fa"),
        ).add_to(fmap)
    return fmap


def build_fleet_map(trucks) -> folium.Map:
    fmap = folium.Map(location=(-33.95, 22.3), zoom_start=6, tiles="CartoDB positron", control_scale=True)
    for _, t in trucks.iterrows():
        folium.Marker(
            (float(t["lat"]), float(t["lon"])), tooltip=f'{t["truck_id"]}: {t["status"]}',
            popup=_popup(t["truck_id"], [f'Driver: {t.get("driver_name", "n/a")}', f'Cargo: {t["cargo_type"]}',
                                         f'Location: {t["location_name"]}', "<i>last-known position (demo data)</i>"]),
            icon=folium.Icon(color="orange", icon="truck", prefix="fa"),
        ).add_to(fmap)
    return fmap


def render(fmap: folium.Map, height: int = 520, key: str = "map") -> None:
    """Show a Folium map. Falls back gracefully if streamlit-folium is missing or its API differs."""
    try:
        from streamlit_folium import st_folium
    except ImportError:
        st.warning("The map needs the 'streamlit-folium' package. Run: pip install -r requirements.txt")
        return
    try:
        st_folium(fmap, height=height, use_container_width=True, returned_objects=[], key=key)
    except TypeError:
        st_folium(fmap, height=height, returned_objects=[], key=key)
    except Exception as exc:  # pragma: no cover - defensive UI fallback
        st.error(f"The map could not be displayed ({type(exc).__name__}). The rest of the page still works.")


MAP_LEGEND = (
    '<div class="legend" role="note">'
    f'<span><i style="background:{config.ORANGE}"></i>Illustrative route (dashed, schematic)</span>'
    f'<span><i style="background:{config.GREEN}"></i>Origin</span>'
    f'<span><i style="background:{config.NAVY}"></i>Destination</span>'
    f'<span><i style="background:#F69730"></i>Selected truck</span>'
    f'<span><i style="background:{config.RED}"></i>Selected truck, outside simulated corridor</span>'
    f'<span><i style="background:#8A8A8A"></i>Other trucks</span></div>'
)
