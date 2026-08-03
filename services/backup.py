from __future__ import annotations

import shutil
from pathlib import Path
from datetime import datetime

from data.db import DB_PATH, BASE_DIR

def backup_db() -> str:
    backups_dir = BASE_DIR / "backups"
    backups_dir.mkdir(exist_ok=True)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = backups_dir / f"biblioteca_{ts}.db"
    shutil.copy2(DB_PATH, dest)
    return str(dest)
