import json
import os
from pathlib import Path

APP_NAME = "File Downloader"
APP_VERSION = "0.1.0"

BASE_DIR = Path(__file__).resolve().parents[2]
TEMP_DIR = BASE_DIR / "temp"
LOGS_DIR = BASE_DIR / "logs"

APPDATA_DIR = Path(os.getenv("APPDATA", str(Path.home() / ".file-downloader")))
SETTINGS_DIR = APPDATA_DIR / "FileDownloader"
SETTINGS_FILE = SETTINGS_DIR / "settings.json"


def _get_default_output_dir() -> Path:
    music_dir = Path.home() / "Music"
    default_dir = music_dir / APP_NAME
    default_dir.mkdir(parents=True, exist_ok=True)
    return default_dir


def load_output_dir() -> Path:
    default_dir = _get_default_output_dir()
    if not SETTINGS_FILE.exists():
        return default_dir

    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        output_raw = data.get("output_dir")
        if not output_raw:
            return default_dir
        output_dir = Path(output_raw).expanduser()
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir
    except Exception:
        return default_dir


def save_output_dir(path: str | Path) -> Path:
    output_dir = Path(path).expanduser()
    output_dir.mkdir(parents=True, exist_ok=True)
    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(
        json.dumps({"output_dir": str(output_dir)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_dir


OUTPUT_DIR = load_output_dir()

for path in (OUTPUT_DIR, TEMP_DIR, LOGS_DIR, SETTINGS_DIR):
    path.mkdir(parents=True, exist_ok=True)
