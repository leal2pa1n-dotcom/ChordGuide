"""Optional offline smoke test with installed Playwright + chromium."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from harmony import parse_progression, MODE_NAMES
from timeline import KEYS
from presets import PRESETS


def check_page():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=sys.argv[1] if len(sys.argv)>1 else None)
        page = browser.new_page(viewport={"width":1440, "height":965}, offline=True)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto((ROOT / "dist" / "Chord Guide 2.html").as_uri())
        assert page.locator(".slot .cap b").all_text_contents() == "F G Em Am Dm G C".split()
        assert page.locator(".slot").first.locator(".tone").all_text_contents() == "A5 F5 C5".split()
        page.screenshot(path=str(ROOT / "preview.png"), full_page=True)
        for width in (375, 768, 1366, 1920):
            page.set_viewport_size({"width":width, "height":850})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.select_option("#tonic", label="A")
        page.select_option("#mode", label="和声小调")
        page.select_option("#kind", label="七和弦")
        page.fill("#progression", "[2 5] 1 - 0 C/E")
        assert page.locator(".slot .cap b").all_text_contents() == ["Bm7b5", "E7", "AmMaj7", "—", "空", "C/E"]
        assert page.locator(".tone.bass").count() == 1
        page.click("#save")
        page.reload()
        page.select_option("#favorites", index=1)
        assert page.input_value("#progression") == "[2 5] 1 - 0 C/E"
        assert "A 和声小调 七和弦" in page.text_content("#summary")
        page.click("#save")
        assert page.locator("#favorites option").count() == 1
        page.fill("#progression", "[8")
        assert page.is_disabled("#copy") and page.is_disabled("#save")
        page.select_option("#preset", index=1)
        assert page.locator(".measure").count() == 8
        cases = []
        for i, key in enumerate(KEYS):
            for mode in range(len(MODE_NAMES)):
                for seventh in (False, True):
                    seq = PRESETS[(i+mode) % len(PRESETS)][1] + " 1234567 [C/E 5:7] Gsus4 Bbmaj7 0 -"
                    cases.append([seq, key, mode, seventh])
        actual = page.evaluate("args => args.map(a=>parseProgression(...a))", cases)
        for data, result in zip(cases,actual):
            import json
            assert result == json.loads(json.dumps(parse_progression(*data))), data
        assert not errors, errors
        print("PASS offline UI, responsive layout, local favorites, errors and %d JS/Python comparisons" % len(cases))
        browser.close()


if __name__ == "__main__":
    check_page()
