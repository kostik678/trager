import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "mails.db"
ERLAUBTE_STATUS = ("neu", "wait", "done")

# Suchbegriffe: 'plus' muss vorkommen, 'minus' schliesst aus
ERLAUBTE_TYPEN = ("plus", "minus")
# 'beide' gilt fuer Posteingang und Gesendet zugleich
ERLAUBTE_RICHTUNGEN = ("beide", "gesendet", "eingang")
# diese Zeichen wuerden die Gmail-Suchanfrage zerstoeren
VERBOTENE_ZEICHEN = ("(", ")", '"')

def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bewerbungen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                firma TEXT,
                datum TEXT,
                subject TEXT,
                text TEXT,
                richtung TEXT,
                gmail_id TEXT UNIQUE,
                status TEXT DEFAULT 'neu'
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS suchbegriffe (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                wort TEXT NOT NULL,
                typ TEXT NOT NULL,
                gruppe INTEGER NOT NULL DEFAULT 1,
                richtung TEXT NOT NULL DEFAULT 'beide',
                aktiv INTEGER NOT NULL DEFAULT 1,
                UNIQUE(wort, typ, richtung)
            )
        """)
        conn.commit()
    conn.close()


def hole_mails():
    init_db()
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT firma, subject, datum, status, richtung, gmail_id FROM bewerbungen ORDER BY datum DESC"
        ).fetchall()
    conn.close()
    return rows


def mail_status_aktualisieren(gmail_id, status):
    if status not in ERLAUBTE_STATUS:
        return False
    init_db()
    with get_connection() as conn:
            conn.execute(
                "UPDATE bewerbungen SET status = ? WHERE gmail_id = ?",
                (status, gmail_id)
            )
            conn.commit()
    conn.close()
    return True


def save_mail(firma, datum, subject, snippet, richtung, gmail_id):
    init_db()
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO bewerbungen (firma, datum, subject, text, richtung, gmail_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (firma, datum, subject, snippet, richtung, gmail_id))
        conn.commit() 
    conn.close()


### leert die Mail-Tabelle komplett, gibt die Anzahl der geloeschten Zeilen zurueck.
### Die Suchbegriffe bleiben unberuehrt - das ist eine andere Tabelle.
def alle_mails_loeschen():
    init_db()
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM bewerbungen")
        anzahl = cursor.rowcount
        conn.commit()
    conn.close()
    return anzahl


### loescht eine Mail, gibt zurueck ob es sie ueberhaupt gab
def delete_mail(gmail_id):
    init_db()
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM bewerbungen WHERE gmail_id = ?", (gmail_id,))
        geloescht = cursor.rowcount > 0
        conn.commit()
    conn.close()
    return geloescht


# ---------------------------------------------------------------------------
# Suchbegriffe
# ---------------------------------------------------------------------------


### prueft ein Suchwort, bevor es in die Datenbank kommt
def _begriff_pruefen(wort, typ, richtung):
    wort = wort.strip()
    if not wort:
        raise ValueError("Das Suchwort darf nicht leer sein")
    for zeichen in VERBOTENE_ZEICHEN:
        if zeichen in wort:
            raise ValueError(f"Das Zeichen {zeichen} ist im Suchwort nicht erlaubt")
    if typ not in ERLAUBTE_TYPEN:
        raise ValueError(f"Unbekannter Typ: {typ}")
    if richtung not in ERLAUBTE_RICHTUNGEN:
        raise ValueError(f"Unbekannte Richtung: {richtung}")
    return wort


### gibt alle Suchbegriffe fuer die Verwaltungsseite zurueck
def hole_begriffe():
    init_db()
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT id, wort, typ, gruppe, richtung, aktiv
            FROM suchbegriffe
            ORDER BY typ, richtung, gruppe, wort
        """).fetchall()
    conn.close()
    return rows


### legt einen neuen Suchbegriff an
def begriff_hinzufuegen(wort, typ, richtung="beide", gruppe=1):
    wort = _begriff_pruefen(wort, typ, richtung)
    init_db()
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO suchbegriffe (wort, typ, gruppe, richtung)
            VALUES (?, ?, ?, ?)
        """, (wort, typ, gruppe, richtung))
        conn.commit()
    conn.close()
    return True


### loescht einen Suchbegriff, gibt zurueck ob es ihn ueberhaupt gab
def begriff_loeschen(begriff_id):
    init_db()
    with get_connection() as conn:
        cursor = conn.execute("DELETE FROM suchbegriffe WHERE id = ?", (begriff_id,))
        geloescht = cursor.rowcount > 0
        conn.commit()
    conn.close()
    return geloescht


### schaltet einen Suchbegriff an oder aus (1 wird 0, 0 wird 1)
def begriff_umschalten(begriff_id):
    init_db()
    with get_connection() as conn:
        cursor = conn.execute(
            "UPDATE suchbegriffe SET aktiv = 1 - aktiv WHERE id = ?", (begriff_id,)
        )
        geaendert = cursor.rowcount > 0
        conn.commit()
    conn.close()
    return geaendert


### setzt ein einzelnes Wort fuer die Gmail-Suche zusammen
def _wort_formatieren(wort):
    # mehrere Woerter muessen fuer Gmail in Anfuehrungszeichen stehen,
    # sonst sucht Gmail nach jedem Wort einzeln
    if " " in wort:
        return f'"{wort}"'
    return wort


### baut die Gmail-Suchanfrage aus den aktiven Begriffen der Datenbank
def build_query(richtung):
    if richtung not in ("eingang", "gesendet"):
        raise ValueError(f"build_query erwartet 'eingang' oder 'gesendet', bekam: {richtung}")

    init_db()
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT wort, typ, gruppe
            FROM suchbegriffe
            WHERE aktiv = 1 AND richtung IN (?, 'beide')
            ORDER BY gruppe, wort
        """, (richtung,)).fetchall()
    conn.close()

    gruppen = {}   # {1: ["ausbildung", "bewerbung"], 2: [...]}
    minus = []     # ["-amazon", "-from:noreply@example.de"]

    for row in rows:
        if row["typ"] == "plus":
            gruppen.setdefault(row["gruppe"], []).append(_wort_formatieren(row["wort"]))
        else:
            minus.append("-" + _wort_formatieren(row["wort"]))

    if not gruppen:
        raise ValueError(
            f"Keine aktiven plus-Woerter fuer '{richtung}' - die Suche waere viel zu weit"
        )

    # jede Gruppe wird zu (a OR b OR c), zwischen den Gruppen gilt UND
    teile = [f"({' OR '.join(woerter)})" for _, woerter in sorted(gruppen.items())]
    teile.extend(minus)
    return " ".join(teile)

