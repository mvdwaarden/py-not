import os
import requests
from playwright.sync_api import sync_playwright

URL = "https://www.kinepolis.be/nl/films/dune-part-three/HO00013472/"
# Kinepolis toont datums meestal als 'za 16 jan' of '16/01/2027'
ZOEKTERMEN = ["16 jan", "16/01/2027", "16 januari"]
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "dune-kinepolis-check-9821")


def check_voorstellingen():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(locale="nl-BE")
        page.goto(URL, wait_until="networkidle", timeout=60000)

        # Cookiebanner wegklikken indien aanwezig
        try:
            page.get_by_role("button", name="Akkoord").click(timeout=5000)
        except Exception:
            pass

        # Optioneel: filter op een specifieke bioscoop (haal het #-teken weg):
        # page.get_by_text("Kinepolis Antwerpen").first.click()

        page.wait_for_timeout(3000)
        inhoud = page.inner_text("body").lower()
        browser.close()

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