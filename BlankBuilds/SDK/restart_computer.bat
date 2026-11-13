@ECHO OFF
CD /d %~dp0\python\run
START "" pyw.exe restart_computer.py %*
