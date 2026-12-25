"""Автономный клиент. Исполняется после распаковки decision.zip."""

import asyncio
import json

from js import decodeURIComponent, localStorage, window
from js import document as doc
from pyodide.ffi import create_proxy
from pyodide.http import pyfetch

from decision import solve

el = doc.getElementById
out = doc.querySelector("output")
select = el("copies")


def read(key: str):
    return json.loads(localStorage.getItem(key) or "{}")


def keep():
    localStorage.setItem("stock26.projects", json.dumps(copies))
    localStorage.setItem("stock26.last", select.value)


def key_of(x):
    return f"{x['uid']}-{x['p']}-{x['rid']}"


copies = read("stock26.projects")
active = localStorage.getItem("stock26.last")
old = read("stock26")
if old:
    copies.setdefault(key_of(old), old)
    localStorage.removeItem("stock26")
if window.location.hash:
    incoming = json.loads(decodeURIComponent(window.location.hash[1:]))
    active = key_of(incoming)
    if not copies.get(active, {}).get("dirty"):
        copies[active] = incoming
    window.history.replaceState(None, "", "/static/offline.html")


pending = asyncio.Lock()
blocked = set()


async def sync(event=None, *, retry=False):
    async with pending:
        if not retry:
            blocked.clear()
        await transmit()


async def retry_pending():
    # Некоторые браузеры не посылают событие online при смене сети.
    delay = 3
    while True:
        await asyncio.sleep(delay)
        if any(x.get("dirty") and key not in blocked for key, x in copies.items()):
            await sync(retry=True)
            delay = min(30, 2 * delay)
        else:
            delay = 3


async def manual(event=None):
    if not any(x.get("dirty") for x in copies.values()):
        el("sync").textContent = "Нет изменений для отправки."
        return
    await sync()


async def transmit():
    for item in list(copies.values()):
        if not item.get("dirty") or key_of(item) in blocked:
            continue
        revision = json.dumps(item)
        try:
            r = await pyfetch(
                "/api/sync",
                method="POST",
                headers={"Content-Type": "application/json", "X-Stock": "sync"},
                body=revision,
            )
            if r.ok and revision == json.dumps(item):
                item["dirty"] = False
                keep()
                if copies.get(select.value) is item:
                    el("sync").textContent = "Параметры отправлены на сервер."
            elif 400 <= r.status < 500:
                blocked.add(key_of(item))
                if copies.get(select.value) is not item:
                    continue
                el(
                    "sync"
                ).textContent = "Копия сохранена. Проверьте аккаунт и доступ к проекту."
            elif not r.ok and copies.get(select.value) is item:
                el(
                    "sync"
                ).textContent = "Сервер недоступен. Повторим отправку автоматически."
        except Exception:  # noqa: BLE001 — Pyodide возвращает и сетевые ошибки JS.
            if copies.get(select.value) is item:
                el(
                    "sync"
                ).textContent = (
                    "Изменения на устройстве. Повторим отправку, пока страница открыта."
                )


async def run(event=None):
    x = copies[select.value]
    try:
        a = x["args"].copy()
        a["orders"] = list(map(int, el("orders").value.split()))
        a["stock"] = int(el("stock").value)
        res = solve(history=x["history"], **a)
        out.textContent = (
            "Заказать "
            + str(res["choice"])
            + " шт.\n"
            + "\n".join(
                f"{v['order']:.0f} шт. · CVaR {v['cvar']:.0f} · первое место {v['first']:.1f}%"
                for v in res["rows"]
            )
        )
        if event is not None:
            x.update(args=a, dirty=True)
            keep()
        await sync()
    except ValueError as exc:
        out.textContent = "Проверьте остаток, партии и значения критериев. " + str(exc)


async def show(event=None):
    x = copies[select.value]
    el("stock").value = str(int(x["args"]["stock"]))
    el("orders").value = " ".join(str(int(i)) for i in x["args"]["orders"])
    el("orders").readOnly = bool(x["args"].get("criteria"))
    el("sync").textContent = ""
    keep()
    await run()


def clear(e):
    del copies[select.value]
    keep()
    window.location.reload()


if copies:
    for key, item in copies.items():
        option = doc.createElement("option")
        option.value = key
        option.textContent = item["name"] + " · № " + str(item["rid"])
        select.appendChild(option)
    if active in copies:
        select.value = active
    select.onchange = create_proxy(show)
    el("calc").onclick = create_proxy(run)
    el("remove").onclick = create_proxy(clear)
    el("send").onclick = create_proxy(manual)
    asyncio.ensure_future(retry_pending())
    window.addEventListener("online", create_proxy(sync))
    asyncio.ensure_future(show())
else:
    out.textContent = "Сначала сохраните проект из основной страницы при наличии сети."
