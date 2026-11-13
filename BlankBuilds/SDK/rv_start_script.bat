@ECHO OFF
REM We do a setlocal the current directory is restored on exit
SETLOCAL

CD /d %~dp0\python\run
CALL install.bat
START "" pyw.exe run_profile.pyw --start --no-firewall %*
