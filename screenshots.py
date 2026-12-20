from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="chrome", headless=True, args=["--enable-unsafe-swiftshader"]
    )
    page = browser.new_page(viewport={"width": 1500, "height": 1030})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8117/")
    page.wait_for_selector("#runs div")
    page.wait_for_timeout(900)
    if page.locator("canvas").count():
        page.locator("#pause").evaluate("e=>e.click()")
    page.screenshot(path="docs/overview.png")
    page.locator('[data-units="100"]').click()
    assert page.locator("#receiptDiff").inner_text() == "+10 units"
    assert page.locator("#orderDiff").inner_text() == "0 units"
    page.locator('[data-units="120"]').click()
    page.locator("a.primary").first.click()
    page.wait_for_selector("form", timeout=5000)
    page.screenshot(path="docs/investigation.png")
    assert page.locator("#sheet img").evaluate("e=>e.naturalWidth>0")
    page.locator("#field").select_option(label="Netto")
    assert "12.000,00" in page.locator("#source").inner_text()
    page.locator("#zoom").click()
    page.locator("#zoom").click()
    page.locator("#file").set_input_files("web/invoice.pdf")
    page.wait_for_timeout(500)
    page.locator("textarea").fill("Review delivered units with receiving.")
    page.get_by_text("Record decision").click()
    page.get_by_text("Decision saved", exact=False).wait_for(timeout=4000)
    page.get_by_role("button", name="Audit trail", exact=True).click()
    page.get_by_text("Review delivered units with receiving.").first.wait_for()
    page.locator("#kind").select_option(label="Decisions")
    page.locator("#search").fill("receiving")
    assert page.locator("#events li").count() > 0
    page.locator("#search").fill("No such event found")
    page.get_by_text("No events to show").wait_for(timeout=2000)
    page.locator("#search").fill("")
    page.locator("#kind").select_option(label="All events")
    page.get_by_text("Model lab", exact=True).click()
    page.wait_for_selector("#matrix table")
    page.screenshot(path="docs/laboratory.png")
    page.locator("#pick").select_option("3")
    assert page.locator("#comparison tbody tr").count() == 7
    page.locator("#errors").check()
    page.get_by_role("button", name="Business rules").click()
    assert "No errors" in page.locator("#examples").inner_text()
    page.set_viewport_size({"width": 390, "height": 844})
    for name in ["Model lab", "Investigation", "Audit trail"]:
        page.get_by_role("button", name=name, exact=True).click()
        page.wait_for_timeout(200)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
    page.emulate_media(reduced_motion="reduce")
    page.goto("http://127.0.0.1:8117/")
    page.locator("#menu").click()
    page.keyboard.press("Escape")
    assert page.locator("#menu").get_attribute("aria-expanded") == "false"
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    browser.close()
