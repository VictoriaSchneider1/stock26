"""Детерминированная сборка общего пакета для Pyodide из тех же исходников."""

import hashlib
import io
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "app" / "static"


def artifact() -> bytes:
    out = io.BytesIO()
    with ZipFile(out, "w") as z:
        for path in sorted((ROOT / "decision").glob("*.py")):
            z.writestr(
                ZipInfo("decision/" + path.name),
                path.read_bytes().replace(b"\r\n", b"\n"),
                compress_type=ZIP_DEFLATED,
            )
    return out.getvalue()


def build() -> None:
    data = artifact()
    (STATIC / "decision.zip").write_bytes(data)
    sw = STATIC / "sw.js"
    template = re.sub(
        "stock-pack-[0-9a-f]+", "stock-pack-0", sw.read_text(encoding="utf8")
    )
    h = hashlib.sha256(template.encode())
    for f in sorted(STATIC.glob("*")):
        if f.is_file() and f != sw:
            h.update(f.read_bytes())
    sw.write_text(
        template.replace("stock-pack-0", "stock-pack-" + h.hexdigest()[:14]),
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    build()
