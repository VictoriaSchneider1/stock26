"""Проверка Chromium. Запускать только с отдельной тестовой базой."""

import os
import secrets

from playwright.sync_api import sync_playwright

if os.getenv("TEST_DB") != "1":
    raise SystemExit("Запустите отдельный тестовый сервер и задайте TEST_DB=1.")
url = "http://127.0.0.1:" + str(int(os.getenv("TEST_PORT", "8000"))) + "/"
with sync_playwright() as pp:
    b = (
        pp.firefox.launch()
        if os.getenv("TEST_BROWSER") == "firefox"
        else pp.chromium.launch(executable_path=os.getenv("CHROME_PATH"))
    )
    print(b.browser_type.name, b.version)
    c = b.new_context(viewport={"width": 1366, "height": 940})
    p = c.new_page()
    p.on("pageerror", lambda e: print(str(e)[:500]))
    p.goto(url)
    p.fill("input[name=login]", secrets.token_hex(6))
    p.fill("input[name=password]", secrets.token_hex(8))
    p.click("button[value=register]")
    p.locator(".primary .big").wait_for()
    assert p.locator("[name=ratio]").get_attribute("min") == "-9"
    p.locator("details").evaluate_all("items => items.forEach(x => x.open = true)")
    for w in [1366, 1920, 768, 390, 360]:
        p.set_viewport_size({"width": w, "height": 940})
        assert w == p.evaluate("document.documentElement.scrollWidth")
        print(w, p.evaluate("document.documentElement.scrollWidth"))
    p.locator("details").evaluate_all("items => items.forEach(x => x.open = false)")
    p.set_viewport_size({"width": 1366, "height": 940})
    p.get_by_text("Веса и дополнительные критерии", exact=True).click()
    p.locator("summary").filter(has_text="Добавить критерий").last.click()
    p.fill("input[name=label_0]", "Масса")
    p.fill("input[name=scores_0]", "1 2 3 4 5")
    p.click("button[value=solve]")
    p.wait_for_load_state("networkidle")
    assert p.locator("[name=label_0]").input_value() == "Масса"
    p.get_by_text("Веса и дополнительные критерии", exact=True).click()
    p.fill("input[name=label_0]", "")
    p.click("button[value=solve]")
    p.wait_for_load_state("networkidle")
    assert p.locator("[name=label_0]").input_value() == ""
    print("Критерий сохранён и удалён")
    p.set_viewport_size({"width": 360, "height": 940})
    p.wait_for_load_state("networkidle")
    print(p.evaluate("navigator.serviceWorker.ready.then(x=>x.active.state)"))
    p.locator('a[href^="/static/offline"]').click()
    p.locator("output").filter(has_text="Заказать 120 шт.").wait_for(timeout=20000)
    online = p.locator("output").inner_text()
    print(p.locator("output").inner_text())
    c.set_offline(True)
    p.reload()
    p.locator("output").filter(has_text="Заказать 120 шт.").wait_for(timeout=20000)
    assert p.locator("output").inner_text() == online
    print("Совпадение всех строк после отключения сети подтверждено")
    print(p.locator("output").inner_text())
    p.fill("#stock", "40")
    p.click("#calc")
    p.locator("output").filter(has_text="Заказать 100 шт.").wait_for(timeout=10000)
    print("offline", p.locator("output").inner_text())
    if os.getenv("TEST_SHOT"):
        p.screenshot(path=os.environ["TEST_SHOT"])
    p.locator("#sync").filter(has_text="на устройстве").wait_for(timeout=15000)
    c.set_offline(False)
    p.locator("#sync").filter(has_text="отправлены").wait_for(timeout=15000)
    print("sync", p.locator("#sync").inner_text())
    p.click("#send")
    p.locator("#sync").filter(has_text="Нет изменений").wait_for()
    print("Очередь пуста после отправки")
    p.goto(url)
    assert p.locator(".primary .big").inner_text() == "100 шт."
    print("Сервер подтвердил партию 100 после синхронизации")
    p.locator("summary").first.click()
    p.fill("input[name=name] >> nth=0", "Второй проект")
    p.click("button[value=new]")
    p.locator('a[href^="/static/offline"]').click()
    p.wait_for_function('document.querySelectorAll("option").length===2')
    c.set_offline(True)
    p.reload()
    p.wait_for_function('document.querySelectorAll("option").length===2')
    p.select_option("#copies", index=0)
    p.locator("output").filter(has_text="Заказать 100 шт.").wait_for(timeout=15000)
    print("Две локальные копии, переключение без сети прошло")
    b.close()
