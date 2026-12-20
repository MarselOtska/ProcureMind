from pathlib import Path
from playwright.sync_api import sync_playwright
def check(url,offline=False):
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        page=browser.new_page()
        page.set_default_timeout(12000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:errors.append(r.url) if r.method!='GET' else None)
        if offline:
            def fixture(route):
                name=route.request.url.split('/ProcureMind/')[1].split('?')[0] or 'index.html'
                f=Path('public-build')/name
                if f.is_file():route.fulfill(path=f)
                else:route.fulfill(status=404)
            page.route(url+'**',fixture)
        page.goto(url)
        page.locator('a.primary').first.click()
        page.locator('#ask').click()
        page.locator('#answer strong').wait_for()
        assert '§4.2' in page.locator('#answer').inner_text()
        assert not page.locator('#upload, #reviewBox form').count()
        page.locator('#predict').click()
        assert 'Price' in page.locator('#prediction').inner_text()
        for name,selector in [('lab','#matrix table'),('audit','#events li'),('policy','#hits h2')]:
            page.locator('[data-view='+name+']').click()
            page.wait_for_selector(selector)
        assert not errors,errors
        print('Read-only replay passed',url)
        browser.close()
if __name__=='__main__':check('https://fixture.invalid/ProcureMind/',True)
