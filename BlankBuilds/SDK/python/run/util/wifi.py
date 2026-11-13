import os, time
import psutil
import subprocess
import tempfile

import win32con

from util.config import projectdir
from util.common import system_cmd
from util.logsystem import logger


class WifiConfig:
    _wifixml_template = os.path.join(projectdir, "resources", "wifi_template.xml")

    def __init__(self, ssid, password):
        self.ssid = ssid
        self.password = password
        self.wifi_xml_path = None

    def connect(self):
        with tempfile.NamedTemporaryFile(
            "w+", suffix=".xml", delete=False
        ) as ftmp, open(self._wifixml_template) as fxml:
            hexssid = "".join(f"{ord(c):02x}" for c in self.ssid)
            ftmp.write(
                fxml.read()
                .replace("@Ssid@", self.ssid)
                .replace("@SsidHex@", hexssid)
                .replace("@Password@", self.password)
            )

        # delete all known profiles to avoid connection to other network
        # in case on connection issue
        # it might take sometime before WiFi is ready, so we try for 30s
        res = 1
        counter = 30
        while res != 0 and counter > 0:
            counter -= 1
            time.sleep(1)
            res = system_cmd("netsh wlan delete profile *")

        # log ethernet interfaces stat and Wifi networks
        logger.info("net_if_stats:")
        for k, v in psutil.net_if_stats().items():
            logger.info(f"    {k} : {v}")

        retries = 20
        try:
            for i in range(retries):
                networks_str = subprocess.check_output(
                    "netsh wlan show networks",
                    stderr=subprocess.STDOUT,
                    creationflags=win32con.CREATE_NO_WINDOW,
                ).decode("utf-8", errors="ignore")
                if self.ssid.lower() in networks_str.lower():
                    break
                if i == retries - 1:
                    raise Exception(
                        f"{self.ssid} SSID is not available in network list"
                    )
                time.sleep(1)
            for line in networks_str.split("\r\n"):
                logger.info(line)
        except subprocess.CalledProcessError as e:
            for line in e.output.decode("utf-8", errors="ignore").split("\r\n"):
                logger.info(line)

        # retry during 30s in case where Wi-Fi adapter is not ready
        for _ in range(10):
            status = system_cmd(f'netsh wlan add profile filename="{ftmp.name}"')
            if status == 0:
                break
            time.sleep(1)
        if status != 0:
            raise Exception(
                f'This command exits with code {status}: netsh wlan add profile filename="{ftmp.name}"'
            )

        # connect to SSID
        cmd = f'netsh wlan connect name="{self.ssid}"'
        for _ in range(retries):
            status = system_cmd(cmd)
            if status == 0: break
            time.sleep(1)
        if  status != 0:
            raise Exception(f'Wi-Fi connection fails : {cmd} exits with status {status}')

        os.remove(ftmp.name)

    @staticmethod
    def disconnect():
        logger.info("Disconnecting from Wifi.")
        assert system_cmd("netsh wlan disconnect") == 0


if __name__ == "__main__":
    WifiConfig("POD1", "@rtanim_007!gva").connect()
