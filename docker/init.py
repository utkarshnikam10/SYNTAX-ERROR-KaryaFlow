"""Generate persistent local installation secrets, including on a repeated Compose start."""

import os
import secrets
from pathlib import Path

root = Path("/credentials")
for filename in ("postgres", "django"):
    target = root / filename
    if not target.exists():
        temp = root / (filename + ".new")
        temp.write_text(secrets.token_urlsafe(48), encoding="ascii")
        temp.chmod(0o444)
        os.replace(temp, target)
