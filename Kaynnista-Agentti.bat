@echo off
cd /d "%~dp0"
echo Kaynnistetaan Mika-Agenttia...
python Oma-Agentti-v2.py
echo.
echo Agentti sulkeutui. Paina mita tahansa nappainta sulkeaksesi.
pause >nul
