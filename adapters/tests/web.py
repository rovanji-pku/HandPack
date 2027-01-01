"""Exercise the file:// build in an offline Chromium session."""

from pathlib import Path
import os, sys, json, hashlib
from playwright.sync_api import sync_playwright

P = Path(__file__).resolve().parents[1]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else P.parents[0] / "build" / "selector"
OUT.mkdir(exist_ok=True, parents=True)


def launch(pl):
    return pl.chromium.launch(
        channel=os.environ.get("BROWSER_CHANNEL")
        or ("msedge" if sys.platform == "win32" else None),
        headless=True,
        args=[
            "--enable-unsafe-swiftshader",
            "--use-gl=angle",
            "--use-angle=swiftshader",
        ],
    )


def check():
    with sync_playwright() as pl:
        browser = launch(pl)
        p = browser.new_page(viewport={"width": 1400, "height": 868}, offline=True)
        issues = []
        p.set_default_timeout(20000)
        p.on("pageerror", lambda e: issues.append(str(e)))
        p.on(
            "console",
            lambda m: print(m.text[:275], flush=True) if m.type == "error" else None,
        )
        p.on(
            "request",
            lambda r: issues.append(r.url) if r.url.startswith("http") else None,
        )
        p.goto((P / "index.html").as_uri())

        def wait(key):
            p.wait_for_function(
                "k=>document.querySelector('#viewport').dataset.ready===k", arg=key
            )
            p.wait_for_timeout(180)

        def select(side, name):
            p.locator("#choose-" + side).click()
            p.locator("#query").fill(name)
            p.locator("#results .hit").first.click()

        def shot(n):
            p.screenshot(path=OUT / (n + ".png"), full_page=True)

        print("loaded", p.title(), issues, flush=True)
        wait("A49,core,T38")
        assert p.locator("#viewport canvas").count() == 1
        shot("desktop")
        assert "13.85" in p.locator(".trimNote").last.inner_text()
        with p.expect_download() as access:
            p.locator('[data-file="T38-access.step"]').click()
        assert (
            Path(access.value.path()).read_bytes()
            == (P / "library" / "access" / "T38.step").read_bytes()
        )
        p.locator('[data-toolroute="1"]').click()
        wait("A49,core,T49")
        select("arm", "CR12-12")
        wait("A50,core,T49,R50")
        assert p.locator("#rise").is_disabled()
        select("tool", "OmniHand O12")
        wait("A50,core,T50O,R50")
        assert "106.9" in p.locator(".num").inner_text()
        assert "24.4" in p.locator(".trimNote").last.inner_text()
        with p.expect_download() as nested:
            p.locator('[data-file="T50O-access.step"]').click()
        assert (
            Path(nested.value.path()).read_bytes()
            == (P / "library" / "access" / "T50O.step").read_bytes()
        )
        p.locator('[data-toolroute="2"]').click()
        wait("A50,core,T38O,R50")
        p.locator('[data-toolroute="1"]').click()
        wait("A50,core,T50,R50,S63")
        assert "26.5" in p.locator(".trimNote").last.inner_text()
        assert "109" in p.locator(".num").inner_text()
        p.locator('[data-view="1"]').click()
        p.locator("#language").click()
        p.wait_for_timeout(250)
        shot("chinese")
        p.locator("#signals").uncheck()
        p.locator("#reset").click()
        for id0, relative in [
            ("S63-part", "options/S63_O12.step"),
            ("T50-module.step", "tools/T50/module.step"),
            ("T50-face.svg", "tools/T50/face.svg"),
            ("T50-face.dxf", "tools/T50/face.dxf"),
            ("T50-plate.stl", "tools/T50/plate.stl"),
        ]:
            with p.expect_download() as dw:
                p.locator('[data-file="' + id0 + '"]').click()
            dest = OUT / id0
            dw.value.save_as(dest)
            assert dest.read_bytes() == (P / "library" / relative).read_bytes(), id0
        select("tool", "舞肌 2.3")
        p.locator('[data-toolroute="1"]').click()
        wait("A50,core,T23W,R50")
        p.locator('[data-view="2"]').click()
        wait("T23W")
        p.set_viewport_size({"width": 390, "height": 844})
        p.wait_for_timeout(300)
        shot("mobile")
        assert p.evaluate("document.documentElement.scrollWidth") <= 390
        p.locator('[data-side="0"]').click()
        wait("A50")
        p.set_viewport_size({"width": 1100, "height": 720})
        select("arm", "Unitree Z1")
        assert not p.locator("[data-file]").count()
        p.locator("#guide").click()
        assert p.locator("#help").is_visible()
        p.keyboard.press("Escape")
        select("arm", "PiPER")
        p.locator('[data-armroute="1"]').click()
        wait("A40G")
        p.locator('[data-view="0"]').click()
        wait("A40G,core,T23W")
        p.locator("#language").click()
        p.wait_for_timeout(300)
        shot("laptop")
        print("Summary", p.title(), "issues", issues, flush=True)
        assert not issues
        browser.close()


if __name__ == "__main__":
    check()
