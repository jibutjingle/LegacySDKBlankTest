# Run Profile

System tray application that configurse and run VR experiences build with RV SDK.

## Prerequisites

Install python 3.7+ 64 bits. TCL/TK optional feature needs to be enabled during python installation.  
Tk is used to display an infinite progress bar during End Of Day proccess. If it is not installed everythig will work fine dut no progress bar will be diplayed.

In *Advanced Options* enable *Add Python to environment variables* check box.

## Scheduled task

Create a scheduled task if you want to run the profile at startup. The task shall be created with the security option "Run with highest privileges"
- ```%ARTANIM_DEPLOYMENT%\Runtime\SDK\python\run\start.bat```

## Manual usage

Dependencies shall be installed, if not run install.bat.  
Start *run_profile.pyw*. A Dreamscape blue icon appears on the system tray. Right click on it to:
- start profile
- stop profile
- quit 
- restart the computer

## One time setup
At the first start:
- commands found in each line of *%ARTANIM_DEPLOYMENT%\OneTime\commands.txt* are executed with *OneTime* folder as working directory.
- the output of executed commands is written in *%ARTANIM_DEPLOYMENT%\OneTime\output.txt*

If the *output.txt* file is removed, the commands will be executed on the next *run_profile.pyw* start.

## End of day
When vrtex exit with UPLOADARCHIVE flag (i.e. when *End of Day Procedure* is triggered from the hostess),
- *%ARTANIM_DEPLOYMENT%\EOD\upload.txt* is created with the list of .zip to upload 
- commands found in each line of *%ARTANIM_DEPLOYMENT%\EOD\commands.txt* are executed with *EOD* folder as working directory.
- the output of executed commands is written in *%ARTANIM_DEPLOYMENT%\EOD\output.txt*
