import subprocess
import win32con

from util.logsystem import logger

def system_cmd(cmd, shell=True, log=True):
    if log:
        logger.info(cmd)
    return subprocess.call(cmd, shell=shell, creationflags=win32con.CREATE_NO_WINDOW)
