import json
import os

from PyQt6.QtCore import QByteArray
from PyQt6.QtGui import QColor, QFont

# ---------------------------------------------------------------------------
# Configuration dir
# ---------------------------------------------------------------------------

try:
    from xdg_base_dirs import xdg_config_home
    CONFIG_DIRECTORY: str = os.path.join(xdg_config_home(), "tcterm")
except ImportError:
    CONFIG_DIRECTORY = os.path.join(os.path.expanduser("~"), ".config", "tcterm")

os.makedirs(CONFIG_DIRECTORY, exist_ok=True)
SETTINGS_FILE_PATH: str = os.path.join(CONFIG_DIRECTORY, "settings.json")


# ---------------------------------------------------------------------------
# Default values
# ---------------------------------------------------------------------------

DEFAULTS: dict = {
    "port": "",
    "baud": "115200",
    "parity": "None",
    "stopbits": "1",
    "autoscroll": True,
    "font_family": "monospace",
    "font_size": 10,
    "highlights": [],
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_settings() -> dict:
    """
    Read settings from disk and return a normalised dictionary.

    Returns DEFAULTS (with empty geometry/state) if the file does not exist
    or cannot be parsed.
    """
    result = dict(DEFAULTS)
    result["geometry_bytes"] = QByteArray()
    result["state_bytes"] = QByteArray()

    if not os.path.exists(SETTINGS_FILE_PATH):
        return result

    try:
        with open(SETTINGS_FILE_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        result["geometry_bytes"] = QByteArray.fromBase64(
            data.get("window_geometry", "").encode()
        )
        result["state_bytes"] = QByteArray.fromBase64(
            data.get("window_state", "").encode()
        )

        app = data.get("app", {})
        result["port"] = app.get("port", "")
        result["baud"] = str(app.get("baud", 115200))
        result["parity"] = app.get("parity", "None")
        result["stopbits"] = str(app.get("stopbits", "1"))
        result["autoscroll"] = app.get("autoscroll", True)

        font = app.get("font", {})
        result["font_family"] = font.get("family", "Consolas")
        result["font_size"] = font.get("pointSize", 10)

        highlights = []
        for rule in app.get("highlights", []):
            color = QColor(rule["color"])
            if color.isValid():
                original = rule["original"]
                highlights.append(
                    {"original": original, "text": original.lower(), "color": color}
                )
        result["highlights"] = highlights

    except Exception as exc:
        print(f"[config] Load error: {exc}")

    return result


def save_settings(
    *,
    geometry: QByteArray,
    state: QByteArray,
    port: str,
    baud: str,
    parity: str,
    stopbits: str,
    autoscroll: bool,
    font: QFont,
    highlights: list[dict],
) -> None:
    """Persist all application settings to disk."""
    try:
        data = {
            "window_geometry": geometry.toBase64().data().decode(),
            "window_state": state.toBase64().data().decode(),
            "app": {
                "port": port,
                "baud": int(baud),
                "parity": parity,
                "stopbits": stopbits,
                "autoscroll": autoscroll,
                "font": {
                    "family": font.family(),
                    "pointSize": font.pointSize(),
                },
                "highlights": [
                    {"original": r["original"], "color": r["color"].name()}
                    for r in highlights
                ],
            },
        }
        with open(SETTINGS_FILE_PATH, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
    except Exception as exc:
        print(f"[config] Save error: {exc}")
