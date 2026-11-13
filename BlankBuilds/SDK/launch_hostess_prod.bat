@ECHO OFF
CD /d "%~dp0bin\NetCore"
SET "ARTANIM_HOME=%~dp0home"
START "" Launcher.exe -p "Hostess Production"
