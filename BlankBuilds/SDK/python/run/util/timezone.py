import subprocess
from util.logsystem import logger

def get():
    """
    Return the current sytem time zone ID.
    """
    status = subprocess.run(f"tzutil /g", shell=True, capture_output=True)
    if status.returncode == 0:
        logger.info(status.stdout.decode("utf-8"))
        return status.stdout.decode("utf-8")
    else:
        logger.error(status.stdout.decode("utf-8"))
        return None


def set(time_zone_id):
    """
    Sets the current system time zone using the specified time_zone_ID.
    """
    status = subprocess.run(
        f'tzutil /s "{time_zone_id}"', shell=True, capture_output=True
    )
    if status.returncode == 0:
        logger.info("time zone successfully set")
    else:
        logger.error(status.stdout.decode("utf-8"))

    return status
