import json
from pathlib import Path

import pandas as pd

from decision import dynamic, solve


def analyse():
    run = json.loads(Path("data/run.json").read_text(encoding="utf8"))
    history = run["last56"]
    for key, q in [
        ("boost", run["quantiles"]),
        ("base", run["baseline"]),
        ("control", [80, 120, 150]),
    ]:
        out = solve([round(x) for x in q], [60, 80, 100, 120, 140], history)
        print(key, {k: v for k, v in out.items() if k not in ("rows", "path")})
        for r in out["rows"]:
            print(r)
        pd.DataFrame(out["rows"]).to_csv(f"data/{key}.csv", index=False)
    for delay in [3, 7, 10]:
        path = dynamic(history, delay, out["classic"] + 20)
        print(delay, sum(r[4] for r in path), sum(r[3] for r in path) / 56)
        pd.DataFrame(
            path, columns=["day", "demand", "in", "stock", "lost", "order"]
        ).to_csv(f"data/delay{delay}.csv", index=False)


if __name__ == "__main__":
    analyse()
