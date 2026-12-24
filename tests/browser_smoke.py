"""Exercise the actual publication in Chromium, including missing data and project subpaths."""
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import shutil
import tempfile
import threading
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def exercise(browser, url):
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    errors = []
    page = browser.new_page(viewport={"width": 1200, "height": 850})
    page.set_default_timeout(5500)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.route("**/assets/tool-metrics.js", lambda r: r.fulfill(body="", content_type="text/javascript"))
    page.goto(url)
    page.locator("#result").wait_for()
    assert page.locator(".number").all_inner_texts() == ["70%", "69%"]
    assert "1 point above" in page.locator("#gap").inner_text()
    assert "cra-arc" in page.locator("#spending").get_attribute("href")
    assert page.locator("#a option").count() == 94
    page.screenshot(path=str(screenshots / "desktop.png"))
    assert page.locator("#pulseBars span").count() == 112
    page.locator("#dial").press("ArrowRight")
    assert "q=Q08" in page.url
    page.locator("#prev").click()
    assert "q=Q07" in page.url
    page.locator("#differences").click()
    first = page.locator("#rows tr").first
    assert first.locator("td").all_inner_texts() == ["70%", "55%", "+15 points"]
    first.locator("button").click()
    assert page.locator("#measure").inner_text() == "“Not at all”"
    page.locator("#reset").click()
    page.locator("#share").click()
    page.wait_for_function("document.querySelector('#status').textContent.length > 0")
    page.locator("#swap").click()
    assert page.locator("#spending").is_hidden()
    assert "1 point below" in page.locator("#gap").inner_text()
    page.locator('[data-id="Q58"]').click()
    assert page.locator("#measure").inner_text() == "“No”"
    page.reload()
    page.locator("#result").wait_for()
    assert "harassment" in page.locator("#question").inner_text()
    page.locator("#all").click()
    page.locator("#filter").fill('<img src=x onerror="alert(1)">')
    assert page.locator("img").count() == 0
    assert page.locator("#export").is_disabled()
    page.locator("#filter").fill("Phoenix")
    assert page.locator("#rows tr").count() > 0
    page.locator("#filter").fill("")
    page.locator("#sort").select_option("fall")
    assert page.locator("#rows tr").first.locator("td").last.inner_text().startswith("-")
    page.locator("#more").click()
    assert page.locator("#rows tr").count() > 8
    with page.expect_download() as download:
        page.locator("#export").click()
    with open(download.value.path(), encoding="utf-8-sig", newline="") as handle:
        assert len(list(csv.DictReader(handle))) == 112 * 4
    page.goto(url + "#q=Q72&a=25-0&b=00-0")
    assert "Suppressed" in page.locator("#scores").inner_text()
    assert "No pair" in page.locator("#readout").inner_text()
    assert page.locator("#pulseBars .chosen i").count() == 0
    assert "Unreported" in page.locator("#chart").inner_text()
    assert "No 2024 comparison" in page.locator("#gap").inner_text()
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(url)
    page.reload()
    page.locator("#result").wait_for()
    page.evaluate("window.scrollTo(0,0)")
    page.screenshot(path=str(screenshots / "mobile.png"))
    page.locator("#groups").click()
    page.locator("#filter").fill("Statistics Canada")
    page.locator("#rows button").first.click()
    assert page.locator("#a").input_value() == "08-0"
    page.locator("#all").click()
    page.locator("#filter").fill("Q93")
    page.locator("#rows button").first.click()
    page.select_option("#a", "95-110")
    page.screenshot(path=str(screenshots / "mobile-long.png"), full_page=True)
    for width in [390, 320, 620, 760, 1024]:
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    page.locator("#methodLink").click()
    assert page.locator("#method").get_attribute("open") is not None
    assert not errors, errors
    page.locator('a[href="./workforce.html"]').click()
    page.locator('#totals strong').first.wait_for()
    assert len(page.locator('#totals strong').all())==3
    page.select_option('#department','Transport Canada')
    assert page.locator('#records article').count()>=2
    page.select_option('#group','executives')
    page.reload()
    page.locator('#records article').first.wait_for()
    assert page.input_value('#group')=='executives'
    with page.expect_download() as result:
        page.click('#csv')
    assert 'Transport Canada' in result.value.path().read_text()
    for width in [1200,390,320]:
        page.set_viewport_size({"width":width,"height":950})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
        page.screenshot(path=str(screenshots / f"workforce-{width}.png"))
    assert not errors,errors
    page.goto(url)
    page.route("**/survey-2024.json", lambda r: r.fulfill(status=500))
    page.reload()
    page.locator("#method[open]").wait_for()
    assert "could not load" in page.locator("#loading").inner_text()
    page.close()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(ROOT / "dist", Path(tmp) / "publicservicepulse")
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=tmp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(executable_path=os.environ.get("CHROME_BIN"))
                exercise(browser, f"http://127.0.0.1:{server.server_port}/publicservicepulse/")
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
    print("Desktop and mobile comparisons passed")


if __name__ == "__main__":
    main()
