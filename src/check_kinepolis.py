import os
import requests
from playwright.sync_api import sync_playwright
from pathlib import Path
import sys

URL = "https://www.kinepolis.be/nl/films/dune-part-three/HO00013472/"
#DATUM = ["za 16 jan"]
DATUM = ["di 5 jan"]
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "dune-kinepolis-check-9821")

def get_state_path() -> Path:
    # 1. Als je ./dist/check_kinepolis vanuit je projectmap draait
    cwd_state = Path.cwd() / "state" / "kinepolis_state.json"
    if cwd_state.exists():
        return cwd_state

    # 2. Projectmap (1 niveau boven dist/ bij PyInstaller, of map van het script)
    base_dir = (
        Path(sys.executable).resolve().parent.parent
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent
    )
    return base_dir / "state" / "kinepolis_state.json"


STATE_PATH = get_state_path()

def check_voorstellingen():
    gevonden = False
    with sync_playwright() as p:
        browser = p.chromium.launch(
            channel="chrome",
            headless=False,
            ignore_default_args=["--enable-automation"],
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-dev-shm-usage",
            ],
        )

        state_pad = "./state/kinepolis_state.json"
        context = browser.new_context(
            storage_state=str(STATE_PATH) if STATE_PATH.exists() else None,
            locale="nl-BE",
            timezone_id="Europe/Brussels",
            viewport={"width": 1280, "height": 960},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        )

        context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        page = context.new_page()

        # --- DIAGNOSE LOGGING ---
        # 1. Log elke HTTP fout (zoals 403 Forbidden van Akamai of 500 van de API)
        def log_response(res):
            if res.status >= 400:
                print(f"[HTTP {res.status}] {res.request.method} {res.url}")
                try:
                    # Print eerste 300 tekens van het foutantwoord (indien tekst/JSON)
                    body = res.text()[:300].replace("\n", " ")
                    print(f"   -> Body: {body}")
                except Exception:
                    pass

        # 2. Log mislukte netwerkverzoeken (bijv. geblokkeerd / timeout)
        page.on("requestfailed", lambda req: print(f"[REQ FAILED] {req.url} -> {req.failure}"))

        # 3. Log console-errors en onafgehandelde JS-crashes van de Kinepolis React-app
        page.on("console", lambda msg: print(f"[CONSOLE {msg.type.upper()}] {msg.text}") if msg.type == "error" else None)
        page.on("pageerror", lambda err: print(f"[JS PAGEERROR] {err}"))
        page.on("response", log_response)
        # ------------------------

        print(f"Bezig met laden van: {URL}")
        main_res = page.goto(URL, wait_until="domcontentloaded", timeout=60000)
        print(f"Hoofdpagina status: {main_res.status if main_res else 'Geen response'}")

        # Wacht even zodat achtergrond XHR/API-calls kunnen afronden en gelogd worden
        page.wait_for_timeout(5000)

        try:
            page.get_by_role("button", name="Bekijk voorstellingsuren").click(timeout=15000)
            page.get_by_role("button", name="Scroll next").click(click_count=5)
            tab = page.get_by_role("tab", name=DATUM[0])
            gevonden = tab and tab.count() > 0
        except Exception as e:
            page.screenshot(path="error_screenshot.png", full_page=True)
            print("Pagina titel was:", page.title())
            print("Zichtbare tekst op pagina:", page.locator("body").inner_text()[:500])
            raise e
        finally:
            context.close()
            browser.close()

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