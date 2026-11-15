"""Route intelligence: illustrative N2 corridor map with a clearly labelled deviation simulation."""
import streamlit as st

import config
from components import maps
from components.layout import card, esc, footer, notice, page_header, section_title, show, synthetic_notice
from components.risk_badges import status_badge
from core import analytics, data_store, route_data

page_header("Route Intelligence", "An illustrative N2 corridor with last-known truck positions and a simulated corridor check.",
            "images/highway.jpg", "Illustration of a highway with an N2 gantry sign")
synthetic_notice()
notice("warn", "The route is a SCHEMATIC line joining approximate town coordinates. It is not a verified, navigable road route. "
               "There is no live GPS, live traffic, weather, road-closure data or route optimisation in this prototype. "
               "The route data also holds no structure-height or vehicle-restriction information.", "Illustrative only.")

trips = data_store.load("trips")
fleet = analytics.fleet_overview()
trips = trips[trips["status"].isin(["In transit", "Scheduled", "Delayed"])]
if trips.empty:
    notice("info", "No active or scheduled trips in the current data.")
    footer()
    st.stop()

labels = {r.trip_id: f"{r.trip_id}: {r.origin} \u2192 {r.destination} ({r.truck_id})" for r in trips.itertuples()}
default_index = list(labels).index("TRP-1001") if "TRP-1001" in labels else 0
trip_id = st.selectbox("Trip", list(labels), index=default_index, format_func=labels.get, key="rt_trip")
trip = trips[trips["trip_id"] == trip_id].iloc[0].to_dict()
truck_row = fleet[fleet["truck_id"] == trip["truck_id"]]
truck = truck_row.iloc[0] if not truck_row.empty else None

section_title("Corridor check simulation")
c1, c2, c3 = st.columns(3)
progress = c1.slider("Progress along the illustrative route (%)", 0, 100, int(trip["progress_pct"]), key=f"rt_prog_{trip_id}")
offset = c2.slider("Simulated sideways offset (km)", 0.0, 5.0, 0.0, 0.1, key=f"rt_off_{trip_id}",
                   help="Moves the simulated truck east of the route to test the corridor check.")
threshold = c3.number_input("Approved corridor half-width (m)", min_value=50, max_value=5000, value=500, step=50, key=f"rt_thr_{trip_id}")

lat, lon = route_data.point_at_fraction(progress / 100)
lat, lon = route_data.offset_point(lat, lon, east_km=offset, north_km=0)
distance = route_data.distance_to_route_m(lat, lon)
outside = distance > threshold

if outside:
    notice("danger", f"SIMULATION: the simulated position is about {distance:,.0f} m from the illustrative route, outside the {int(threshold)} m corridor. "
                     "In a real system, a person would review this.", "Outside corridor.")
else:
    notice("ok", f"SIMULATION: the simulated position is about {distance:,.0f} m from the illustrative route, inside the {int(threshold)} m corridor.", "Inside corridor.")

tile_key = st.selectbox("Map style", list(maps.TILES), key="rt_tiles")
maps.render(maps.build_route_map(trip, fleet, (lat, lon), outside, tile_key), height=520, key=f"rt_map_{trip_id}")
show(maps.MAP_LEGEND)
st.caption("Base-map tiles are loaded online from OpenStreetMap or CARTO; the route, markers and popups are local data. "
           "Without an internet connection the markers and route still draw on a blank background.")

section_title("Route information")
a, b, c = st.columns(3)
total = route_data.route_length_km()
with a:
    card("Trip", [("Trip", esc(trip["trip_id"])), ("Status", status_badge(trip["status"])), ("Route reference", esc(trip["route_ref"])),
                  ("Recorded progress", f'{int(trip["progress_pct"])}%')])
with b:
    card("Truck and driver", [("Truck", esc(trip["truck_id"])), ("Driver", esc(truck["driver_name"]) if truck is not None else "n/a"),
                              ("Last-known location", esc(truck["location_name"]) if truck is not None else "n/a"),
                              ("Cargo", f'{esc(trip["cargo_type"])} ({int(trip["cargo_load_kg"]):,} kg)')])
with c:
    card("Corridor (schematic)", [("Approx. full-route length", f"{total:,.0f} km"),
                                  ("Simulated position", f"{lat:.3f}, {lon:.3f}"),
                                  ("Distance from route", f"{distance:,.0f} m"), ("Waypoints", str(len(route_data.WAYPOINTS)))])
footer()
