import ctypes
import io
import os
from pathlib import Path
from util.config import sdkbin_path

from datetime import datetime
import logging
import getpass
import json
import os
from pathlib import Path
import platform
import psutil
import time
import uuid
import xml.etree.ElementTree as etree

from win32api import GetFileVersionInfo, LOWORD, HIWORD
from util.config import sdkbin_path

LOGGER_NAME = b"RunProfile"

class Logger:
    def __init__(
        self, artanim_native_dllpath=os.path.join(sdkbin_path, "artanim-native.dll")
    ):
        """
        Load artanim-native.dll and wrap helpers_GetNetworkDomainId
        """
        if Path(artanim_native_dllpath).exists():
            ctypes.windll.kernel32.SetDllDirectoryW(None)
            os.chdir(os.path.dirname(artanim_native_dllpath))
            artanim_native_dll = ctypes.WinDLL(artanim_native_dllpath)

            _configProvider_pythonBootstrap_proto = ctypes.WINFUNCTYPE(ctypes.c_int)
            _logsystem_init_proto = ctypes.WINFUNCTYPE(ctypes.c_bool)
            _logsystem_logdebug_proto = ctypes.WINFUNCTYPE(
                None, ctypes.c_char_p, ctypes.c_char_p
            )
            _logsystem_loginfo_proto = ctypes.WINFUNCTYPE(
                None, ctypes.c_char_p, ctypes.c_char_p
            )
            _logsystem_logwarning_proto = ctypes.WINFUNCTYPE(
                None, ctypes.c_char_p, ctypes.c_char_p
            )
            _logsystem_logerror_proto = ctypes.WINFUNCTYPE(
                None, ctypes.c_char_p, ctypes.c_char_p
            )
            _logsystem_logexception_proto = ctypes.WINFUNCTYPE(
                None, ctypes.c_char_p, ctypes.c_char_p
            )
            _logsystem_shutdown_proto = ctypes.WINFUNCTYPE(None)

            self._configProvider_pythonBootstrap = _configProvider_pythonBootstrap_proto(
                ("configProvider_pythonBootstrap", artanim_native_dll)
            )
            self._logsystem_init = _logsystem_init_proto(
                ("LogSystem_Init", artanim_native_dll)
            )
            self._logsystem_logdebug = _logsystem_logdebug_proto(
                ("LogSystem_LogDebug", artanim_native_dll)
            )
            self._logsystem_loginfo = _logsystem_loginfo_proto(
                ("LogSystem_LogInfo", artanim_native_dll)
            )
            self._logsystem_logwarning = _logsystem_logwarning_proto(
                ("LogSystem_LogWarning", artanim_native_dll)
            )
            self._logsystem_logerror = _logsystem_logerror_proto(
                ("LogSystem_LogError", artanim_native_dll)
            )
            self._logsystem_logexception = _logsystem_logexception_proto(
                ("LogSystem_LogException", artanim_native_dll)
            )
            self._logsystem_shutdown = _logsystem_shutdown_proto(
                ("LogSystem_Shutdown", artanim_native_dll)
            )

            # import contextlib
            # err_stream = io.StringIO()
            # with contextlib.redirect_stderr(err_stream):
            #     if self._configProvider_pythonBootstrap() != 0:
            #         stderr_output = err_stream.getvalue()
            #         raise Exception(f"Error captured: {stderr_output.strip()}")
            self._configProvider_pythonBootstrap()
            self._logsystem_init()
            # if not(self._logsystem_init()):
            #     raise Exception(f"{artanim_native_dllpath} LogSystem_Init returns False")
        else:
            raise Exception(f"{artanim_native_dllpath} does not exist")

    def __del__(self):
        self._logsystem_shutdown()

    def debug(self, msg):
        self._logsystem_logdebug(
            ctypes.c_char_p(LOGGER_NAME), ctypes.c_char_p(msg.encode())
        )

    def info(self, msg):
        self._logsystem_loginfo(ctypes.c_char_p(LOGGER_NAME), ctypes.c_char_p(msg.encode()))

    def warning(self, msg):
        self._logsystem_logwarning(ctypes.c_char_p(LOGGER_NAME), ctypes.c_char_p(msg.encode()))

    def error(self, msg):
        self._logsystem_logerror(ctypes.c_char_p(LOGGER_NAME), ctypes.c_char_p(msg.encode()))

    def exception(self, msg):
        self._logsystem_logexception(ctypes.c_char_p(LOGGER_NAME),ctypes.c_char_p(msg.encode()))



def get_sdk_version(filename):
    info = GetFileVersionInfo(filename, "\\")
    ms = info["FileVersionMS"]
    ls = info["FileVersionLS"]
    return f"{HIWORD(ms)}.{LOWORD(ms)}.{HIWORD(ls)}.{LOWORD(ls)}"


class PyLoggerBase:
    def __init__(self):
        self.process = psutil.Process(os.getpid())
        self.processname = self.process.name()
        self.uuid = uuid.uuid1()
        artanim_native_dllpath = Path(sdkbin_path).joinpath("artanim-native.dll")
        if artanim_native_dllpath.exists():
            self.sdk_version = get_sdk_version(
                os.path.join(sdkbin_path, "artanim-native.dll")
            )
        else:
            msg = f"{artanim_native_dllpath} does not exist"
            logging.error(msg)
            raise Exception(msg)

        self.timezone = time.strftime("%z")
        self.computer_id = "N/A"
        self.location_id = "N/A"
        self.pod_id = "N/A"

        artanim_deployment = os.environ.get("ARTANIM_DEPLOYMENT", "D:\\Deployment")
        system_path = os.path.join(artanim_deployment, "system.xml")
        if os.path.isfile(system_path):
            system_root = etree.parse(system_path).getroot()

            computer_elt = system_root.find("Computer")
            if computer_elt != None:
                self.computer_id = computer_elt.get("Id")

            location_elt = system_root.find("Location")
            if location_elt != None:
                self.location_id = location_elt.get("Id")

            pod_elt = system_root.find("Pod")
            if pod_elt != None:
                self.pod_id = pod_elt.get("Id")
        

class AfLogger(PyLoggerBase):
    def __init__(self):
        super().__init__()
        now_string = str(datetime.now().astimezone())
        self.creation_time = (
            f"{now_string[0:19]}+{now_string[27:32]}".replace(":", "")
            .replace("-", "")
            .replace(" ", "-")
        )

        aflogdir = os.path.join(os.environ["ARTANIM_DEPLOYMENT"], "live-var", f"{self.creation_time}-{self.processname}-{os.getpid()}", "monitoring", "aflog")
        os.makedirs(aflogdir, exist_ok=True)
        
        logfilename = (
            f"{self.creation_time}-{self.processname}-{os.getpid()}-run_profile.aflog"
        )
        self.filename = os.path.join(aflogdir, logfilename)

        logging.basicConfig(
            filename=self.filename,
            format="%(asctime)-15s.%(msecs)03d"
            + self.timezone
            + "\t%(thread)d\t%(name)s\t%(levelname)s\t%(message)s",
            level=logging.INFO,
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        logging.addLevelName(logging.CRITICAL, "EXCEPTION")
        self.write_header()
        

    def write_header(self):
        with open(self.filename, "w") as logfile:
            logfile.write(f"uuid:{self.uuid}\n")
            logfile.write("\n")
            logfile.write(f"OsVersion:{platform.platform()}\n")
            logfile.write(f"ProcessUuid:{self.uuid}\n")
            logfile.write(f"ComputerName:{platform.node()}\n")
            logfile.write(f"ComputerUuid:{self.computer_id}\n")
            logfile.write(f"UserName:{getpass.getuser()}\n")
            logfile.write(f"ProcessName:{self.processname}\n")
            logfile.write(f"ProcessId:{os.getpid()}\n")
            logfile.write(f"ProcessDir:{os.getcwd()}\n")
            logfile.write(f"ProcessVersion:{platform.python_version()}\n")
            process_time = datetime.fromtimestamp(self.process.create_time()).strftime(
                "%Y-%m-%dT%H:%M:%S"
            )
            logfile.write(f"ProcessTime:{process_time}\n")
            logfile.write(f"ProcessCommandLine:{' '.join(self.process.cmdline())}\n")
            logfile.write(f"SdkVersion:{self.sdk_version}\n")
            logfile.write(f"LocationId:{self.location_id}\n")
            logfile.write(f"PodId:{self.pod_id}\n")
            logfile.write("\n")
            logfile.write(65 * "*" + "\n")
            logfile.write(f"*** Artanim Foundation\n")
            logfile.write(f"*** Log File Name: {os.path.basename(self.filename)}\n")
            logfile.write(f"*** Created at: {self.creation_time}\n")
            logfile.write(
                f"*** LOG format: YYYY/MM/DD hh:mm:ss.uuuuuu threadid LOGGER LEVEL message\n"
            )
            logfile.write(65 * "*" + "\n")
            logfile.write("\n")

class JsonLogger(PyLoggerBase):
    def __init__(self):
        super().__init__()

        now_string = str(datetime.now().astimezone())
        self.creation_time = (
            f"{now_string[0:19]}+{now_string[27:32]}".replace(":", "")
            .replace("-", "")
            .replace(" ", "-")
        )

        jsonlogdir = os.path.join(os.environ["ARTANIM_DEPLOYMENT"], "live-var", f"{self.creation_time}-{self.processname}-{os.getpid()}", "monitoring", "jsonlog")
        os.makedirs(jsonlogdir, exist_ok=True)

        logfilename = (
            f"{self.creation_time}-{self.processname}-{os.getpid()}-run_profile.jsonlog"
        )
        self.filename = os.path.join(jsonlogdir, logfilename)

        jsonlog_handler = logging.FileHandler(self.filename)
        jsonlog_handler.setLevel(logging.INFO)

        class JsonFormatter(logging.Formatter):
            def format(self, record):
                record.msg = json.dumps(record.msg)[1:-1]
                return super().format(record)

        formatter = JsonFormatter(
            '{ "timestamp":"%(asctime)-15s.%(msecs)03d'
            + self.timezone
            + '",'
            + f'"pod_id":"{self.pod_id}", "computer_uuid":"{self.computer_id}", "process_uuid":"{os.getpid()}", "sdk_version":"{self.sdk_version}",'
            + '"log_entry":{ "thread_id":%(thread)d, "logger":"%(name)s", "level":"%(levelname)s'
            + '", "text":"'
            + "%(message)s"
            + '" } }'
        )
        jsonlog_handler.setFormatter(formatter)
        logging.getLogger().addHandler(jsonlog_handler)

class PyLogger:
    def __init__(self):
        AfLogger()
        JsonLogger()
        self.logger = logging.getLogger(__name__)

    def debug(self, msg):
        self.logger.debug(msg)

    def info(self, msg):
        self.logger.info(msg)

    def warning(self, msg):
        self.logger.warning(msg)

    def error(self, msg):
        self.logger.error(msg)

    def exception(self, msg):
        self.logger.error(f"EXCEPTION: {msg}")

    def __del__(self):
        pass

logger = PyLogger()