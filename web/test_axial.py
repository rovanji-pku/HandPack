"""Exercise the E66 assembly on a private local server in a fresh Playwright context."""

import os
import sys
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "e66" / "browser"


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run(page, home):
    def ready(name):
        page.wait_for_selector('#viewport[data-ready*="' + name + '"]')
        return page.locator("#viewport").get_attribute("data-ready")

    def shot(name):
        page.screenshot(path=OUT / (name + ".png"), full_page=True)

    page.set_default_timeout(20000)
    page.goto(home + "?system=e66&mate=1&lang=zh&gap=65")
    files = ready("device-unitree-277.hpm")
    assert all(k in files for k in ("fit-rm_263.hpm", "e66-A01.hpm", "e66-T02.hpm"))
    for pct in [0, 20, 55, 65, 80, 100]:
        page.locator("#amount").fill(str(pct))
    assert "8.8" in page.locator("#details").inner_text()
    assert page.locator("#movie").get_attribute("href").endswith("axial.html?lang=zh")
    for width in [1370, 990, 720, 390, 320]:
        page.set_viewport_size({"width": width, "height": 810})
        assert page.locator("body").evaluate("e=>e.scrollWidth") <= width
    page.set_viewport_size({"width": 1370, "height": 870})
    page.goto(home + "?system=e66&hand=sharpa-wave-w01-r&gap=28&view=pair")
    ready("e66-T03.hpm")
    page.locator('[data-route="tool-1"]').click()
    ready("e66-T30.hpm")
    page.locator('[data-system="r66"]').click()
    ready("r66-bolts.hpm")
    assert page.locator("#movie").get_attribute("href").endswith("film.html")
    page.goto(home + "axial.html?lang=zh")
    page.wait_for_selector("#readings:visible")
    video = page.locator("video")
    page.wait_for_function('document.querySelector("video").readyState >= 2')
    assert abs(video.evaluate("v=>v.duration") - 7.60) < 0.02
    assert video.evaluate("v=>[v.videoWidth,v.videoHeight]") == [1440, 960]
    page.locator("#marks button").nth(3).click()
    page.wait_for_function(
        'Math.abs(document.querySelector("video").currentTime-3.8)<0.02 && !document.querySelector("video").seeking'
    )
    assert [page.locator("#" + k).inner_text() for k in ("gap", "out", "rev")] == [
        "18.40",
        "22.00",
        "6.20",
    ]
    page.wait_for_function('document.querySelector("video").readyState>=3')
    page.wait_for_timeout(500)
    shot("motion")
    page.locator("#speed").click()
    page.wait_for_function('document.querySelector("video").currentTime>3.90')
    assert video.evaluate("v=>v.playbackRate") == 0.25
    page.locator("#marks button").first.click()
    page.wait_for_function('document.querySelector("#out").textContent==="0.00"')
    page.locator("#lang").click()
    assert "Four screws" in page.locator("h1").inner_text()
    for width in (820, 390, 320):
        page.set_viewport_size({"width": width, "height": 840})
        assert page.locator("body").evaluate("e=>e.scrollWidth") <= width
        if width == 390:
            shot("motion-mobile")
    page.locator("#joint").click()
    ready("e66-section.hpm")
    for step in range(5):
        page.locator(f'[data-step="{step}"]').click()
    assert page.locator("#time").input_value() == "1000"
    page.locator("#cut").click()
    ready("e66-station.hpm")
    page.set_viewport_size({"width": 1370, "height": 860})
    page.goto(home + "joint.html?system=e66&demo=key&lang=zh")
    assert "e66-driver.hpm" in ready("device-unitree-277.hpm")
    for i in range(1, 5):
        page.locator(f'[data-ear="{i}"]').click()
        ready("device-unitree-277.hpm")
        assert "ear=" + str(i) in page.url
        for step in [0, 1, 2, 3, 4]:
            page.locator(f'[data-step="{step}"]').click()
        shot(f"key-{i}")
    page.locator("#cut").click()
    assert "unitree" not in ready("e66-driver.hpm")
    page.locator("#cut").click()
    ready("device-unitree-277.hpm")
    page.locator("#lang").click()
    page.locator("#play").click()
    page.wait_for_function(
        'document.querySelector("#time").value>10 && document.querySelector("#time").value<900'
    )
    page.locator("#play").click()
    page.set_viewport_size({"width": 375, "height": 840})
    assert page.locator("body").evaluate("e=>e.scrollWidth") <= 375
    shot("key-mobile")
    page.reload()
    ready("device-unitree-277.hpm")
    assert page.locator('[data-ear="4"]').get_attribute("aria-pressed") == "true"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    handler = partial(Handler, directory=ROOT / "docs")
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        home = f"http://127.0.0.1:{server.server_address[1]}/"
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel=os.environ.get("BROWSER_CHANNEL")
                    or ("msedge" if sys.platform == "win32" else None),
                    headless=True,
                )
                errors = []
                ctx = browser.new_context(viewport={"width": 1370, "height": 870})
                ctx.on("weberror", lambda e: errors.append(str(e.error)))
                ctx.route(
                    "**/*",
                    lambda r: (
                        r.continue_()
                        if r.request.url.startswith((home, "blob:", "data:"))
                        else r.abort()
                    ),
                )
                page = ctx.new_page()
                try:
                    run(page, home)
                    assert not errors, errors
                    print("E66 browser tests passed", flush=True)
                except Exception:
                    page.screenshot(path=OUT / "error.png", full_page=True)
                    print(errors)
                    raise
                finally:
                    browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
