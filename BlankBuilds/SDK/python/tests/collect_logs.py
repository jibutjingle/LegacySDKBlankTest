import argparse
from enum import IntEnum
import os, shutil, sys, zipfile
import time
from datetime import datetime
import xml.etree.ElementTree as etree
from multiprocessing import Process, Queue

from logparser import LogParser, Level
from utils.fsutils import find_files_recursively
from objects.machine_factory import YamlMachineFactory


def run_collect(machine, outputdir):
    machine.logger_setup()
    machine.check_connection()
    if machine.hostname is None:
        raise Exception(f"Connection to {machine.hostnames} fails")

    machine.connect()

    timestamp = (
        str(datetime.now())
        .split(".")[0]
        .replace("-", "")
        .replace(":", "")
        .replace(" ", "-")
    )
    zipfilename = os.path.join(
        machine.environ["TMP"], f"{machine.hostname}-{timestamp}.zip"
    )

    stop_status = machine.run(
        f"python.exe {os.path.join(os.path.dirname(__file__),'stop.py')}",
        raise_exc=False,
        stdout_print=True,
    )
    if not (stop_status in [0, 3]):
        raise Exception(
            f"stop.py finishes with exit code {stop_status} on {machine.hostname}"
        )

    machine.run(
        f"python.exe {os.path.join(machine.environ['LOCALAPPDATA'], 'artanim', 'utils','collect.py')} --zipfile {zipfilename}"
    )
    machine.recv_file(
        zipfilename, os.path.join(outputdir, os.path.basename(zipfilename))
    )
    machine.run(f"del {zipfilename}")

    if stop_status == 3:
        raise Exception(
            f"Some processes did not stop and were killed on {machine.hostname} : stop.py exited with code {stop_status}."
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect logs and parse.")
    parser.add_argument(
        "--config", "-c", required=True, help="pod configuration filename"
    )
    parser.add_argument(
        "--dir", "-d", required=True, help="directory where files are collected"
    )

    args = parser.parse_args()

    proc_list = []
    os.mkdir(args.dir)

    for machine in YamlMachineFactory(args.config).createMachines():
        p = Process(target=run_collect, args=(machine, args.dir))
        proc_list.append(p)
        p.start()

    for proc in proc_list:
        proc.join()

    zipfilenames = find_files_recursively(args.dir, ".zip")
    for filename in zipfilenames:
        os.mkdir(filename.replace(".zip", ""))
        with zipfile.ZipFile(filename) as zipf:
            zipf.extractall(filename.replace(".zip", ""))
        os.remove(filename)

    for proc in proc_list:
        if proc.exitcode != 0:
            sys.exit(2)
