import unittest

import pandas as pd

import config
from core import analytics, data_store, route_data
from tests.helpers import IsolatedUserData


SEED_TABLES = [name for name in data_store.TABLES if name != "users"]


class SeedDataTests(unittest.TestCase):
    def test_all_tables_load_and_are_not_empty(self):
        for name in SEED_TABLES:
            with self.subTest(table=name):
                self.assertFalse(data_store.load_seed(name).empty)

    def test_demo_size_four_trucks_four_drivers(self):
        self.assertEqual(len(data_store.load_seed("trucks")), 4)
        self.assertEqual(len(data_store.load_seed("drivers")), 4)

    def test_featured_scenario_present(self):
        drivers, trucks, trips = (data_store.load_seed(n) for n in ("drivers", "trucks", "trips"))
        self.assertIn("Lerato Maseko", set(drivers["name"]))
        trip = trips[trips["trip_id"] == "TRP-1001"].iloc[0]
        self.assertEqual(trip["truck_id"], "TRK-003")
        self.assertEqual(trip["cargo_type"], "Hydrochloric Acid")
        self.assertEqual(int(trip["cargo_load_kg"]), 16000)
        self.assertEqual(trip["origin"], "Cape Town Harbor")
        self.assertEqual(trip["destination"], "Port Elizabeth Depot")
        self.assertEqual(trip["route_ref"], "N2")
        self.assertIn("TRK-003", set(trucks["truck_id"]))

    def test_references_are_consistent(self):
        trucks, drivers, trips = (data_store.load_seed(n) for n in ("trucks", "drivers", "trips"))
        self.assertTrue(set(trips["truck_id"]) <= set(trucks["truck_id"]))
        self.assertTrue(set(trips["driver_id"]) <= set(drivers["driver_id"]))
        self.assertTrue(set(trucks["assigned_driver_id"]) <= set(drivers["driver_id"]))
        alerts = data_store.load_seed("safety_alerts")
        self.assertTrue(set(alerts["truck_id"]) <= set(trucks["truck_id"]))

    def test_every_record_is_labelled_as_demonstration(self):
        for name in SEED_TABLES:
            frame = data_store.load_seed(name)
            self.assertTrue((frame["data_origin"] == config.ORIGIN_DEMO).all(), name)

    def test_no_private_identifiers_in_data_files(self):
        for path in config.DATA_DIR.glob("*.csv"):
            if path.name == "users.csv":
                continue
            text = path.read_text(encoding="utf-8").lower()
            for needle in ("id number", "date of birth", "password", "passport"):
                self.assertNotIn(needle, text, f"{needle} found in {path.name}")

    def test_truck_003_is_on_the_illustrative_route(self):
        t = data_store.load_seed("trucks").set_index("truck_id").loc["TRK-003"]
        self.assertLess(route_data.distance_to_route_m(float(t["lat"]), float(t["lon"])), 1000)


class KpiTests(IsolatedUserData):
    def test_kpis_match_the_loaded_tables(self):
        k = analytics.kpis()
        self.assertEqual(k["total_trucks"], 4)
        self.assertEqual(k["total_drivers"], 4)
        self.assertEqual(sum(k["risk_counts"].values()) + k["not_assessed"], k["total_drivers"])
        self.assertEqual(k["risk_counts"], {"Low": 3, "Elevated": 0, "High": 1})
        trips = data_store.load("trips")
        self.assertEqual(k["hazardous_trips"], int(trips["is_hazardous"].sum()))

    def test_kpis_follow_edits(self):
        trucks = data_store.load("trucks")
        trucks.loc[0, "inspection_status"] = "Overdue"
        data_store.save("trucks", trucks)
        self.assertEqual(analytics.kpis()["awaiting_inspection"], 3)

    def test_reset_restores_seed(self):
        data_store.save("trucks", data_store.load("trucks").head(2))
        self.assertTrue(data_store.any_modified())
        data_store.reset_all()
        self.assertEqual(len(data_store.load("trucks")), 4)

    def test_reset_preserves_login_lockout_records(self):
        config.USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
        attempts = config.USER_DATA_DIR / "login_attempts.csv"
        attempts.write_text(
            "username,failed_attempts,locked_until\nsam,5,2030-01-01T00:00:00+00:00\n",
            encoding="utf-8",
        )

        data_store.reset_all()

        self.assertTrue(attempts.exists())
        self.assertFalse(data_store.any_modified())


class RouteTests(unittest.TestCase):
    def test_fraction_endpoints(self):
        self.assertEqual(route_data.point_at_fraction(0), route_data.route_points()[0])
        self.assertEqual(route_data.point_at_fraction(1), route_data.route_points()[-1])

    def test_offset_increases_distance(self):
        lat, lon = route_data.point_at_fraction(0.45)
        near = route_data.distance_to_route_m(lat, lon)
        far = route_data.distance_to_route_m(*route_data.offset_point(lat, lon, 0, 3.0))
        self.assertLess(near, 50)
        self.assertGreater(far, 1500)

    def test_route_length_is_plausible(self):
        self.assertTrue(600 < route_data.route_length_km() < 900)


if __name__ == "__main__":
    unittest.main()
