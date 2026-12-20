"""Run from Reels with Playwright and Chrome installed."""
import subprocess
import sys
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from reel import run

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as playwright:
    run("-f","lavfi","-i","testsrc2=s=180x320:r=30:d=3",tmp+"/clip.mov")
    run("-f","lavfi","-i","color=red:s=320x180","-frames:v","1",tmp+"/still.jpg")
    with subprocess.Popen([sys.executable,"director.py",tmp,tmp,"serve"],stdout=subprocess.PIPE) as server:
        try:
            assert b"Open" in server.stdout.readline()
            browser = playwright.chromium.launch(channel="chrome")
            page = browser.new_page()
            errors = []
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto("http://127.0.0.1:8765/")
            page.click("#styles")
            expect(page.locator("#choices button")).to_have_count(3,timeout=30000)
            page.locator("#choices button").nth(1).click()
            page.locator("section input").first.fill("0.5")
            expect(page.locator(".frame img").first).to_have_attribute("alt","clip.mov at 0.5 seconds")
            page.get_by_text("↓",exact=True).first.press("Enter")
            expect(page.locator("section select").first).to_have_value("still.jpg")
            page.locator("#choices button").first.click()
            page.locator("#choices button").nth(1).click()
            expect(page.locator("section select").first).to_have_value("still.jpg")
            page.set_viewport_size({"width":375,"height":812})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            with page.expect_download() as saved:
                page.click("#save")
            path = Path(tmp)/"saved.json"
            saved.value.save_as(path)
            page.click("#batch")
            expect(page.locator("video")).to_have_count(3,timeout=120000)
            page.wait_for_function("Array.from(document.querySelectorAll('video')).every(v=>v.readyState>=1)")
            page.set_input_files("#json",path)
            expect(page.locator("#choices button")).to_have_count(0)
            expect(page.locator("section select").first).to_have_value("still.jpg")
            (Path(tmp)/"shots.json").write_text('[{"file":"still.jpg","seconds":3.5}]')
            page.reload()
            expect(page.locator("section")).to_have_count(1)
            expect(page.locator("section select").first).to_have_value("still.jpg")
            expect(page.locator("section input").nth(1)).to_have_value("3.5")
            page.select_option("#motion","ramp")
            expect(page.locator("#sound")).to_be_disabled()
            page.select_option("#look","food")
            page.fill("#place","Seattle")
            page.check("#hook")
            page.click("#social")
            expect(page.locator("article a")).to_have_count(2,timeout=120000)
            page.wait_for_function("document.querySelector('video').readyState>=1")
            with page.expect_download() as cover:
                page.locator("article a").last.click()
            assert cover.value.suggested_filename == "Cover.jpg"
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors, errors
            browser.close()
        finally:
            server.terminate()
