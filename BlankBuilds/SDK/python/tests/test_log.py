import argparse
from enum import IntEnum
import os, shutil, sys, zipfile
import time
from datetime import datetime
import xml.etree.ElementTree as etree
from multiprocessing import Process, Queue

from logparser import LogParser, Level
from utils.fsutils import find_files_recursively

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect logs and parse.")
    parser.add_argument(
        "--dir", "-d", required=True, help="directory where files are collected"
    )
    parser.add_argument(
        "--filter", "-f", default=None, help="file to filter known errors"
    )
    parser.add_argument("--maxlines", "-m", default=None, type=int)
    args = parser.parse_args()

    logparser = LogParser(args.dir, level=Level.ERR, infile=args.filter)
    logparser.parse()
    print(f"Number of log lines : {logparser.line_count}")

    if logparser.err_cnt or logparser.exc_cnt or logparser.dmpcnt>0:
        print(logparser, flush=True)
        time.sleep(10)
        sys.exit(1)

    if args.maxlines != None:
        if logparser.line_count > args.maxlines:
            print(
                f"Number of log lines {logparser.line_count} greater than {args.maxlines}",
                flush=True,
            )
            sys.exit(3)
