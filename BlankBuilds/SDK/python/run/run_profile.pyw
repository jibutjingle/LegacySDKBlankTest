"""
System tray application that configure and run VR experiences.
"""

import argparse
import asyncio
import ctypes
from enum import Enum
import os
from pathlib import Path
import psutil
import socket
import subprocess
import sys
import tempfile
import time
import threading
import traceback
import xml.etree.ElementTree as etree

import pystray
from PIL import Image

# the 2 next lines must run before any module using util.logsystem is imported
from util.config import projectdir, sdkroot, sdkbin_path, monitoring_path

os.environ["ARTANIM_HOME"] = os.path.join(sdkroot, "home")

import util.archive_monitoring as archive_monitoring
from util.artanim_native import ArtanimNative
from util.logsystem import logger
from util.common import system_cmd
from util.firewall import FirewallServices
import util.timezone as timezone
from util.wifi import WifiConfig
import win32con
import winreg

VRTEX_LAUNCH_MAX_RETRY=3

class VrtexCodes(Enum):
    OK = 0
    PROCESSKILLED = 1
    PROCESSCRASHED = 2
    ARTANIMHOMEVARUNDEFINED = 3
    SYSTEMXMLNOTFOUND = 4
    SYSTEMXMLINVALID = 5
    INVALIDPROCESSLABEL = 6
    SDKCOMMANDFLAG = 0xAF000000
    RESTARTCOMPUTER = (1 << 0) | SDKCOMMANDFLAG
    SHUTDOWNCOMPUTER = (1 << 1) | SDKCOMMANDFLAG
    ARCHIVEMONITORING = (1 << 2) | SDKCOMMANDFLAG
    UPLOADARCHIVES = (1 << 3) | SDKCOMMANDFLAG
    RETRYVRTEXLAUNCH = (1 << 4) | SDKCOMMANDFLAG


MessageBox = ctypes.windll.user32.MessageBoxW


def message_box(message):
    MessageBox(
        None,
        message,
        "run_profile.pyw critical error",
        win32con.MB_OK,
    )


# Handle uncaught exception
def exception_handler(exc_cls, exc, tb):
    formated_traceback = "".join(traceback.format_tb(tb))
    exception_message = "{0}: {1}".format(exc_cls, exc)
    logger.exception(formated_traceback)
    logger.exception(exception_message)
    message_box(f"{exception_message}\n\n{formated_traceback}")


sys.excepthook = exception_handler

# Set deployment path and checks if system.xml is missing or invalid
_deploypath = os.environ.get("ARTANIM_DEPLOYMENT")
if _deploypath:
    # If ARTANIM_DEPLOYMENT is defined, then system.xml should be present
    msg = f"ARTANIM_DEPLOYMENT environment variable: {_deploypath}"
    if not os.path.isfile(os.path.join(_deploypath, "system.xml")):
        MessageBox(
            None,
            f"no system.xml in ARTANIM_DEPLOYMENT={_deploypath}",
            "system.xml is missing",
            0,
        )
        raise Exception("ARTANIM_DEPLOYMENT is defined but system.xml is missing.")
else:
    # If ARTANIM_DEPLOYMENT is not defined, we check if there is
    # a system.xml in the default deployment path
    # If not, we let ARTANIM_DEPLOYMENT undefined so we can run on any random machine,
    # in this case the SDK will generate it's own system.xml with a random computer id
    msg = "ARTANIM_DEPLOYMENT environment variable does not exist"
    if os.path.isfile("D:\\Deployment\\system.xml"):
        _deploypath = "D:\\Deployment"
        msg = f"Set ARTANIM_DEPLOYMENT environment variable to {_deploypath}"
        os.environ["ARTANIM_DEPLOYMENT"] = _deploypath

if _deploypath:
    # Check that system.xml is valid
    root = etree.parse(os.path.join(_deploypath, "system.xml")).getroot()
    computer_elt = root.find("Computer")
    if computer_elt is None or root.find("Computer").get("Id") is None:
        MessageBox(
            None,
            f'{os.path.join(_deploypath, "system.xml")} is not valid.',
            "Computer ID is missing.",
            0,
        )
        raise Exception("Computer ID is missing.")

# Initialize logger
logger.info(msg)

progressbar_cmd = os.path.join(projectdir, "progressbar.exe")
if not os.path.exists(progressbar_cmd):
    progressbar_cmd = f"pythonw {os.path.join(projectdir, 'util', 'progressbar.pyw')}"
logger.info(f"progress bar using : {progressbar_cmd}")


class ProfileRunner(object):
    _icon_path = os.path.join(
        projectdir, "resources", "DS_Logo_Stacked_Standard_Gradient_White_RGB.png"
    )
    _stopped_icon_path = os.path.join(
        projectdir, "resources", "DS_Logo_Stacked_Standard_White.png"
    )
    _busy_icon_path = os.path.join(
        projectdir, "resources", "DS_Logo_Stacked_Standard_Red.png"
    )

    @staticmethod
    def clean_logs(path, days):
        logger.info(f"removing files older than {days} days in {path}")
        if days <= 0:
            return
        seconds = 86400 * days
        now = time.time()
        old = now - seconds

        if os.path.exists(path):
            for root, _, files in os.walk(path):
                for f in files:
                    filename = os.path.join(root, f)
                    try:
                        if os.path.getctime(filename) < old:
                            os.remove(filename)
                    except OSError:
                        logger.error(f"clean_logs: Cannot remove {filename}")
                        continue
        # Remove empty dirs
        for dirpath, dirnames, filenames in os.walk(path, topdown=False):
            if not dirnames and not filenames:
                try:
                    os.rmdir(dirpath)
                except OSError:
                    logger.error(f"clean_logs: Cannot remove {dirpath}")
                    continue

    @staticmethod
    def stop_proc():
        for proc in psutil.process_iter():
            try:
                _runtime_root = os.path.abspath(os.path.join(sdkroot, ".."))
                if (
                    len(proc.cmdline()) > 0
                    and _runtime_root in proc.cmdline()[0]
                    and "run_profile" not in proc.cmdline()[0]
                ):
                    logger.error(f"{proc.cmdline()[0]} was opened and has been killed.")
                    proc.kill()
            except (psutil.AccessDenied, psutil.NoSuchProcess, OSError):
                # OSError is filtered as a workaround to psutil issue #875:
                # [WinError 299] Only part of a ReadProcessMemory or WriteProcessMemory request was completed
                # A robust solution needs to be implemented
                pass

    @classmethod
    def external_setup(cls, foldername):
        setup_folder_path = foldername
        outpath = Path(f"{setup_folder_path}/output.txt")
        cmdpath = Path(f"{setup_folder_path}/commands.txt")
        if setup_folder_path.exists():
            if cmdpath.exists():
                logger.info(f"{cmdpath} exists.")
                with outpath.open("wb") as outfile:
                    print(outpath)
                    with cmdpath.open() as cmdfile:
                        for cmd in cmdfile:
                            cmd = cmd.rstrip()
                            logger.info(f"Running One Time Setup command: {cmd}")
                            outfile.write(f"{60*'#'}\nRunning: {cmd}\n".encode())
                            res = subprocess.run(
                                cmd,
                                capture_output=True,
                                shell=True,
                                cwd=setup_folder_path,
                            )
                            outfile.write(res.stdout)
                            outfile.write(res.stderr)
                            if res.returncode == 0:
                                msg = f"Command {cmd} has run sucessfully"
                                logger.info(msg)
                                outfile.write(f"{msg}\n".encode())
                            else:
                                msg = f"Command {cmd} fails with exit code {res.returncode}"
                                logger.warning(msg)
                                outfile.write(f"{msg}\n".encode())

    @classmethod
    def one_time_setup(cls):
        setup_folder_path = Path(f"{_deploypath}/OneTime/")
        outpath = Path(f"{setup_folder_path}/output.txt")
        if not outpath.exists():
            cls.external_setup(setup_folder_path)

    @classmethod
    def every_start_setup(cls):
        setup_folder_path = Path(f"{_deploypath}/Setup/")
        cls.external_setup(setup_folder_path)

    def __init__(self, start=False, dev=False, no_firewall=False):
        try:
            self.argstart = start
            self.dev = dev
            self.restart_computer = False
            self._server_host = "127.0.0.1"
            self._port = 8899
            self.isrunning = False
            self.isbusy = False
            self.lock = threading.Lock()
            self.no_firewall = no_firewall
            self.setup_done_event = threading.Event()
            self.quit_event = threading.Event()
            self.wificonfig = None

            self.audio_monitor_thread = threading.Thread(target=self.audio_monitor)
            self.setup_and_start_thread = threading.Thread(target=self.setup_and_start)
            self.setup_and_start_thread.start()

            self.vrtex_thread = None
            # start command server
            self.server_thread = threading.Thread(
                target=lambda: asyncio.run(self.start_cmd_server(self.quit_event))
            )
            self.server_thread.start()

            # run Systray
            self.image_running = Image.open(self._icon_path)
            self.image_stopped = Image.open(self._stopped_icon_path)
            self.image_busy = Image.open(self._busy_icon_path)

            self.menu = (
                pystray.MenuItem(
                    "Restart PC", lambda: self.quit(restart_computer=True)
                ),
                pystray.MenuItem("Quit", lambda: self.quit()),
                pystray.MenuItem(
                    "Open SDK folder", lambda: os.system(f"explorer {sdkroot}")
                ),
                pystray.MenuItem("Start Profile", lambda: self.start()),
                pystray.MenuItem("Stop Profile", lambda: self.stop()),
            )

            title = os.path.basename(
                os.path.abspath(os.path.join(os.path.realpath(sdkroot), ".."))
            )[:50]
            version_file = list(
                filter(lambda x: x.startswith("version-"), os.listdir(sdkroot))
            )
            if len(version_file):
                sdk_version = (
                    version_file[0].replace("version-", "").replace(".txt", "")
                )
                # systray title limit at 64 chars
                if len(sdk_version) + len(title) < 64:
                    title += f"|{sdk_version}"

            self.icon = pystray.Icon(
                "run-profile",
                self.image_stopped,
                # keep only 64 chars due to systray limit
                title[:64],
                self.menu,
            )
            self.icon.run(setup=self.icon_callback)
            logger.info("systray icon stopped")
            self.server_thread.join()
            if self.audio_monitor_thread.is_alive():
                self.audio_monitor_thread.join()
            self.setup_and_start_thread.join()

            if self.restart_computer:
                self.restart_pc()
            if self.vrtex_thread is not None:
                self.vrtex_thread.join()
        finally:
            logger.__del__()

    def setup_and_start(self):
        try:
            self.one_time_setup()
            self.every_start_setup()
            self.setup()
            if self.argstart:
                self.start()
            self.setup_done_event.set()
        except:
            message = traceback.format_exc()
            logger.exception(message)
            message_box(message)

    def icon_callback(self, icon):
        icon.visible = True
        previous_isrunning = self.isrunning
        previous_isbusy = self.isbusy
        while not self.quit_event.is_set():
            if self.isbusy:
                if not previous_isbusy:
                    previous_isbusy = self.isbusy
                    icon.icon = self.image_busy
                else:
                    time.sleep(1)
            else:
                if self.isrunning and not previous_isrunning:
                    previous_isrunning = self.isrunning
                    icon.icon = self.image_running
                elif not self.isrunning and previous_isrunning:
                    previous_isrunning = self.isrunning
                    icon.icon = self.image_stopped
                else:
                    time.sleep(1)

    def setup(self):
        if _deploypath:
            system_path = os.path.join(_deploypath, "system.xml")
            system_root = etree.parse(system_path).getroot()
            computer_elt = system_root.find("Computer")
            if computer_elt is not None:
                time_zone_id = computer_elt.get("TimeZoneID")
                if time_zone_id is not None:
                    timezone.set(time_zone_id)
                    logger.info(f"set time zone : {time_zone_id}")

            profile_path = os.path.abspath(os.path.join(_deploypath, "profile.xml"))
            root = etree.parse(profile_path).getroot()

            prelude_elt = root.find("Prelude")
            wifi_elt = root.find("Wifi")

            monitoring_files_maxdays = 10
            get_ip_timeout = 30  # default
            if prelude_elt is not None:
                get_ip_timeout_attr = prelude_elt.get("GetIpTimeout")
                if get_ip_timeout_attr is not None:
                    try:
                        get_ip_timeout = int(get_ip_timeout_attr)
                    except ValueError:
                        logger.warning(
                            f"Cannot convert profile.xml Prelude GetIpTimeout={get_ip_timeout_attr} in integer"
                        )

                if prelude_elt.get("SkipProcessCleanup") != "true":
                    self.stop_proc()
                monitoring_files_maxdays_elt = prelude_elt.get("MonitoringFilesMaxDays")
                if monitoring_files_maxdays_elt is not None:
                    try:
                        monitoring_files_maxdays = int(monitoring_files_maxdays_elt)
                    except ValueError:
                        logger.error(
                            f"In {profile_path}, MonitoringFilesMaxDays does not represent a int : {monitoring_files_maxdays}"
                        )
                disconnect = prelude_elt.get("ForceWifiDisconnect")
                if disconnect == "true":
                    if wifi_elt is not None:
                        connect_mode = wifi_elt.get("ConnectMode")
                        if connect_mode == "ssid" or connect_mode == "username":
                            logger.info(f"Disconnect from Wifi")
                            WifiConfig.disconnect()
            else:
                self.stop_proc()

            self.clean_logs(
                os.path.join(os.environ["ARTANIM_DEPLOYMENT"], "live-var"), monitoring_files_maxdays
            )

            # start standalone processes
            startproc_elt = root.find("StartProcesses")
            if startproc_elt is not None:
                delay = startproc_elt.get("PostDelay")
                for proc in startproc_elt.findall("Process"):
                    proc_filename = proc.get("Pathname")
                    logger.info(f"Starting {proc_filename}")
                    if not os.path.isfile(proc_filename):
                        raise Exception(
                            f"\nFile not found: {proc_filename}.\nInstall it if needed or remove it from  StartProcesses in {profile_path}"
                        )
                    subprocess.Popen(proc_filename, cwd=os.path.dirname(proc_filename))
                if delay:
                    logger.info(f"Post delay : {delay}")
                    time.sleep(int(delay))

            # connect to wifi
            if wifi_elt is not None:
                connect_mode = wifi_elt.get("ConnectMode")
                logger.info(f"Wifi connection mode: {connect_mode}")
                if connect_mode == "ssid":
                    for profile in wifi_elt.findall("Profile"):
                        if profile.get("Default") == "true":
                            self.wificonfig = WifiConfig(
                                profile.get("SSID"), profile.get("password")
                            )
                            break
                elif connect_mode == "username":
                    for profile in wifi_elt.findall("Profile"):
                        if profile.get("Username") == os.getlogin():
                            self.wificonfig = WifiConfig(
                                profile.get("SSID"), profile.get("password")
                            )
                            break
            if self.wificonfig:
                logger.info(f"Connecting to Wifi. {self.wificonfig.ssid}")
                self.wificonfig.connect()
            
            def get_ipv4_addresses():
                ipv4_addresses = []
                for _, addresses in psutil.net_if_addrs().items():
                    for addr in addresses:
                        if addr.family == socket.AF_INET and not addr.address.startswith("127."):
                            ipv4_addresses.append(addr.address)
                return ipv4_addresses
            
            how_many_ip = 0
            for _ in range(get_ip_timeout):
                ipv4_addrs = get_ipv4_addresses()
                logger.info(f"ipv4 addresses: {ipv4_addrs}")
                how_many_ip = len(ipv4_addrs)
                if how_many_ip >= 1:
                    break
                time.sleep(1)

            if how_many_ip < 1:
                self.quit()
                raise Exception("Couldn't get an IPv4 address")
            
            # firewall settings
            eth_up_timeout = 10
            firewall_elt = root.find("FirewallSettings")
            if firewall_elt is not None:
                firewall_en = firewall_elt.get("Enabled")
                if firewall_en is not None:
                    logger.info(f"--no--firewall argument is {self.no_firewall}")
                    logger.info(f"profile.xml Firewall Enabled is {firewall_en}")
                    self.no_firewall = self.no_firewall or (firewall_en == "false")

                eth_up_timeout_attr = firewall_elt.get("EthUpTimeout")
                if eth_up_timeout_attr is not None:
                    try:
                        eth_up_timeout = int(eth_up_timeout_attr)
                    except ValueError:
                        logger.warning(
                            f"Cannot convert profile.xml FirewallSettings EthUpTimeout={eth_up_timeout_attr} in integer"
                        )

            if ctypes.windll.shell32.IsUserAnAdmin() and not self.no_firewall:
                logger.info(f"Setting firewall enable")

                domain_id = self.get_domain_id(eth_up_timeout)
                FirewallServices().setup_firewall(domain_id)

            self.audio_elt = root.find("Audio")
            if self.audio_elt is not None:
                self.audio_in_elt = root.find("Audio").find("In")
                self.audio_out_elt = root.find("Audio").find("Out")
                self.audio_monitor_thread.start()

            else:
                logger.info("Profile.xml does not contain audio settings.")

            self.vrtex_args = None
            vrtex_elt = root.find("VRTex")
            if vrtex_elt is not None:
                self.vrtex_args = vrtex_elt.get("Arguments")


    def get_domain_id(self, timeout=10):
        logger.info(f"Get domain ID with timeout={timeout}")
        artanim_native = ArtanimNative()
        for _ in range(timeout):
            domain_id = artanim_native.get_domain_id()
            if domain_id != -1:
                break
            time.sleep(1)
        if domain_id == -1:
            logger.error(f"domain ID: {domain_id}")
            raise Exception("Machine doesn't seem connected to any network")
        else:
            logger.info(f"domain ID: {domain_id}")
            return domain_id

    def audio_monitor(self):
        try:
            from util.audio import AudioConfig, Direction

            if self.audio_in_elt is not None:
                self.audioin = AudioConfig(
                    self.audio_in_elt.get("Device"),
                    self.audio_in_elt.get("Level"),
                    Direction.IN,
                )

            if self.audio_out_elt is not None:
                self.audioout = AudioConfig(
                    self.audio_out_elt.get("Device"),
                    self.audio_out_elt.get("Level"),
                    Direction.OUT,
                )

            while not self.quit_event.is_set():
                if self.audio_in_elt is not None:
                    self.audioin.set_default()
                if self.audio_out_elt is not None:
                    self.audioout.set_default()
                time.sleep(5)
        except:
            message = traceback.format_exc()
            logger.exception(message)
            message_box(message)

    def start(self):
        with self.lock:
            if not self.isrunning:
                self.vrtex_thread = threading.Thread(target=self.vrtex_run)
                self.vrtex_thread.start()
                self.isrunning = True

    def open_log(self):
        subprocess.run(
            ["python", os.path.join(projectdir, "util", "liveprocwindow.py")]
        )

    def vrtex_run(self):
        try:
            popen_creationflags = win32con.CREATE_NO_WINDOW
            if self.dev:
                popen_creationflags = 0

            vrtex_cmd = os.path.join(sdkbin_path, "vrtex.exe")
            if self.vrtex_args is not None:
                popen_args = f"{vrtex_cmd} client {self.vrtex_args}"
            else:
                popen_args = [vrtex_cmd, "client"]
                if ctypes.windll.shell32.IsUserAnAdmin():
                    popen_args.append("--run-process-label=Elevated Monitor")

            logger.info(f"Start vrtex with args: {popen_args}")

            # Create a temporary file for stderr
            with tempfile.NamedTemporaryFile(delete=False) as tmp_stderr_file:
                tmp_stderr_path = tmp_stderr_file.name  # Keep track of the temporary file path

            for _ in range(VRTEX_LAUNCH_MAX_RETRY):
                # Open the process and redirect stderr to the temporary file
                self.vrtex = subprocess.Popen(
                    popen_args,
                    creationflags=popen_creationflags,
                    stderr=open(tmp_stderr_path, 'w')  # Redirect stderr to the temp file
                )
                exit_code = self.vrtex.wait()
                if not self.vrtex_terminated(exit_code, tmp_stderr_path):
                    break

            with self.lock:
                self.isrunning = False
                self.isbusy = False

        except:
            message = traceback.format_exc()
            logger.exception(message)
            message_box(message)

    @staticmethod
    def on_vrtex_stop():
        on_stop_path = Path(f"{_deploypath}/OnStop")
        if on_stop_path.exists():
            logger.info(f"{on_stop_path} exists")
            outpath = Path(f"{on_stop_path}/output.txt")
            cmdpath = Path(f"{on_stop_path}/commands.txt")
            if cmdpath.exists():
                with outpath.open("w") as outfile, cmdpath.open() as cmdfile:
                    try:
                        p = subprocess.Popen(
                            f'{progressbar_cmd} --text "Running OnStop commands...'
                        )
                        try:
                            for cmd in cmdfile:
                                cmd = cmd.rstrip()
                                logger.info(f"Running OnStop command: {cmd}")
                                outfile.write(f"{60*'#'}\nRunning : {cmd}\n{60*'#'}\n")
                                res = subprocess.run(
                                    cmd,
                                    capture_output=True,
                                    shell=True,
                                    cwd=on_stop_path,
                                )
                                outfile.write(res.stdout.decode("utf-8"))
                                outfile.write(res.stderr.decode("utf-8"))
                                if res.returncode == 0:
                                    msg = f"Command {cmd} has run sucessfully"
                                    logger.info(msg)
                                    outfile.write(f"{msg}\n")
                                else:
                                    msg = f"Command {cmd} fails with exit code {res.returncode}"
                                    logger.info(msg)
                                    outfile.write(f"{msg}\n")
                        finally:
                            p.terminate()
                    except FileNotFoundError:
                        logger.info(
                            f"Cannot find {progressbar_cmd}. The Onstop progress bar is not displayed."
                        )
        else:
            logger.info(f"{on_stop_path} does not exists")

    @staticmethod
    def vrtex_terminated(exit_code, tmp_stderr_path):
        """return True if vrtex needs to be relaunched, False otherwise."""
        msg = f"vrtex has exited with code {exit_code}"
        logger.info(msg)
        if exit_code == VrtexCodes.OK.value:
            ProfileRunner.on_vrtex_stop()
        else:
            messages = {
                VrtexCodes.PROCESSKILLED.value: "vrtex has been killed",
                VrtexCodes.PROCESSCRASHED.value: "vrtex has encountered a fatal error",
                VrtexCodes.ARTANIMHOMEVARUNDEFINED.value: "vrtex needs ARTANIM_HOME to be defined",
                VrtexCodes.SYSTEMXMLNOTFOUND.value: "vrtex needs system.xml file",
                VrtexCodes.SYSTEMXMLINVALID.value: "vrtex needs a valid system.xml file",
                VrtexCodes.INVALIDPROCESSLABEL.value: "vrtex got an invalid process label",
            }

            if messages.get(exit_code, None) is not None:
                msg = messages[exit_code]
                logger.warning(msg)
                message_box(msg)
                ProfileRunner.on_vrtex_stop()
            elif (exit_code & 0xFF000000) != VrtexCodes.SDKCOMMANDFLAG.value:
                msg = f"vrtex has exited with code {hex(exit_code)} ({exit_code})"
                logger.warning(msg)
                if os.path.exists(tmp_stderr_path):
                    with open(tmp_stderr_path, 'r') as stderr_file:
                        stderr_content = stderr_file.read()
                        if stderr_content:
                            msg = f"{msg}\nstderr:\n{stderr_content}"
                message_box(msg)
                ProfileRunner.on_vrtex_stop()
            else:
                if (
                    exit_code & VrtexCodes.ARCHIVEMONITORING.value
                ) == VrtexCodes.ARCHIVEMONITORING.value:
                    try:
                        p = subprocess.Popen(
                            f'{progressbar_cmd} --text "Archiving monitoring folder...'
                        )
                        try:
                            _ = archive_monitoring.main()
                        finally:
                            p.terminate()
                    except FileNotFoundError:
                        logger.info(
                            f"Cannot find {progressbar_cmd}. The 'Archiving monitoring' progress bar is not displayed."
                        )

                if (
                    exit_code & VrtexCodes.UPLOADARCHIVES.value
                ) == VrtexCodes.UPLOADARCHIVES.value:
                    eodpath = Path(f"{_deploypath}/EOD")
                    outpath = Path(f"{eodpath}/output.txt")
                    cmdpath = Path(f"{eodpath}/commands.txt")
                    uploadpath = Path(f"{eodpath}/upload.txt")
                    if eodpath.exists():
                        with uploadpath.open("w") as uploadfile:
                            for zf in [
                                os.path.join(monitoring_path, f)
                                for f in os.listdir(monitoring_path)
                                if f.endswith(".zip")
                            ]:
                                uploadfile.write(f"{zf}\n")

                    if cmdpath.exists():

                        with outpath.open("w") as outfile, cmdpath.open() as cmdfile:
                            try:
                                p = subprocess.Popen(
                                    f'{progressbar_cmd} --text "Running End Of Day commands...'
                                )
                                try:
                                    for cmd in cmdfile:
                                        cmd = cmd.rstrip()
                                        logger.info(
                                            f"Running End Of Day command: {cmd}"
                                        )
                                        outfile.write(
                                            f"{60*'#'}\nRunning : {cmd}\n{60*'#'}\n"
                                        )
                                        res = subprocess.run(
                                            cmd,
                                            capture_output=True,
                                            shell=True,
                                            cwd=eodpath,
                                        )
                                        outfile.write(res.stdout.decode("utf-8"))
                                        outfile.write(res.stderr.decode("utf-8"))
                                        if res.returncode == 0:
                                            msg = f"Command {cmd} has run sucessfully"
                                            logger.info(msg)
                                            outfile.write(f"{msg}\n")
                                        else:
                                            msg = f"Command {cmd} fails with exit code {res.returncode}"
                                            logger.info(msg)
                                            outfile.write(f"{msg}\n")
                                finally:
                                    p.terminate()
                            except FileNotFoundError:
                                logger.info(
                                    f"Cannot find {progressbar_cmd}. The EOD progress bar is not displayed."
                                )
                ProfileRunner.on_vrtex_stop()
                if (
                    exit_code & VrtexCodes.RETRYVRTEXLAUNCH.value
                ) == VrtexCodes.RETRYVRTEXLAUNCH.value:
                    logger.info("Retry vrtex launch")
                    return True
                elif (
                    exit_code & VrtexCodes.RESTARTCOMPUTER.value
                ) == VrtexCodes.RESTARTCOMPUTER.value:
                    logger.info("Rebooting computer")
                    assert os.system("shutdown /r /t 10") == 0
                elif (
                    exit_code & VrtexCodes.SHUTDOWNCOMPUTER.value
                ) == VrtexCodes.SHUTDOWNCOMPUTER.value:
                    logger.info("Shutting down computer")
                    assert os.system("shutdown /s /t 10") == 0
        return False

    def stop(self):
        with self.lock:
            if self.isrunning:
                self.isbusy = True
                logger.info(
                    f'{os.path.join(sdkbin_path, "Terminator.exe")} --procname=vrtex-client'
                )
                subprocess.Popen(
                    [
                        os.path.join(sdkbin_path, "Terminator.exe"),
                        "--procname=vrtex-client",
                    ],
                    creationflags=0x08000000,
                )

    def quit(self, restart_computer=False):
        logger.info("RunProfile starts to quit")
        # stop the experience
        self.stop()

        self.restart_computer = restart_computer
        # stop the server
        logger.info("Set stop event")
        self.quit_event.set()
        if self.vrtex_thread is not None:
            self.vrtex_thread.join()
        # stop the systray
        logger.info("Stopping systray icon")
        self.icon.stop()

    @staticmethod
    def restart_pc():
        logger.info("Rebooting computer")
        logger.info("End of log")
        assert os.system("shutdown /r /t 10") == 0

    async def start_cmd_server(self, quit_event):
        try:
            asyncio.create_task(self.server_loop())
            server_stop_task = asyncio.create_task(self.server_stop(quit_event))
            await server_stop_task
        except:
            logger.exception(traceback.format_exc())

    async def handle_cmd(self, reader, writer):
        data = await reader.read(100)
        message = data.decode()
        addr = writer.get_extra_info("peername")

        logger.info(f"Received {message!r} from {addr!r}")
        if self.setup_done_event.wait():
            if message == "start":
                self.start()
            elif message == "stop":
                self.stop()
            elif message == "quit":
                self.quit()
            elif message == "restart_computer":
                self.quit(True)
            else:
                logger.info(f"Received unknown message: {message!r}")

            logger.info("Close the connection")
            writer.close()

    async def server_loop(self):
        self.server = await asyncio.start_server(
            self.handle_cmd, self._server_host, self._port
        )

        addr = self.server.sockets[0].getsockname()
        logger.info(f"Serving on {addr}")

        async with self.server:
            await self.server.serve_forever()

    async def server_stop(self, quit_event):
        while not quit_event.is_set():
            await asyncio.sleep(1)
        self.server.close()


def empty_cmd(args):
    parser.print_help()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.set_defaults(func=empty_cmd)
    parser.add_argument(
        "--start",
        action="store_true",
        default=False,
        help="start the profile at launch",
    )
    parser.add_argument(
        "--dev", action="store_true", default=False, help="start in development mode"
    )

    parser.add_argument(
        "--admin", action="store_true", default=False, help="start in admin"
    )

    parser.add_argument(
        "--no-firewall", action="store_true", default=False, help="skip firewall setup"
    )

    args, unknown_args = parser.parse_known_args()

    for unknown in unknown_args:
        logger.warning(f"Command line unknown argument : {unknown}")

    if args.admin:
        # If not admin, run as admin
        # Administrator Rights are needed for firewall settings
        if not ctypes.windll.shell32.IsUserAnAdmin():
            logger.info("Restart run_profile.pyw as admin")
            import win32con
            from win32com.shell.shell import ShellExecuteEx
            from win32com.shell import shellcon

            cmdLine = [sys.executable] + sys.argv
            params = " ".join([f'"{x}"' for x in cmdLine[1:]])
            procInfo = ShellExecuteEx(
                nShow=win32con.SW_SHOWNORMAL,
                fMask=shellcon.SEE_MASK_NOCLOSEPROCESS,
                lpVerb="runas",
                lpFile=f'"{cmdLine[0]}"',
                lpParameters=params,
            )
            sys.exit(0)

    try:
        ProfileRunner(args.start, args.dev, args.no_firewall)
    except Exception as e:
        logger.exception(str(e))
        raise
