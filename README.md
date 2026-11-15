<div align="center">

<img src="assets/icons/logo.png" width="96" alt="TruckGuard AI logo"/>

# TruckGuard AI

**Watch. Protect. Deliver.**

An AI-assisted fleet safety, driver-risk and hazardous cargo **decision-support prototype** built with Python and Streamlit.

*Author: Bongiwe Mene &middot; Repository: [BongiweMene/TruckGuard](https://github.com/BongiweMene/TruckGuard)*

</div>

> **Please read.** TruckGuard AI is a prototype. It is not a certified transport safety system and cannot guarantee accident prevention.
> It does not replace trained safety personnel, statutory inspections, legal compliance, emergency procedures or professional judgement.
> All fleet, driver, trip, alert and inspection data are **fictional demonstration data**, and the model is trained on a **synthetic** dataset and has
> **not** been validated on real driver or accident data. Model output needs human review and must never be used on its own to penalise, dismiss or block a driver.

---

## 1. Overview

TruckGuard AI shows how data-driven tools could help a transport operation spot risks *before* and *during* a journey: assessing driver risk,
tracking hazardous cargo documentation, reviewing vehicle inspections, watching a route corridor and managing safety alerts, all in one dashboard.

## 2. Problem statement and motivation

Road transport of hazardous cargo carries risks that depend on people, vehicles, cargo, documentation and routes. Information about each is often
scattered across systems and paperwork, which makes it harder to see when something needs a second look.

The project was inspired by the **Boksburg gas tanker explosion of 24 December 2022**, in which an LPG tanker caught beneath a low railway bridge exploded near a hospital
and homes. Dozens of people died (reported as 41 in January 2023). This project makes **no claim** that such a system would have prevented that event; it simply asks
what better information could help people notice and question earlier.

## 3. Key features

| Page | What it does |
|---|---|
| **Overview** | Landing hero, KPI cards, risk-distribution and comparison charts, cargo and trip breakdowns, recent alerts, featured hazardous trip, fleet snapshot with filters. |
| **Fleet Management** | Search and filter trucks, vehicle details, fleet map, add or edit vehicle records, driver assignment. |
| **Driver Risk Assessment** | Random Forest risk category, class probabilities and 0-100 risk index, an association-based explanation of which inputs mattered, and a what-if form with input validation. |
| **Hazardous Cargo** | Select a cargo trip, review declared risk, checklist and documentation fields, outstanding items and missing-information warnings, plus general hazard information. |
| **Route Intelligence** | Folium map of an illustrative N2 corridor, truck markers, legend, and a corridor-deviation simulation. |
| **Safety Inspections** | Prototype checklist, inspector and date, notes, history; recording an inspection updates the truck's status and raises an alert for failed items. |
| **Alerts and Incidents** | Filter by severity, category, status and record type; mark alerts reviewed with follow-up notes; add alerts. |
| **AI Model Insights** | Model card, held-out evaluation (accuracy vs. baseline, macro F1, confusion matrix), feature importance, limitations, and a retrain button. |
| **Reports** | CSV downloads (fleet, driver risk, hazardous cargo, inspections, alerts) and a one-page PDF summary. |
| **About** | Context, what is implemented vs. demonstration, responsible-use notes, future work. |

## 4. Screenshots

Screenshots must be captured from the running app; none are bundled. See the checklist in [`docs/screenshots/README.md`](docs/screenshots/README.md).
Once you add them, you can show them here, for example: `![Overview](docs/screenshots/01-overview.png)`.

## 5. Technology stack

Python 3.10+ &middot; Streamlit &middot; scikit-learn (Random Forest) &middot; Pandas &middot; NumPy &middot; Plotly &middot; Folium + streamlit-folium &middot; reportlab (PDF) &middot; Pillow.
No database, no backend and no API keys. Data are CSV files.

## 6. Architecture

```
app.py                  entry point: page config, CSS, st.navigation
app_pages/              one script per page (UI only)
components/             reusable UI: styles, KPI cards, badges, charts, maps, sidebar, images
core/                   data store (CSV), validation, analytics, fleet operations, reports, route geometry
models/                 synthetic_data.py -> train_model.py -> model_evaluation.py -> predict.py
data/                   fictional seed data (never modified by the app)
user_data/              your edits (created on first save, git-ignored)
assets/                 images and icons (all local)
tests/                  unit tests
scripts/                regenerate demo data / images; offline smoke test
legacy/sensor_pipeline/ scripts from the original sensor-based prototype
```

UI code never contains business logic: pages call `core/` and `models/`, which have no Streamlit dependency and are unit tested.

Sign in through the app using an account provisioned by `python scripts/create_demo_users.py`. Set `DEMO_PASSWORD` to
provide a shared password, or save the unique randomly generated credentials printed once by the script. Fleet managers
can access all pages; driver accounts currently see only About while driver portal pages are developed.

## 7. The AI model

* **Model:** `RandomForestClassifier` (300 trees, max depth 8, min leaf 3, balanced class weights, fixed seed 42).
* **Task:** classify a driver's 30-day summary as **Low**, **Elevated** or **High** assessed risk.
* **Inputs (7):** speeding, harsh braking and harsh cornering events per 100 km; average weekly hours; night-driving share; recorded incidents in 12 months; days the vehicle inspection is overdue.
  No sensitive personal attributes (age, gender, race, nationality, etc.) are used.
* **Training data:** generated by `models/synthetic_data.py`. Labels come from a transparent hand-written scoring rule plus noise, so the model can only learn that rule.
* **Evaluation:** stratified 75/25 split made *before* anything else; cross-validation uses the training split only; the test split is used once. The app shows accuracy next to the
  majority-class baseline, macro F1, a confusion matrix and permutation importance, all computed at training time and clearly flagged as measuring the synthetic rule, **not** real-world accuracy.
* **Explanations:** for each input, the app replaces the driver's value with a typical low-risk value and shows the change in the risk index. This describes *association*, not cause.
* **Reproducibility:** `python -m models.train_model` regenerates everything. The saved model is rebuilt automatically if it is missing or was made with a different scikit-learn version.

## 8. Demonstration scenario

*Driver Lerato Maseko, truck TRK-003, Hydrochloric Acid, 16,000 kg, Cape Town Harbor to Port Elizabeth Depot via the N2.*
Open **Hazardous Cargo** to review the checklist (two items pending), **Route Intelligence** to see the corridor and run the deviation simulation, and **Driver Risk Assessment**
to see her (fictional) Low assessment next to Thabo Nkosi's High assessment on the scheduled diesel trip TRP-1004, which also has an overdue inspection and missing documentation fields.

## 9. Setup on Windows (VS Code)

1. **Extract** the ZIP, for example to `C:\Users\<you>\projects\TruckGuard-AI`. Keep it separate from your other projects.
2. In VS Code choose **File > Open Folder** and select the extracted `TruckGuard-AI` folder.
3. Open a terminal with **Terminal > New Terminal** (PowerShell) and check Python: `py --version` (3.10 or newer; if missing, install from python.org and tick "Add python.exe to PATH").
4. **Create a virtual environment:**
   ```powershell
   py -m venv .venv
   ```
5. **Install dependencies.** Using the environment's own Python means you do not need to activate it, which avoids PowerShell's script-execution policy error:
   ```powershell
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   (Optionally activate it with `.\.venv\Scripts\Activate.ps1`. If that is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)
   In VS Code, press `Ctrl+Shift+P`, choose **Python: Select Interpreter** and pick `.venv`.
6. **Train the model (optional).** The app does this automatically on first launch, taking a few seconds. To do it yourself:
   ```powershell
   .\.venv\Scripts\python.exe -m models.train_model
   ```
7. **Run the app:**
   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```
   Your browser opens at http://localhost:8501. If Streamlit asks for an email address on first run, just press Enter.
8. **Stop it** with `Ctrl+C` in the terminal.

The map's background tiles need an internet connection; everything else works offline.

## 10. Running the tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t .
```
or, if you prefer pytest:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
```
An extra offline check that runs every page script against a *stub* Streamlit (it catches typos and data errors but not real rendering problems):
```powershell
.\.venv\Scripts\python.exe scripts\smoke_test_pages.py
```

## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `py` is not recognised | Install Python from python.org with "Add python.exe to PATH", then reopen the terminal. |
| `Activate.ps1 cannot be loaded` | Use the `.\.venv\Scripts\python.exe -m ...` commands above, or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. |
| `ModuleNotFoundError: No module named 'streamlit'` (or folium, plotly...) | Dependencies are not installed in the interpreter you are using. Re-run step 5 and run the app with `.\.venv\Scripts\python.exe -m streamlit ...`. |
| `st.navigation` / `st.Page` attribute error | Streamlit is too old. Run `.\.venv\Scripts\python.exe -m pip install --upgrade streamlit`. |
| Map shows no background | Tiles are loaded online. Check your connection; the route and markers still draw. |
| `InconsistentVersionWarning` or the model re-trains | Harmless: the saved model was built with another scikit-learn version, so the app rebuilds it. |
| Port 8501 is busy | Add `--server.port 8502` to the run command. |
| You want the original demo data back | Click **Reset demo data** in the sidebar, or delete the `user_data` folder. |
| Package version conflicts | Create a fresh `.venv` and reinstall. The requirements use compatible ranges rather than exact pins. |

## 12. Editing the project

* **Demo data:** edit `scripts/generate_demo_data.py` and run it, or edit the CSVs in `data/`. See `data/README.md`.
* **Images:** all in `assets/images` and `assets/icons`. `scripts/make_images.py` regenerates the illustrations; `hero.jpg` is the project's own artwork.
* **Model inputs:** change `FEATURES` in `config.py`, the generator in `models/synthetic_data.py`, then retrain.
* **Colours:** `config.py` and `components/styles.py`; Streamlit theme in `.streamlit/config.toml`.

## 13. Publishing to GitHub

Your existing repository is `https://github.com/BongiweMene/TruckGuard`. **Do not overwrite it blindly.** Safer options:

*Option A: new branch in the existing repository (recommended)*
```powershell
git clone https://github.com/BongiweMene/TruckGuard.git
cd TruckGuard
git checkout -b truckguard-ai-v2
# copy the contents of this project into the folder (keep the .git folder), then:
git add .
git commit -m "TruckGuard AI: multipage dashboard, reproducible risk model, tests and docs"
git push -u origin truckguard-ai-v2
```
Open a pull request on GitHub, review the differences, and merge when you are happy. Your original files stay in the history.

*Option B: a separate new repository*
```powershell
cd TruckGuard-AI
git init
git add .
git commit -m "Initial commit: TruckGuard AI"
git branch -M main
git remote add origin https://github.com/<your-username>/<new-repo>.git
git push -u origin main
```
Before pushing, check that `user_data/`, `.venv/` and `.env` are not staged (`git status`). The `.gitignore` already excludes them.

## 14. Limitations and ethical considerations

* Synthetic data and labels: the model reflects a hand-written rule, not real risk. Four demonstration drivers say nothing about a real fleet.
* Hours driven is an exposure indicator, not fatigue detection; the original prototype's fatigue and distraction sliders are not modelled.
* Route, weather, load, road conditions, structure clearances and vehicle telemetry are not modelled.
* The route is schematic, not navigable. There is no live GPS, traffic, weather or road-closure data.
* Checklists and hazard notes are general information. A completed checklist is not proof of legal compliance, and no real permits or certificates are recorded.
* Driver assessments can be wrong and can affect real people if misused. They are for review by a qualified person, with the driver's side heard.
* No login system: the original prototype's hard-coded demo passwords were intentionally not carried over, since they offer no real security. Proper authentication is listed as future work.

## 15. Future improvements (not implemented)

GPS and telematics integration, live fleet tracking, weather and road-condition data, structure-clearance and vehicle-restriction checks in route analysis, driver training recommendations,
maintenance forecasting, a database, authentication with role-based access, historical reporting, and validation against legitimate real-world transport and safety data.

## 16. What was and was not verified before packaging

Verified in the build environment: all Python files compile; **44 unit tests pass** (data, validation, workflows, model training/prediction, route geometry); every page script
runs to completion against a *stub* Streamlit (20 of 20 runs); the model trains reproducibly; CSV and PDF report generation works; local images exist and open.

**Not verified** (the build environment had no internet, so Streamlit, Plotly, Folium and streamlit-folium could not be installed): the app has not been launched in a real
browser, charts and maps have not been seen rendered, `pip install -r requirements.txt` has not been run, and nothing was tested on Windows. Expect to fix small issues on first run, and please
tell the author (or file an issue) about any you find. Screenshots are therefore not included.

## Credits

Author: **Bongiwe Mene**. The illustrations were drawn for this project by `scripts/make_images.py`. `assets/images/hero.jpg` is the project's own existing artwork (please make sure you hold the rights to it).
