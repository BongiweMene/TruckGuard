"""Central configuration for TruckGuard AI (paths, constants, feature definitions, wording)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"                 # read-only seed (demonstration) data
USER_DATA_DIR = BASE_DIR / "user_data"       # edits made in the app are saved here (git-ignored)
ASSETS_DIR = BASE_DIR / "assets"
IMAGES_DIR = ASSETS_DIR / "images"
MODEL_DIR = BASE_DIR / "models" / "artifacts"
MODEL_FILE = MODEL_DIR / "driver_risk_model.joblib"
METADATA_FILE = MODEL_DIR / "driver_risk_metadata.json"

ROLE_FLEET_MANAGER = "fleet_manager"
ROLE_DRIVER = "driver"
ROLES = (ROLE_FLEET_MANAGER, ROLE_DRIVER)

APP_NAME = "TruckGuard AI"
TAGLINE = "Watch. Protect. Deliver."
AUTHOR = "Bongiwe Mene"
REPO_URL = "https://github.com/BongiweMene/TruckGuard"

# Labels used to mark where a record came from.
ORIGIN_DEMO = "Demonstration (synthetic)"
ORIGIN_USER = "User-entered"
ORIGIN_SIM = "Simulated alert"
ORIGIN_HIST = "Historical demonstration example"

# ----------------------------------------------------------------------------
# Brand colours
# ----------------------------------------------------------------------------
NAVY = "#0B1730"
NAVY_2 = "#14233F"
SLATE = "#2B3A55"
CHARCOAL = "#1E2530"
ORANGE = "#F26B1D"
BLUE = "#2F6FDB"
GREEN = "#1F8A4C"
AMBER = "#C98200"
RED = "#C62828"
GREY = "#6B7789"
LIGHT = "#F3F5F9"

# ----------------------------------------------------------------------------
# Risk categories (model output). Each has a text label AND a symbol so risk is
# never communicated by colour alone.
# ----------------------------------------------------------------------------
RISK_LEVELS = ["Low", "Elevated", "High"]
RISK_STYLE = {
    "Low":      {"color": GREEN, "bg": "#E5F4EA", "symbol": "\u25CF", "word": "LOW"},
    "Elevated": {"color": AMBER, "bg": "#FFF1D6", "symbol": "\u25B2", "word": "ELEVATED"},
    "High":     {"color": RED,   "bg": "#FDE7E7", "symbol": "\u25A0", "word": "HIGH"},
}
RISK_INDEX_WEIGHTS = [0.0, 50.0, 100.0]  # expected-risk index = sum(p_k * weight_k)

SEVERITY_LEVELS = ["Low", "Medium", "High", "Critical"]
SEVERITY_STYLE = {
    "Low":      {"color": BLUE,  "bg": "#E6EEFB", "symbol": "\u25CB", "word": "LOW"},
    "Medium":   {"color": AMBER, "bg": "#FFF1D6", "symbol": "\u25B2", "word": "MEDIUM"},
    "High":     {"color": RED,   "bg": "#FDE7E7", "symbol": "\u25A0", "word": "HIGH"},
    "Critical": {"color": "#7A0F0F", "bg": "#F8D4D4", "symbol": "\u2B24", "word": "CRITICAL"},
}

# ----------------------------------------------------------------------------
# Model features
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class FeatureSpec:
    name: str
    label: str
    unit: str
    minimum: float
    maximum: float
    default: float
    description: str
    integer: bool = False


FEATURES: list[FeatureSpec] = [
    FeatureSpec("speeding_per_100km", "Speeding events", "per 100 km", 0.0, 30.0, 4.0,
                "Recorded speed-limit exceedances per 100 km over a 30-day window."),
    FeatureSpec("harsh_braking_per_100km", "Harsh braking events", "per 100 km", 0.0, 20.0, 2.5,
                "Hard-braking events per 100 km over a 30-day window."),
    FeatureSpec("harsh_cornering_per_100km", "Harsh cornering events", "per 100 km", 0.0, 15.0, 1.5,
                "Aggressive left/right turn events per 100 km (the behaviour the original sensor prototype targeted)."),
    FeatureSpec("avg_weekly_hours", "Average weekly hours driven", "hours", 20.0, 84.0, 48.0,
                "Average hours driven per week. Included as an exposure indicator, not a fatigue measurement."),
    FeatureSpec("night_driving_pct", "Night driving share", "%", 0.0, 100.0, 20.0,
                "Share of driving time between 22:00 and 05:00."),
    FeatureSpec("incidents_12m", "Recorded safety incidents (12 months)", "count", 0.0, 6.0, 0.0,
                "Number of recorded safety incidents in the previous 12 months.", integer=True),
    FeatureSpec("inspection_overdue_days", "Vehicle inspection overdue", "days", 0.0, 90.0, 0.0,
                "Days the assigned vehicle's scheduled inspection is overdue (0 = not overdue).", integer=True),
]
FEATURE_NAMES = [f.name for f in FEATURES]
FEATURE_BY_NAME = {f.name: f for f in FEATURES}

# ----------------------------------------------------------------------------
# Wording used across the app
# ----------------------------------------------------------------------------
PROTOTYPE_NOTICE = (
    "TruckGuard AI is an AI-assisted safety and decision-support prototype. It is not a certified "
    "transport safety system and cannot guarantee accident prevention. It does not replace trained safety "
    "personnel, statutory inspections, legal compliance, emergency procedures or professional judgement."
)
SYNTHETIC_NOTICE = (
    "All fleet, driver, trip, alert and inspection records shown here are fictional demonstration data unless "
    "marked 'User-entered'. Model scores are illustrative: the model is trained on a synthetic dataset and has "
    "not been validated on real driver or accident data."
)
HUMAN_REVIEW_NOTICE = (
    "Model output is decision support only. It must not be used to penalise, dismiss or block a driver. "
    "A qualified person should review any assessment before action is taken."
)

# Distinguish tests/CI from the interactive app.
RANDOM_SEED = 42
