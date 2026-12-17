from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
import db
import get_mails

app = FastAPI()
BASIS = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASIS / "static"), name="static")
templates = Jinja2Templates(directory=BASIS / "templates")


@app.get("/")
def startseite(request: Request, meldung: str = "", fehler: str = ""):
    return templates.TemplateResponse(request,
    "front.html", {
        "request": request,
        "mails": db.hole_mails(),
        "erlaubte_status": db.ERLAUBTE_STATUS,
        "meldung": meldung,
        "fehler": fehler,
    })


### leert die Mail-Tabelle; Suchbegriffe bleiben erhalten
@app.post("/mails/leeren")
def mails_leeren():
    anzahl = db.alle_mails_loeschen()
    meldung = f"{anzahl} Eintraege geloescht - die Suchwoerter sind geblieben"
    return RedirectResponse(url=f"/?meldung={quote(meldung)}", status_code=303)


### loescht eine einzelne Mail aus der Datenbank
@app.post("/mail/loeschen")
def mail_loeschen(gmail_id: str = Form(...)):
    if db.delete_mail(gmail_id):
        return RedirectResponse(url=f"/?meldung={quote('Eintrag geloescht')}", status_code=303)
    return RedirectResponse(url=f"/?fehler={quote('Eintrag nicht gefunden')}", status_code=303)


### liest die Mails neu von Gmail ein
@app.post("/suchen")
def mails_neu_einlesen():
    try:
        ergebnis = get_mails.mails_importieren()
    except Exception as fehler:
        # an der Aussengrenze faengt man breit: der Nutzer soll eine Meldung
        # sehen und keine 500er-Seite. Innerhalb der Logik waere das falsch.
        return RedirectResponse(url=f"/?fehler={quote(str(fehler))}", status_code=303)

    meldung = f"{ergebnis['eingang']} Antworten und {ergebnis['gesendet']} Bewerbungen eingelesen"
    return RedirectResponse(url=f"/?meldung={quote(meldung)}", status_code=303)

@app.post("/status")
def status_aendern(gmail_id: str = Form(...), status: str = Form(...)):
    db.mail_status_aktualisieren(gmail_id, status)
    return RedirectResponse(url="/", status_code=303)


### baut die Vorschau der Suchanfrage, ohne bei leerer Tabelle abzustuerzen
def _abfrage_vorschau(richtung):
    try:
        return db.build_query(richtung)
    except ValueError as fehler:
        return str(fehler)


### zeigt die Verwaltung der Suchwoerter
@app.get("/begriffe")
def begriffe_seite(request: Request, fehler: str = ""):
    return templates.TemplateResponse(request, "begriffe.html", {
        "begriffe": db.hole_begriffe(),
        "erlaubte_typen": db.ERLAUBTE_TYPEN,
        "erlaubte_richtungen": db.ERLAUBTE_RICHTUNGEN,
        "abfrage_eingang": _abfrage_vorschau("eingang"),
        "abfrage_gesendet": _abfrage_vorschau("gesendet"),
        "fehler": fehler,
    })


### legt ein neues Suchwort an
@app.post("/begriff/neu")
def begriff_neu(
    wort: str = Form(...),
    typ: str = Form(...),
    richtung: str = Form("beide"),
    gruppe: int = Form(1),
):
    try:
        db.begriff_hinzufuegen(wort, typ, richtung, gruppe)
    except ValueError as fehler:
        # die Meldung reist als Parameter in der Adresse zur Seite zurueck
        return RedirectResponse(url=f"/begriffe?fehler={quote(str(fehler))}", status_code=303)
    return RedirectResponse(url="/begriffe", status_code=303)


### loescht ein Suchwort
@app.post("/begriff/loeschen")
def begriff_loeschen(begriff_id: int = Form(...)):
    db.begriff_loeschen(begriff_id)
    return RedirectResponse(url="/begriffe", status_code=303)


### schaltet ein Suchwort an oder aus
@app.post("/begriff/umschalten")
def begriff_umschalten(begriff_id: int = Form(...)):
    db.begriff_umschalten(begriff_id)
    return RedirectResponse(url="/begriffe", status_code=303)