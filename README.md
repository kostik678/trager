# Bewerbungs-Tracker

Eine kleine Webanwendung, mit der ich meine Bewerbungen verwalte. Sie holt Bewerbungs-E-Mails (gesendete Bewerbungen und eingehende Antworten) automatisch über die **Gmail-API** ab, speichert sie in einer **SQLite**-Datenbank und zeigt sie übersichtlich im Browser an.

Das Projekt habe ich mir selbst erarbeitet – mit offiziellen Dokumentationen und KI-gestützter Entwicklung.

## Funktionen

- Import von E-Mails über die Gmail-API (OAuth 2.0, nur Lesezugriff)
- Speicherung in SQLite ohne Duplikate (eindeutige Gmail-ID)
- Übersicht aller Bewerbungen mit Status (`neu`, `wait`, `done`)
- Suchbegriffe und Ausschlusswörter direkt im Browser verwalten; daraus wird automatisch die Gmail-Suchanfrage gebaut
- Einzelne Einträge löschen oder alle Mails leeren (Suchbegriffe bleiben erhalten)
- Start per Doppelklick (`start.bat`), der Browser öffnet sich automatisch

## Technik

| Bereich | Werkzeug |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Datenbank | SQLite (`sqlite3`, parametrisierte Abfragen) |
| Oberfläche | Jinja2-Templates, HTML, eigenes CSS |
| Schnittstelle | Gmail-API (Google API Client, OAuth 2.0) |
| Versionsverwaltung | Git, GitHub |

## Aufbau

```
main.py          # FastAPI: Routen (Startseite, Suche, Status, Suchbegriffe)
db.py            # alle Datenbankzugriffe, Aufbau der Gmail-Suchanfrage
get_mails.py     # Anmeldung bei Google und Abruf der E-Mails
start.py         # startet den Server und öffnet den Browser
start.bat        # Start unter Windows per Doppelklick
templates/       # HTML-Seiten (Jinja2)
static/          # CSS
```

## Installation

1. Python 3 installieren, dann im Projektordner:
   ```
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
2. In der Google Cloud Console ein Projekt anlegen, die **Gmail API** aktivieren und einen **OAuth-Client (Desktop-App)** erstellen.
3. Die heruntergeladene Datei als `credentials.json` in den Projektordner legen.
4. `start.bat` ausführen. Beim ersten Start fragt Google nach der Erlaubnis; danach wird `token.json` angelegt.

## Sicherheit

`credentials.json`, `token.json` und die Datenbank enthalten private Daten und sind per `.gitignore` vom Repository ausgeschlossen. Die App fordert nur Lesezugriff auf Gmail an (`gmail.readonly`).
