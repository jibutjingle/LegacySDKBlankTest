@echo off
:: We do a setlocal the current directory is restored on exit
setlocal

cd /d "%~dp0start\run_profile"
start "" run_profile.exe --start --no-firewall %*
