@echo off
rem Abre o Fundo Vivo sem janela de terminal (precisa do Python instalado).
cd /d "%~dp0"
start "" pythonw fundo_vivo.py
