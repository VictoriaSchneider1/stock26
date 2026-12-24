"""Дамп БД и копия моделей. Повторный запуск через 24 ч при флаге --daily."""

import argparse
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


def backup():
    load_dotenv()
    url = make_url(os.environ["DATABASE_URL"])
    folder = Path("backups") / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder.mkdir(parents=True, mode=0o700)
    tmp = folder / "stock.dump.part"
    subprocess.run(
        [
            "pg_dump",
            "--no-password",
            "-Fc",
            "-h",
            url.host or "localhost",
            "-p",
            str(url.port or 5432),
            "-U",
            url.username,
            "-d",
            url.database,
            "-f",
            str(tmp),
        ],
        check=True,
        env={**os.environ, "PGPASSWORD": url.password or ""},
    )
    subprocess.run(
        ["pg_restore", "--list", str(tmp)], check=True, stdout=subprocess.DEVNULL
    )
    shutil.copytree("models_store", folder / "models_store")
    tmp.rename(folder / "stock.dump")
    print("Резервная копия", folder, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--daily", action="store_true")
    args = parser.parse_args()
    while True:
        try:
            backup()
        except (OSError, subprocess.CalledProcessError) as e:
            if not args.daily:
                raise
            print("Ошибка копирования. Проверьте pg_dump и доступ к БД.", e, flush=True)
            time.sleep(600)
        else:
            if not args.daily:
                break
            time.sleep(86400)
