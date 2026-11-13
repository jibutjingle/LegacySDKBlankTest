@ECHO OFF
CD /d %~dp0\bin
SET ARTANIM_HOME=%~dp0\home
START "" vrtex client --no-profile --run-process-label="Experience Client"
