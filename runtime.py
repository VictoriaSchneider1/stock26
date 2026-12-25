"""Восстановление локальных ресурсов при чистом клонировании проекта."""

import hashlib
import json
import urllib.request
from pathlib import Path

from tools.build_pwa import build

folder = Path("app/static/runtime")
folder.mkdir(exist_ok=True)
for name, digest in json.loads(Path("runtime.json").read_text()).items():
    path = folder / name
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == digest:
        continue
    with urllib.request.urlopen(
        "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/" + name, timeout=90
    ) as r:
        content = r.read()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(name)
    path.write_bytes(content)


build()
