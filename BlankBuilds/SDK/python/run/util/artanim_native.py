import ctypes
import os
from pathlib import Path

from util.config import sdkbin_path
from util.logsystem import logger



class ArtanimNative:
    def __init__(
        self, artanim_native_dllpath=os.path.join(sdkbin_path, "artanim-native.dll")
    ):
        """
        Load artanim-native.dll and wrap helpers_GetNetworkDomainId
        """
        if Path(artanim_native_dllpath).exists():
            ctypes.windll.kernel32.SetDllDirectoryW(None)
            os.chdir(os.path.dirname(artanim_native_dllpath))
            logger.info(f"loading: {artanim_native_dllpath}")
            artanim_native_dll = ctypes.WinDLL(artanim_native_dllpath)

            # Add get_domain_id method
            get_dommain_id_proto = ctypes.WINFUNCTYPE(ctypes.c_int)
            self.get_domain_id = get_dommain_id_proto(
                ("helpers_GetNetworkDomainId", artanim_native_dll)
            )
        else:
            msg = f"{artanim_native_dllpath} does not exist"
            logger.error(msg)
            raise Exception(msg)

