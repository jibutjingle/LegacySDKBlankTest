import argparse
from enum import IntEnum
import json
import os
import time

def find_files_recursively(dirname, basename, file_filters=[]):
    """
    find all files with basename contained in dirname and return them in a list
    """
    filenames = []
    for root, dirs, files in os.walk(dirname):
        for f in files:
            if f.endswith(basename):
                if any(map(lambda x : x in f, file_filters)):
                    continue
                filenames.append(os.path.join(root, f))
    return filenames

class Level(IntEnum):
    WARN=1
    ERR=2
    EXC=3

class LogParser():
    def __init__(self, directory, level=Level.ERR, infile=None):
        self.dir = directory
        self.dmpfilenames = []
        self.dmpcnt = 0
        self.exceptions=[]
        self.errors=[]
        self.warnings=[]
        self.has_run = False
        self.level=level
        self.filters=[]
        self.line_count = 0
        self.checkEndOfLog = True
        self.checkDmpFiles = True

        if infile:
            with open(infile) as f:
                data = json.loads(f.read())
                self.filters = data.get('filters', [])
                self.file_filters = data.get('file_filters', [])
                self.checkEndOfLog = data.get('options', {"checkEndOfLog": True}).get("checkEndOfLog", True)
                self.checkDmpFiles = data.get('options', {"checkDmpFiles": True}).get("checkDmpFiles", True)
            for l in self.filters:
                print(f"Skipping log lines with: {l}")
        self.filenames = find_files_recursively(self.dir, '.jsonlog', self.file_filters)
        if not self.filenames:
            raise Exception('no log files in {}'.format(self.dir))

        if self.checkDmpFiles:
            self.dmpfilenames = find_files_recursively(self.dir, '.dmp')
            self.dmpcnt = len(self.dmpfilenames)


    @staticmethod
    def get_msg_from_data(data):
        msg = f"timestamp:{data.get('@timestamp', '')}"
        msg += f" - pod_id:{data.get('pod_id', '')}"
        msg += f" - session_guid:{data.get('session_guid', '')}"
        msg += f"\n{data['log_entry'].get('text', '')}"
        return msg

    def __str__(self):
        strout = "Parser on : {}\n".format(self.dir)
        if not(self.has_run):
            strout+="No run. parse() method should be called.\n"
        else:
            print("Found {} exceptions, {} errors and {} warnings.\n".format(self.exc_cnt, self.err_cnt, self.warn_cnt))
            if self.exc_cnt:
                strout+= f"EXCEPTIONS ({self.exc_cnt}):\n"
                for exc in self.exceptions:
                    strout+= "in {} line {} :\n    {}\n".format(exc[0], exc[1], exc[2])
            if self.err_cnt and (self.level<=Level.ERR):
                strout+= f"ERRORS ({self.err_cnt}):\n"
                for err in self.errors:
                    strout+= "in {} line {} :\n    {}\n".format(err[0], err[1], err[2])
            if self.warn_cnt and (self.level<=Level.WARN):
                strout+= f"WARNINGS ({self.warn_cnt}):\n"
                for warn in self.warnings:
                    strout+= "in {} line {} :\n    {}\n".format(warn[0], warn[1], warn[2])
            if self.dmpcnt>0:
                strout+= f"DMP FILES (found {self.dmpcnt} dump files)\n"
                for d in self.dmpfilenames:
                    strout+= f"{d}\n"
        return strout

    @property
    def err_cnt(self):
        return len(self.errors)
    
    @property
    def exc_cnt(self):
        return len(self.exceptions)

    @property
    def warn_cnt(self):
        return len(self.exceptions)

    def parse(self):
        self.has_run=True
        for filename in self.filenames:
            with open(filename) as f:
                for line_number, line in enumerate(f):
                    if self.filters:
                        if True in [(elt in line) for elt in self.filters]:
                            continue
                    try:
                        data = json.loads(line)
                    except json.decoder.JSONDecodeError:
                        self.errors.append((filename, line_number, f"jsonlog file bad format : {line}"))
                        continue
                        
                    if data.get('log_entry', None) is not None:
                        loglevel = data['log_entry'].get('level', '')
                        if loglevel == "EXCEPTION":
                            self.exceptions.append((filename, line_number, self.get_msg_from_data(data)))
                        elif loglevel == "ERROR":
                            self.errors.append((filename, line_number, self.get_msg_from_data(data)))
                        elif loglevel == "WARNING":
                            self.warnings.append((filename, line_number, self.get_msg_from_data(data)))
                if self.checkEndOfLog:
                    if data.get('log_entry', None):
                        text = data['log_entry'].get('text', '')
                        if text != 'End of log':
                            self.errors.append((filename, line_number, f"Last line is not 'End of log' line, found '{line}' "))
                    else:
                        self.errors.append((filename, line_number, f"Last line is not 'End of log' line, found '{line}' "))
                    
            self.line_count += line_number+1
def empty_cmd(args):
    parser.print_help()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.set_defaults(func=empty_cmd)
    parser.add_argument('--dir','-d', required=True)
    args=parser.parse_args()

    lp = LogParser(args.dir)
    lp.parse()
    print(lp)
