"""Startet den Server und oeffnet den Browser, sobald er antwortet.

Gedacht fuer den Doppelklick auf start.bat - fuer die Entwicklung ist
uvicorn main:app --reload aus der Konsole weiterhin bequemer.
"""

import socket
import threading
import time
import webbrowser

import uvicorn

HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}"


### wartet, bis der Server den Port annimmt, und oeffnet dann den Browser
def browser_oeffnen():
    # bis zu 10 Sekunden in 0,2-Sekunden-Schritten nachfragen
    for _ in range(50):
        try:
            with socket.create_connection((HOST, PORT), timeout=0.2):
                break          # Port antwortet, Server steht
        except OSError:
            time.sleep(0.2)    # noch nicht bereit, gleich nochmal
    webbrowser.open(URL)


if __name__ == "__main__":
    # eigener Thread: uvicorn.run() blockiert, danach kaeme nichts mehr dran
    threading.Thread(target=browser_oeffnen, daemon=True).start()

    print(f"Bewerbungs-Tracker laeuft auf {URL}")
    print("Zum Beenden dieses Fenster schliessen oder Strg+C druecken.\n")
    uvicorn.run("main:app", host=HOST, port=PORT)
