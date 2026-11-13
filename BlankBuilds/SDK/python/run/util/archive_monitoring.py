from datetime import datetime
import glob
import os
import shutil
import sys
import xml.etree.ElementTree as etree
from zipfile import ZipFile, ZIP_DEFLATED

from util.config import monitoring_path, config_path, livevar_path
import util.eventlog
from util.logsystem import logger



def zipdir(path, zipfile_handle):
    for root, _, files in os.walk(path):
        for f in files:
            if f.endswith(".zip"):
                continue
            filename = os.path.join(root, f)
            zipfile_handle.write(
                filename, arcname=filename.split(path)[1], compress_type=ZIP_DEFLATED
            )


def delfile(path):
    for root, _, files in os.walk(path):
        for f in files:
            if f.endswith(".zip"):
                continue
            filename = os.path.join(root, f)
            try:
                os.remove(filename)
            except:
                logger.warning(f"Cannot remove {filename} : {sys.exc_info()[0]}")


def copy_config():
    shutil.rmtree(os.path.join(monitoring_path, "config"), ignore_errors=True)
    shutil.copytree(config_path, os.path.join(monitoring_path, "config"))
    deploypath = os.environ.get("ARTANIM_DEPLOYMENT")
    if deploypath:
        for f in os.listdir(deploypath):
            if f.endswith(".xml"):
                shutil.copy(
                    os.path.join(deploypath, f), os.path.join(monitoring_path, f)
                )


def get_now_string():
    now_string = str(datetime.now().astimezone())
    return (
        f"{now_string[0:19]}+{now_string[27:32]}".replace(":", "")
        .replace("-", "")
        .replace(" ", "-")
    )


def clean_unreal_logs():
    for d in ["Logs", "Crashes"]:
        for f in glob.iglob(
            os.path.join(
                os.environ.get("ARTANIM_DEPLOYMENT", "D:\\Deployment"),
                "Runtime",
                "Experience",
                "*",
                "*",
                "Saved",
                d,
            )
        ):
            with ZipFile(
                os.path.join(monitoring_path, f"{get_now_string()}-unreal-{d}.zip"),
                "w",
                compression=ZIP_DEFLATED,
            ) as zfile:
                logger.info(f"zipping {f} in {zfile.filename}")
                zipdir(f, zfile)
            try:
                shutil.rmtree(f)
            except:
                logger.warning(f"Cannot remove {f} : {sys.exc_info()[0]}")


def main():
    clean_unreal_logs()
    copy_config()
    util.eventlog.getAllEvents(livevar_path, 48)
    zipfilename = os.path.join(livevar_path, f"{get_now_string()}-livevar.zip")
    with ZipFile(zipfilename, "w", compression=ZIP_DEFLATED) as zfile:
        zipdir(livevar_path, zfile)
    delfile(livevar_path)
    os.rmdir(os.path.join(livevar_path, "config"))


if __name__ == "__main__":
    main()
