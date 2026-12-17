"""Holt Bewerbungs-Mails ueber die Gmail-API und speichert sie in der Datenbank.

Kann auf zwei Wegen laufen:
  * python get_mails.py          - direkt aus der Konsole
  * ueber den Button auf der Seite (main.py ruft mails_importieren auf)
"""

import sys
from datetime import datetime
from pathlib import Path

# Unter Windows steht die Konsole oft auf cp1252 - dann wirft schon ein print
# mit Umlaut einen UnicodeEncodeError und der ganze Import bricht ab.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

import db

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]

# absolute Pfade: sonst haengt es davon ab, aus welchem Ordner man startet
BASIS = Path(__file__).resolve().parent
TOKEN_DATEI = BASIS / "token.json"
CREDENTIALS_DATEI = BASIS / "credentials.json"

# welches Gmail-Label zu welcher Richtung gehoert
LABEL = {"eingang": "INBOX", "gesendet": "SENT"}


### besorgt gueltige Zugangsdaten und oeffnet notfalls das Anmeldefenster
def get_credentials():
    creds = None
    if TOKEN_DATEI.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_DATEI), SCOPES)

    # Fall 1: alles in Ordnung
    if creds and creds.valid:
        return creds

    # Fall 2: abgelaufen, aber erneuerbar - ohne Browser nachladen
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            TOKEN_DATEI.write_text(creds.to_json())
            return creds
        except RefreshError:
            # widerrufen oder zu alt: Datei weg, unten faengt die Anmeldung neu an
            print("Token abgelaufen oder widerrufen - neue Anmeldung noetig.")
            TOKEN_DATEI.unlink(missing_ok=True)

    # Fall 3: von vorn anmelden, dabei geht ein Browserfenster auf
    if not CREDENTIALS_DATEI.exists():
        raise FileNotFoundError(
            f"{CREDENTIALS_DATEI.name} fehlt - OAuth-Client in der Google Cloud Console"
            " anlegen und die Datei hierher legen"
        )

    print("Browser wird geoeffnet, bitte im Google-Konto anmelden ...")
    flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_DATEI), SCOPES)
    creds = flow.run_local_server(port=0)
    TOKEN_DATEI.write_text(creds.to_json())
    return creds


### baut das Objekt, ueber das alle Gmail-Aufrufe laufen
def get_service():
    return build("gmail", "v1", credentials=get_credentials())


### zieht aus einer Gmail-Antwort genau die Felder, die in die Datenbank gehoeren
def mail_auslesen(msg, richtung):
    headers = msg["payload"]["headers"]
    # bei gesendeten Mails ist die Firma der Empfaenger, nicht der Absender
    firmen_feld = "To" if richtung == "gesendet" else "From"

    # internalDate kommt in Millisekunden und ist bei jeder Mail gesetzt -
    # anders als der Header "Date", den jeder Absender anders schreibt
    sekunden = int(msg["internalDate"]) / 1000

    return {
        "firma": next((h["value"] for h in headers if h["name"] == firmen_feld), "kein Absender"),
        "subject": next((h["value"] for h in headers if h["name"] == "Subject"), "kein Betreff"),
        "datum": datetime.fromtimestamp(sekunden).strftime("%Y-%m-%d"),
        "snippet": msg["snippet"],
        "gmail_id": msg["id"],
        "richtung": richtung,
    }


### sucht Mails einer Richtung und speichert sie, gibt die Anzahl zurueck
def mails_holen(service, richtung):
    query = db.build_query(richtung)
    print(f"[{richtung}] Abfrage: {query}")

    antwort = service.users().messages().list(
        userId="me",
        q=query,
        labelIds=[LABEL[richtung]],
        maxResults=500,
    ).execute()

    referenzen = antwort.get("messages", [])
    print(f"[{richtung}] gefunden: {len(referenzen)}")

    for referenz in referenzen:
        msg = service.users().messages().get(
            userId="me",
            id=referenz["id"],
            format="full",
        ).execute()

        daten = mail_auslesen(msg, richtung)
        db.save_mail(
            firma=daten["firma"],
            datum=daten["datum"],
            subject=daten["subject"],
            snippet=daten["snippet"],
            richtung=daten["richtung"],
            gmail_id=daten["gmail_id"],
        )
        print(f"  {daten['datum']}  {daten['firma'][:40]}")

    return len(referenzen)


### holt Posteingang und Gesendet; das ruft auch der Button auf der Seite auf
def mails_importieren():
    service = get_service()
    return {
        "eingang": mails_holen(service, "eingang"),
        "gesendet": mails_holen(service, "gesendet"),
    }


def main():
    try:
        ergebnis = mails_importieren()
    except HttpError as fehler:
        print(f"Gmail-Fehler: {fehler}")
        return
    except (FileNotFoundError, ValueError) as fehler:
        print(f"Abbruch: {fehler}")
        return

    print(f"\nFertig: {ergebnis['eingang']} Antworten, {ergebnis['gesendet']} Bewerbungen.")


if __name__ == "__main__":
    main()
