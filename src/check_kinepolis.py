import os
import requests
from playwright.sync_api import sync_playwright

URL = "https://www.kinepolis.be/nl/films/dune-part-three/HO00013472/"
# Kinepolis toont datums meestal als 'za 16 jan' of '16/01/2027'
DATUM = ["za 16 jan"]
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "dune-kinepolis-check-9821")
PROFILE_DIR = "./chrome_profile"


def check_voorstellingen():
    gevonden = False
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=False,
            ignore_default_args=["--enable-automation"],
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )
        context = browser.new_context(
            storage_state="./state/kinepolis_state.json",
            locale="nl-BE",
            timezone_id="Europe/Brussels",
            viewport={"width": 1280, "height": 960},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        )

        # Verberg navigator.webdriver extra goed
        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = context.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        #page.pause()
        # Pauses execution and opens the Playwright Inspector
        try:
            page.get_by_role("button", name="Bekijk voorstellingsuren").click(timeout=15000)
            page.get_by_role("button", name="Scroll next").click(click_count=5)
            tab = page.get_by_role("tab", name=DATUM[0])
            gevonden = tab and tab.count() > 0
            #context.storage_state(path="kinepolis_state.json")
        except Exception as e:
            page.screenshot(path="error_screenshot.png", full_page=True)
            print("Pagina titel was:", page.title())
            raise e


    if gevonden:
        bericht = f"Nieuwe voorstellingen gevonden op Kinepolis ({DATUM[0]})!"
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=bericht.encode("utf-8"),
            headers={
                "Title": f"Dune: Part Three - {DATUM[0]}",
                "Click": URL,
                "Tags": "clapper,ticket",
            },
        )
        print("Melding verstuurd:", bericht)
    else:
        print(f"Nog geen voorstellingen voor {DATUM[0]}.")


if __name__ == "__main__":
    check_voorstellingen()