@echo off
rem Doble clic: prepara QAuto la primera vez y abre el panel.
chcp 65001 >nul
title QAuto
set "PYTHONUTF8=1"
set "QPY="
py -3 -c "import sys" >nul 2>nul && set "QPY=py -3"
if not defined QPY python -c "import sys" >nul 2>nul && set "QPY=python"
if not defined QPY (
  echo QAuto necesita Python 3.10 o superior: https://www.python.org/downloads/
  echo Al instalarlo, marca "Add python.exe to PATH".
  pause
  exit /b 1
)
%QPY% "%~dp0runtime\iniciar.py" %*
if errorlevel 1 pause
