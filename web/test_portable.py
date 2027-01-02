"""Headless check for the local E66 or R66 files. Requires Playwright."""

from pathlib import Path
import json, os, sys, zipfile
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MODE = "e66" if "--e66" in sys.argv else "r66"
OUT = ROOT / "build" / ("workshop-" + MODE)
BASE = ROOT / ("axial" if MODE == "e66" else "direct")
OUT.mkdir(parents=True, exist_ok=True)


def ready(page, part):
    page.wait_for_selector('#viewport[data-ready*="' + part + '"]', timeout=18000)
    page.wait_for_timeout(130)


def sample(page):
    ready(page, MODE + "-section")
    page.locator('[data-step="4"]').click()
    assert page.locator("#time").input_value() == "1000"
    page.locator("#cut").click()
    ready(page, MODE + "-station")
    with page.expect_download() as dl:
        page.locator("#sample").click()
    with zipfile.ZipFile(dl.value.path()) as reader:
        assert reader.testzip() is None
        for p in (BASE / "fit").glob("*.stl"):
            assert (
                reader.read("HandPack-" + MODE.upper() + "-fit/" + p.name)
                == p.read_bytes()
            )
    page.close()


def main():
    r = json.loads((ROOT / "docs" / (MODE + ".json")).read_text(encoding="utf8"))
    with sync_playwright() as p:
        b = p.chromium.launch(
            channel=os.environ.get("BROWSER_CHANNEL")
            or ("msedge" if sys.platform == "win32" else None),
            headless=True,
        )
        ctx = b.new_context(offline=True, viewport={"width": 1360, "height": 885})
        errors = []
        ctx.on(
            "request",
            lambda q: (
                errors.append(q.url) if q.url.startswith(("https:", "http:")) else None
            ),
        )
        ctx.on("weberror", lambda e: errors.append(str(e.error)))
        page = ctx.new_page()
        page.set_default_timeout(17000)
        try:
            page.goto((BASE / "index.html").as_uri())
            ready(page, MODE + "-bolts")
            page.locator("#lang").click()
            assert "离线版" in page.locator("#switch").inner_text()
            assert page.locator("#viewBar button").count() == 2
            page.locator('#choices [data-select="tool"]').click()
            page.locator("#search").fill("Sharpa")
            assert page.locator("#hits [data-id]").count() == 2
            page.locator('#hits [data-id="tool-sharpa-wave-w01-r"]').click()
            ready(page, MODE + "-T03")
            page.locator('[data-route="tool-1"]').click()
            ready(page, MODE + "-T30")
            page.locator("#amount").fill("70")
            page.locator('[data-toggle="cut"]').click()
            page.screenshot(path=OUT / "selector.png")
            for name in ["plate", "stl"]:
                with page.expect_download() as dl:
                    page.locator('#details [data-file="' + name + '"]').click()
                assert (
                    dl.value.path().read_bytes()
                    == (ROOT / r["families"]["T30"]["files"][name]).read_bytes()
                )
            with page.expect_download() as dl:
                page.locator('#details [data-file="drawing"]').click()
            sheet = dl.value.path().read_text(encoding="utf8")
            assert MODE.upper() in sheet and "T30" in sheet and "100 mm" in sheet
            page.locator("#share").click()
            href = page.locator("#permalink").input_value()
            assert (
                href.startswith(
                    "https://rovanji-pku.github.io/HandPack/?system=" + MODE
                )
                and "handMount=direct" in href
                and "file:" not in href
            )
            page.keyboard.press("Escape")
            with ctx.expect_page() as joint:
                page.locator(".jointDemo").click()
            sample(joint.value)
            page.set_viewport_size({"width": 375, "height": 812})
            assert page.locator("body").evaluate("b=>b.scrollWidth") <= 375
            page.screenshot(path=OUT / "phone.png", full_page=True)
            other = ctx.new_page()
            other.goto((BASE / "fit" / "index.html").as_uri())
            sample(other)
            assert not errors, errors
            print(
                MODE.upper()
                + " portable selector passed. Both instructions and downloads work with networking disabled."
            )
        except:
            print("Browser issues", errors)
            page.screenshot(path=OUT / "error.png")
            raise
        finally:
            b.close()


if __name__ == "__main__":
    main()
