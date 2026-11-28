@echo off
title Ma Bibliotheque
cd /d "%~dp0"
python -m streamlit run app.py
if errorlevel 1 (
    echo.
    echo Erreur : verifiez que les dependances sont installees
    echo (pip install -r requirements.txt^)
    pause
)
