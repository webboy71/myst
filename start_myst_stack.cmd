@echo off
rem Myst launcher - runs start_myst_stack.ps1 with ExecutionPolicy Bypass so it works
rem regardless of the machine's PowerShell execution policy (e.g. Restricted).
rem Double-click this, or run:  start_myst_stack.cmd
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_myst_stack.ps1"