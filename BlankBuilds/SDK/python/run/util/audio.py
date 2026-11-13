import os
from enum import Enum

import util.audiocore
from util.common import system_cmd
from util.config import projectdir
from util.logsystem import logger


class Direction(Enum):
    OUT = 0
    IN = 1


class AudioConfig:
    _nircmd = os.path.join(projectdir, "resources", "nircmd.exe")

    def __init__(self, device, level, direction):
        self.device = device
        self.level = level
        self.volume = None
        self.direction = direction
        self._set_volume = True
        self._warn = True # Flag used to log the warning only once if there is a device mismatch

        if level is not None:
            if 0 <= int(level) <= 100:
                self.volume = 65535 * int(level) / 100
            else:
                logger.warning(
                    f"{self.direction} {self.device} volume level is set to {level} in profile.xml. It must be in range [0:100]."
                )
                
        

    def get_default(self):
        if self.direction == Direction.OUT:
            return util.audiocore.getDefaultRenderDesc()
        else:
            return util.audiocore.getDefaultCaptureDesc()

    def set_default(self):
        if self.device is not None:
            #set the default device
            if self.get_default() != self.device and self.device != "":
                self._set_volume = True
                
                system_cmd(f'{self._nircmd} setdefaultsounddevice "{self.device}" 1', log=self._warn)
                system_cmd(f'{self._nircmd} setdefaultsounddevice "{self.device}" 2', log=self._warn)
            
            #verify that default device has been well set and set volume
            if self.get_default() != self.device:
                self._set_volume = True
                if self.device == "" and self._warn:
                    logger.warning(
                        f"Audio device is {self.get_default()} but there should be no device"
                    )
                elif self._warn:
                    logger.warning(
                        f"Audio device is {self.get_default()} but should be {self.device}"
                    )
                self._warn = False
                return 1
            else:
                self._warn = True
                self.set_volume()
        return 0

    def set_volume(self):
        if (self.volume is not None) and self._set_volume:
            logger.info(
                f"Set audio device {self.device} volume level to {self.level}."
            )
            system_cmd(
                f"{self._nircmd} setvolume {self.direction.value} {self.volume} {self.volume}"
            )
            self._set_volume = False
