# Original sensor-based prototype (kept for reference)

These three files are copied **unchanged** from the original TruckGuard repository:

| File | What it does |
|---|---|
| `prepare_dataset.py` | Merges smartphone accelerometer, linear-acceleration, gyroscope and magnetometer files from a public driver-behaviour dataset into one CSV and labels aggressive left/right turns as `risk = 1`. |
| `train_model.py` | Trains a 100-tree Random Forest on those 16 sensor features and saves `models/truckguard_model.pkl`. |
| `gps_service.py` | Temporary test GPS table used by the original dashboard map. |

## Important

* The raw dataset (`data/driverBehaviorDataset/`) and the generated `data/truckguard_dataset.csv` were **not** in the repository, so this pipeline cannot be re-run from this download. If you have the dataset, copy these scripts back to the root of your original repository, where they expect `data/` and `models/` folders.
* The scripts split rows at random into training and test sets. Neighbouring readings from the same driving session then appear in both sets, which tends to make scores look better than they would on new sessions. Splitting by `session_id` would give a fairer estimate.
* The original app's sliders (fatigue, distraction, speed risk, vehicle risk) did not feed this model; it scored one fixed sample row.
* The original `app.py` is not copied here because it contains hard-coded demo passwords. It remains in your repository history.
* The new application (`app.py` and `app_pages/`) uses a different, fully reproducible driver-risk model trained on **synthetic** data. See the README in the project root.
