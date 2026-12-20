from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1500, "height": 1030})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto("http://127.0.0.1:8117/")
    page.wait_for_selector("form", timeout=5000)
    page.screenshot(path="docs/investigation.png")
    page.locator("#file").set_input_files("web/invoice.pdf")
    page.wait_for_timeout(500)
    page.locator("textarea").fill("Review delivered units with receiving.")
    page.get_by_text("Record decision").click()
    page.get_by_text("Decision saved", exact=False).wait_for(timeout=4000)
    page.get_by_role("button", name="Audit trail", exact=True).click()
    page.get_by_text("Review delivered units with receiving.").first.wait_for()
    page.get_by_text("Model lab", exact=True).click()
    page.wait_for_selector("#matrix table")
    page.screenshot(path="docs/laboratory.png")
    page.locator("#errors").check()
    page.get_by_role("button", name="Business rules").click()
    assert "No errors" in page.locator("#examples").inner_text()
    page.set_viewport_size({"width": 390, "height": 844})
    for name in ["Model lab", "Investigation", "Audit trail"]:
        page.get_by_role("button", name=name, exact=True).click()
        page.wait_for_timeout(200)
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), name
    assert not errors, errors
    browser.close()
