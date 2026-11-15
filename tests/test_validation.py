import math
import unittest
from datetime import date, timedelta

import config
from core import fleet_ops, data_store, validation
from tests.helpers import IsolatedUserData


def valid_features():
    return {s.name: s.default for s in config.FEATURES}


class FeatureValidationTests(unittest.TestCase):
    def test_defaults_are_valid(self):
        clean, errors = validation.validate_features(valid_features())
        self.assertEqual(errors, [])
        self.assertEqual(set(clean), set(config.FEATURE_NAMES))

    def test_missing_value(self):
        values = valid_features()
        del values["speeding_per_100km"]
        _, errors = validation.validate_features(values)
        self.assertEqual(len(errors), 1)

    def test_non_numeric_nan_inf_and_bool(self):
        for bad in ("abc", None, float("nan"), math.inf, True):
            values = valid_features()
            values["harsh_braking_per_100km"] = bad
            _, errors = validation.validate_features(values)
            self.assertEqual(len(errors), 1, repr(bad))

    def test_out_of_range_is_rejected_not_clipped(self):
        values = valid_features()
        values["night_driving_pct"] = 140
        clean, errors = validation.validate_features(values)
        self.assertEqual(len(errors), 1)
        self.assertNotIn("night_driving_pct", clean)

    def test_integer_features_need_whole_numbers(self):
        values = valid_features()
        values["incidents_12m"] = 1.5
        _, errors = validation.validate_features(values)
        self.assertEqual(len(errors), 1)

    def test_require_valid_raises(self):
        values = valid_features()
        values["avg_weekly_hours"] = 5
        with self.assertRaises(validation.ValidationError):
            validation.require_valid_features(values)


class RecordValidationTests(unittest.TestCase):
    def vehicle(self, **kw):
        base = dict(truck_id="TRK-009", vehicle_type="Rigid flatbed", registration="DEMO-009-EC", status="Active",
                    inspection_status="Passed", mileage_km=1000, lat=-33.9, lon=25.6)
        base.update(kw)
        return base

    def test_valid_vehicle(self):
        self.assertEqual(validation.validate_vehicle_record(self.vehicle()), [])

    def test_invalid_vehicle_fields(self):
        self.assertTrue(validation.validate_vehicle_record(self.vehicle(truck_id="")))
        self.assertTrue(validation.validate_vehicle_record(self.vehicle(truck_id="bad id!")))
        self.assertTrue(validation.validate_vehicle_record(self.vehicle(status="Flying")))
        self.assertTrue(validation.validate_vehicle_record(self.vehicle(lat=120)))
        self.assertTrue(validation.validate_vehicle_record(self.vehicle(mileage_km=-5)))

    def test_inspection_rules(self):
        ok = {"Tyres": "Pass", "Braking system": "Pass"}
        self.assertEqual(validation.validate_inspection({"inspector": "A", "date": date.today(), "notes": ""}, ok), [])
        self.assertTrue(validation.validate_inspection({"inspector": "", "date": date.today(), "notes": ""}, ok))
        self.assertTrue(validation.validate_inspection({"inspector": "A", "date": date.today() + timedelta(days=2), "notes": ""}, ok))
        failing = {"Tyres": "Fail"}
        self.assertTrue(validation.validate_inspection({"inspector": "A", "date": date.today(), "notes": ""}, failing))
        self.assertEqual(validation.validate_inspection({"inspector": "A", "date": date.today(), "notes": "worn"}, failing), [])

    def test_derived_inspection_status(self):
        self.assertEqual(validation.derive_inspection_status({"a": "Pass", "b": "Pass"}), "Passed")
        self.assertEqual(validation.derive_inspection_status({"a": "Pass", "b": "Fail"}), "Failed")
        self.assertEqual(validation.derive_inspection_status({"a": "Pass", "b": "Not checked"}), "Incomplete")

    def test_alert_update_needs_notes_to_close(self):
        self.assertTrue(validation.validate_alert_update("Resolved", ""))
        self.assertEqual(validation.validate_alert_update("Under review", ""), [])


class WorkflowTests(IsolatedUserData):
    def test_add_vehicle_and_reject_duplicate(self):
        rec = dict(truck_id="TRK-009", vehicle_type="Rigid flatbed", registration="DEMO-009-EC", assigned_driver_id="",
                   status="Active", inspection_status="Due", cargo_type="General", location_name="Depot", lat=-33.9, lon=25.6,
                   destination="Depot", last_maintenance="2026-09-01", mileage_km=1000)
        self.assertEqual(fleet_ops.upsert_vehicle(rec, editing=False), [])
        trucks = data_store.load("trucks")
        self.assertEqual(len(trucks), 5)
        self.assertEqual(trucks.set_index("truck_id").loc["TRK-009", "data_origin"], config.ORIGIN_USER)
        self.assertTrue(fleet_ops.upsert_vehicle(rec, editing=False))

    def test_driver_assignment_stays_consistent(self):
        fleet_ops.assign_driver("TRK-001", "DRV-002")
        trucks, drivers = data_store.load("trucks"), data_store.load("drivers")
        self.assertEqual(trucks.set_index("truck_id").loc["TRK-001", "assigned_driver_id"], "DRV-002")
        self.assertEqual((trucks["assigned_driver_id"] == "DRV-002").sum(), 1)
        self.assertEqual(drivers.set_index("driver_id").loc["DRV-002", "assigned_truck_id"], "TRK-001")

    def test_record_inspection_updates_truck_and_raises_alert_on_failure(self):
        items = {"Tyres": "Fail", "Braking system": "Pass"}
        errors, ins_id = fleet_ops.record_inspection("TRK-002", "Demo Inspector C", date.today(), items, {}, "Tread worn")
        self.assertEqual(errors, [])
        trucks = data_store.load("trucks").set_index("truck_id")
        self.assertEqual(trucks.loc["TRK-002", "inspection_status"], "Failed")
        self.assertIn(ins_id, set(data_store.load("inspections")["inspection_id"]))
        alerts = data_store.load("safety_alerts")
        self.assertTrue(((alerts["record_type"] == config.ORIGIN_USER) & (alerts["category"] == "Inspection")).any())

    def test_record_inspection_rejects_bad_input(self):
        errors, ins_id = fleet_ops.record_inspection("TRK-002", "", date.today(), {"Tyres": "Pass"}, {}, "")
        self.assertTrue(errors)
        self.assertIsNone(ins_id)

    def test_alert_review_workflow(self):
        self.assertTrue(fleet_ops.update_alert("ALT-001", "Reviewed", ""))
        self.assertEqual(fleet_ops.update_alert("ALT-001", "Reviewed", "Supervisor reviewed (demo)."), [])
        row = data_store.load("safety_alerts").set_index("alert_id").loc["ALT-001"]
        self.assertEqual(row["status"], "Reviewed")
        self.assertTrue(fleet_ops.update_alert("ALT-999", "Reviewed", "x"))

    def test_cargo_check_update(self):
        self.assertEqual(fleet_ops.update_cargo_check("TRP-1001", "Driver dangerous-goods training record", "Complete", "Verified (demo)"), [])
        self.assertTrue(fleet_ops.update_cargo_check("TRP-1001", "No such item", "Complete", ""))
        self.assertTrue(fleet_ops.update_cargo_check("TRP-1001", "Driver dangerous-goods training record", "Bogus", ""))


if __name__ == "__main__":
    unittest.main()
