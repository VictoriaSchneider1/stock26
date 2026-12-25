import io

import pandas as pd
from fastapi.responses import Response


def export_result(z: dict, rid: int):
    data = io.BytesIO()
    with pd.ExcelWriter(data, engine="openpyxl") as writer:
        frame = pd.DataFrame(z["output"]["rows"])
        frame[["P10", "P50", "P90"]] = frame.pop("cost").tolist()
        ranks = pd.DataFrame(frame.pop("ranks").tolist(), index=frame.order)
        ranks.columns = [f"Ранг {i + 1}" for i in ranks.columns]
        frame["Место CVaR"] = frame.cvar.rank(method="min").astype(int)
        frame["Место сожаления"] = frame.regret.rank(method="min").astype(int)
        frame.to_excel(writer, sheet_name="Решение", index=False)
        ranks.to_excel(writer, sheet_name="Ранги")
        pd.DataFrame(
            [
                {
                    "скорректировано": z["output"]["adjusted"],
                    "вес": z["output"]["weight"],
                    "заказ": z["output"]["choice"],
                    "классика": z["output"]["classic"],
                }
            ]
        ).to_excel(writer, sheet_name="Итог", index=False)
        pd.DataFrame([z["inputs"]]).to_excel(
            writer, sheet_name="Параметры", index=False
        )
        m = z["model"]
        pd.DataFrame([m["boost"], m["base"]], index=["CatBoost", "Базовая"]).assign(
            run=rid,
            sha256=m["version"],
            forecast=m["forecast"],
            depth=[m["depth"], None],
            iterations=[m["iterations"], None],
            seed=[m["seed"], None],
        ).to_excel(writer, sheet_name="Модели")
        from openpyxl.utils import get_column_letter

        for sheet in writer.book.worksheets:
            sheet.freeze_panes = "B2"
            for j, col in enumerate(sheet.columns, 1):
                width = max(len(str(cell.value)) for cell in col)
                sheet.column_dimensions[get_column_letter(j)].width = min(
                    72, max(14, width + 3)
                )
    return Response(
        data.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=order.xlsx"},
    )
