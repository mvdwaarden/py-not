import os
import requests
from playwright.sync_api import sync_playwright

URL = "https://www.kinepolis.be/nl/films/dune-part-three/HO00013472/"
# Kinepolis toont datums meestal als 'za 16 jan' of '16/01/2027'
ZOEKTERMEN = ["16 jan", "16/01/2027", "16 januari"]
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "dune-kinepolis-check-9821")
PROFILE_DIR = "./chrome_profile"


def check_voorstellingen():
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
        page.get_by_role("button", name="Bekijk voorstellingsuren").click()
        inhoud = page.content()
    
    gevonden = [term for term in ZOEKTERMEN if term in inhoud]
    if gevonden:
        bericht = f"Nieuwe voorstellingen gevonden op Kinepolis ({', '.join(gevonden)})!"
        requests.post(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=bericht.encode("utf-8"),
            headers={
                "Title": "Dune: Part Three - 16 jan 2027",
                "Click": URL,
                "Tags": "clapper,ticket",
            },
        )
        print("Melding verstuurd:", bericht)
    else:
        print("Nog geen voorstellingen voor 16 januari 2027.")


if __name__ == "__main__":
    check_voorstellingen()