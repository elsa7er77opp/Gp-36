@echo off
rem valfix1 human review page (local only; images stay on this laptop). Close this window to stop the page server.
cd /d "%~dp0.."
start "" http://127.0.0.1:8766/review.html
venv\Scripts\python.exe -I -m http.server 8766 --bind 127.0.0.1 --directory review\stage65\valfix1\human_review
