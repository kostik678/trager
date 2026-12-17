@echo off
rem %~dp0 ist der Ordner dieser Datei - damit laeuft alles unabhaengig davon,
rem von wo aus die Verknuepfung angeklickt wird
cd /d "%~dp0"

".venv\Scripts\python.exe" start.py

rem haelt das Fenster offen, falls beim Start ein Fehler kommt
echo.
echo Server beendet.
pause
