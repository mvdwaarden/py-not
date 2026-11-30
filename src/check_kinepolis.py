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
        context = p.chromium.launch_persistent_context(
            user_data_dir="./chrome_profile",
            channel="chrome",
            headless=False,
            locale="nl-BE",
            ignore_default_args=["--enable-automation"],
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        #page.pause()
        # Pauses execution and opens the Playwright Inspector
        try:
            page.get_by_role("button", name="Bekijk voorstellingsuren").click(timeout=15000)
            page.get_by_role("button", name="Scroll next").click(click_count=5)
            tab = page.get_by_role("tab", name=DATUM[0])
            gevonden = tab and tab.count() > 0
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