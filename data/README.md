# Demonstration data

Fleet, trip, alert and inspection rows are **fictional demonstration data** (`data_origin = "Demonstration (synthetic)"`).
Names, registrations, inspectors, dates and events were invented for this prototype and describe no real person, vehicle,
trip or incident. Optional demo accounts in `users.csv` are fictional and store password hashes, not plaintext passwords.

Regenerate the files with `python scripts/generate_demo_data.py`.

| File | Contents |
|---|---|
| `trucks.csv` | Four trucks: ID, type, fictional registration, assigned driver, status, inspection status, cargo, last-known location (coordinates), destination, maintenance date, mileage. |
| `drivers.csv` | Four fictional drivers with a 30-day summary of the seven model inputs. |
| `trips.csv` | Four trips, including the featured scenario TRP-1001: Lerato Maseko, TRK-003, Hydrochloric Acid, 16,000 kg, Cape Town Harbor to Port Elizabeth Depot via the N2. |
| `cargo_checks.csv` | Demonstration documentation / checklist fields for the two hazardous trips (Complete, Pending, Missing). |
| `inspections.csv` | Inspection history headers. |
| `inspection_items.csv` | Latest result for each of eight checklist items per truck. |
| `safety_alerts.csv` | Ten alerts, each labelled "Simulated alert" or "Historical demonstration example". |
| `users.csv` | Optional authentication accounts, created with `python scripts/create_demo_users.py`; contains password hashes, never plaintext passwords. |

## Where your edits go

Changes made in the app are saved as full-table copies in `user_data/` (git-ignored). The files in `data/` are never modified.
To restore the demonstration data, use **Reset demo data** in the sidebar or delete the `user_data` folder.

## Demo account provisioning

Run `python scripts/create_demo_users.py` to create one fleet manager and a driver login for each row in `drivers.csv`.
Set `DEMO_PASSWORD` before running to use a chosen password for all generated accounts. Otherwise, unique random
passwords are generated and printed once; save them securely because they cannot be recovered from the stored hashes.
