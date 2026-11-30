"""Apply additive schema migrations during the explicit cloud release build."""

import os
import subprocess
import sys

if __name__ == "__main__":
    env = dict(os.environ)
    # Avoid transaction-pooler session restrictions during schema migrations.
    if env.get("DATABASE_URL_UNPOOLED"):
        env["DATABASE_URL"] = env["DATABASE_URL_UNPOOLED"]
    subprocess.run(
        [sys.executable, "manage.py", "migrate", "--noinput"], env=env, check=True
    )
