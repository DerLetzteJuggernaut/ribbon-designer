@echo off
cd /d "%~dp0"
title Ribbon Designer
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (python -c "print()" >nul 2>nul && set "PY=python")
if not defined PY (
  echo Python wurde nicht gefunden.
  echo Bitte Python 3 von https://www.python.org/downloads/ installieren
  echo und dabei den Haken "Add python.exe to PATH" setzen.
  pause
  exit /b 1
)
echo Verwende: %PY%
%PY% --version
echo.
echo Installiere bzw. pruefe Pillow und sv-ttk ...
%PY% -m pip install --disable-pip-version-check --upgrade pillow sv-ttk
if errorlevel 1 (
  echo.
  echo Die Installation ist fehlgeschlagen. Bitte einen Screenshot dieses Fensters schicken.
  pause
  exit /b 1
)
echo.
echo Starte Ribbon Designer ...
%PY% ribbon_designer.py
if errorlevel 1 (
  echo.
  echo Das Programm wurde mit einem Fehler beendet. Bitte einen Screenshot dieses Fensters schicken.
  pause
)
