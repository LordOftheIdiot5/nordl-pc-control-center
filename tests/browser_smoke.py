import threading
import re
from playwright.sync_api import sync_playwright, expect
import app
with app.make_server(0) as server:
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            expect(page.locator('#cpu')).to_have_text(re.compile(r'%
            page.locator("#auto").uncheck()
            page.locator("#hwinfoFile").set_input_files({"name":"synthetic.csv","mimeType":"text/csv","buffer":b"Date,Time,CPU [W]\n2026-01-01,10:00,42\n"})
            page.locator("#hwinfoData").get_by_text("42",exact=True).wait_for()
            page.locator("#hardwareMetric").select_option("HWiNFO CPU [W]")
            assert "1 measured points" in page.locator("#hardwareTrendStatus").inner_text()
            page.locator("#hwinfoClear").click()
            assert page.locator("#hwinfoData").inner_text()=="No log selected."
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();worker.join(5)
))
            page.locator("#auto").uncheck()
            page.locator("#hwinfoFile").set_input_files({"name":"synthetic.csv","mimeType":"text/csv","buffer":b"Date,Time,CPU [W]\n2026-01-01,10:00,42\n"})
            page.locator("#hwinfoData").get_by_text("42",exact=True).wait_for()
            page.locator("#hardwareMetric").select_option("HWiNFO CPU [W]")
            assert "1 measured points" in page.locator("#hardwareTrendStatus").inner_text()
            page.locator("#hwinfoClear").click()
            assert page.locator("#hwinfoData").inner_text()=="No log selected."
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown();worker.join(5)
