"""
Wrapper for Windows Core Audio APIs
"""
import comtypes
from enum import Enum
from ctypes import HRESULT, POINTER, Structure, Union, c_float, c_longlong, c_uint32
from ctypes.wintypes import (
    BOOL,
    DWORD,
    INT,
    LONG,
    LPCWSTR,
    LPWSTR,
    UINT,
    ULARGE_INTEGER,
    VARIANT_BOOL,
    WORD,
)

from comtypes.automation import VARTYPE, VT_BOOL, VT_CLSID, VT_LPWSTR, VT_UI4

from comtypes import COMMETHOD, GUID, IUnknown

CLSID_MMDeviceEnumerator = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")


class PROPERTYKEY(Structure):
    _fields_ = [("fmtid", GUID), ("pid", DWORD)]


PKEY_DeviceInterface_FriendlyName = PROPERTYKEY()
PKEY_DeviceInterface_FriendlyName.fmtid = GUID("{b3f8fa53-0004-438e-9003-51a46e139bfc}")
PKEY_DeviceInterface_FriendlyName.pid = 6

PKEY_DeviceInterface_DeviceDesc = PROPERTYKEY()
PKEY_DeviceInterface_DeviceDesc.fmtid = GUID("{a45c254e-df1c-4efd-8020-67d146a850e0}")
PKEY_DeviceInterface_DeviceDesc.pid = 2


class EDataFlow(Enum):
    eRender = 0
    eCapture = 1
    eAll = 2
    EDataFlow_enum_count = 3


class ERole(Enum):
    eConsole = 0
    eMultimedia = 1
    eCommunications = 2
    ERole_enum_count = 3


class EDeviceState(Enum):
    DEVICE_STATE_ACTIVE = 0x1
    DEVICE_STATE_DISABLED = 0x2
    DEVICE_STATE_NOTPRESENT = 0x4
    DEVICE_STATE_UNPLUGGED = 0x8
    DEVICE_STATEMASK_ALL = 0xF


class PROPVARIANT_UNION(Union):
    _fields_ = [
        ("lVal", LONG),
        ("uhVal", ULARGE_INTEGER),
        ("boolVal", VARIANT_BOOL),
        ("pwszVal", LPWSTR),
        ("puuid", GUID),
    ]


class PROPVARIANT(Structure):
    _fields_ = [
        ("vt", VARTYPE),
        ("reserved1", WORD),
        ("reserved2", WORD),
        ("reserved3", WORD),
        ("union", PROPVARIANT_UNION),
    ]

    def GetValue(self):
        vt = self.vt
        if vt == VT_BOOL:
            return self.union.boolVal != 0
        elif vt == VT_LPWSTR:
            # return Marshal.PtrToStringUni(union.pwszVal)
            return self.union.pwszVal
        elif vt == VT_UI4:
            return self.union.lVal
        elif vt == VT_CLSID:
            # TODO
            # return (Guid)Marshal.PtrToStructure(union.puuid, typeof(Guid))
            return
        else:
            return "%s:?" % (vt)


class IPropertyStore(IUnknown):
    _iid_ = GUID("{886d8eeb-8cf2-4446-8d02-cdba1dbdcf99}")
    _methods_ = (
        # HRESULT GetCount([out] DWORD *cProps);
        COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(DWORD), "cProps")),
        # HRESULT GetAt(
        # [in] DWORD iProp,
        # [out] PROPERTYKEY *pkey);
        COMMETHOD(
            [],
            HRESULT,
            "GetAt",
            (["in"], DWORD, "iProp"),
            (["out"], POINTER(PROPERTYKEY), "pkey"),
        ),
        # HRESULT GetValue(
        # [in] REFPROPERTYKEY key,
        # [out] PROPVARIANT *pv);
        COMMETHOD(
            [],
            HRESULT,
            "GetValue",
            (["in"], POINTER(PROPERTYKEY), "key"),
            (["out"], POINTER(PROPVARIANT), "pv"),
        ),
        # HRESULT SetValue([out] LPWSTR *ppstrId);
        COMMETHOD([], HRESULT, "SetValue", (["out"], POINTER(LPWSTR), "ppstrId")),
        # HRESULT Commit();
        COMMETHOD([], HRESULT, "Commit"),
    )


class IMMDevice(IUnknown):
    _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
    _methods_ = (
        # HRESULT Activate(
        # [in] REFIID iid,
        # [in] DWORD dwClsCtx,
        # [in] PROPVARIANT *pActivationParams,
        # [out] void **ppInterface);
        COMMETHOD(
            [],
            HRESULT,
            "Activate",
            (["in"], POINTER(GUID), "iid"),
            (["in"], DWORD, "dwClsCtx"),
            (["in"], POINTER(DWORD), "pActivationParams"),
            (["out"], POINTER(POINTER(IUnknown)), "ppInterface"),
        ),
        # HRESULT OpenPropertyStore(
        # [in] DWORD stgmAccess,
        # [out] IPropertyStore **ppProperties);
        COMMETHOD(
            [],
            HRESULT,
            "OpenPropertyStore",
            (["in"], DWORD, "stgmAccess"),
            (["out"], POINTER(POINTER(IPropertyStore)), "ppProperties"),
        ),
        # HRESULT GetId([out] LPWSTR *ppstrId);
        COMMETHOD([], HRESULT, "GetId", (["out"], POINTER(LPWSTR), "ppstrId")),
        # HRESULT GetState([out] DWORD *pdwState);
        COMMETHOD([], HRESULT, "GetState", (["out"], POINTER(DWORD), "pdwState")),
    )


class IMMDeviceCollection(IUnknown):
    _iid_ = GUID("{0BD7A1BE-7A1A-44DB-8397-CC5392387B5E}")
    _methods_ = (
        # HRESULT GetCount([out] UINT *pcDevices);
        COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(UINT), "pcDevices")),
        # HRESULT Item([in] UINT nDevice, [out] IMMDevice **ppDevice);
        COMMETHOD(
            [],
            HRESULT,
            "Item",
            (["in"], UINT, "nDevice"),
            (["out"], POINTER(POINTER(IMMDevice)), "ppDevice"),
        ),
    )


class IMMDeviceEnumerator(IUnknown):
    _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
    _methods_ = (
        # HRESULT EnumAudioEndpoints(
        # [in] EDataFlow dataFlow,
        # [in] DWORD dwStateMask,
        # [out] IMMDeviceCollection **ppDevices);
        COMMETHOD(
            [],
            HRESULT,
            "EnumAudioEndpoints",
            (["in"], DWORD, "dataFlow"),
            (["in"], DWORD, "dwStateMask"),
            (["out"], POINTER(POINTER(IMMDeviceCollection)), "ppDevices"),
        ),
        # HRESULT GetDefaultAudioEndpoint(
        # [in] EDataFlow dataFlow,
        # [in] ERole role,
        # [out] IMMDevice **ppDevice);
        COMMETHOD(
            [],
            HRESULT,
            "GetDefaultAudioEndpoint",
            (["in"], DWORD, "dataFlow"),
            (["in"], DWORD, "role"),
            (["out"], POINTER(POINTER(IMMDevice)), "ppDevices"),
        ),
        # HRESULT GetDevice(
        # [in] LPCWSTR pwstrId,
        # [out] IMMDevice **ppDevice);
        COMMETHOD(
            [],
            HRESULT,
            "GetDevice",
            (["in"], LPCWSTR, "pwstrId"),
            (["out"], POINTER(POINTER(IMMDevice)), "ppDevice"),
        ),
        # HRESULT RegisterEndpointNotificationCallback(
        # [in] IMMNotificationClient *pClient);
        COMMETHOD(
            [],
            HRESULT,
            "RegisterEndpointNotificationCallback",
            (["in"], POINTER(IUnknown), "pClient"),
        ),
        # HRESULT UnregisterEndpointNotificationCallback(
        # [in] IMMNotificationClient *pClient);
        COMMETHOD([], HRESULT, "NotImpl2"),
    )


class IMMNotificationClient(IUnknown):
    _iid_ = GUID("{7991EEC9-7E89-4D85-8390-6C703CEC60C0}")
    _methods_ = (
        # HRESULT OnDefaultDeviceChanged(EDataFlow flow, ERole role, LPCWSTR pwstrDefaultDeviceId);
        COMMETHOD(
            [],
            HRESULT,
            "OnDefaultDeviceChanged",
            (["in"], DWORD, "dataFlow"),
            (["in"], DWORD, "role"),
            (["out"], POINTER(UINT), "pcDevices"),
        ),
        COMMETHOD([], HRESULT, "NotImpl1"),
    )


class AudioUtilities(object):
    @staticmethod
    def GetDefaultRender():
        """
        get the 1st render + multimedia device
        """
        deviceEnumerator = comtypes.CoCreateInstance(
            CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER
        )
        render = deviceEnumerator.GetDefaultAudioEndpoint(
            EDataFlow.eRender.value, ERole.eMultimedia.value
        )
        return render

    @staticmethod
    def GetDefaultCapture():
        """
        get the 1st capture + multimedia device
        """
        deviceEnumerator = comtypes.CoCreateInstance(
            CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER
        )
        capture = deviceEnumerator.GetDefaultAudioEndpoint(
            EDataFlow.eCapture.value, ERole.eMultimedia.value
        )
        return capture

    @staticmethod
    def GetActiveRendersFriendlyName():
        deviceEnumerator = comtypes.CoCreateInstance(
            CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER
        )
        renders = deviceEnumerator.EnumAudioEndpoints(
            EDataFlow.eRender.value, EDeviceState.DEVICE_STATE_ACTIVE.value
        )
        count = renders.GetCount()
        renders_friendlyname = []
        for i in range(count):
            endpoint = renders.Item(i)
            renders_friendlyname.append(
                endpoint.OpenPropertyStore(0)
                .GetValue(PKEY_DeviceInterface_FriendlyName)
                .GetValue()
            )
        return renders_friendlyname


def getDefaultRenderFriendlyName():
    name = ""
    try:
        name = (
            AudioUtilities.GetDefaultRender()
            .OpenPropertyStore(0)
            .GetValue(PKEY_DeviceInterface_FriendlyName)
            .GetValue()
        )
    except:
        pass
    return name


def getDefaultRenderDesc():
    name = ""
    try:
        name = (
            AudioUtilities.GetDefaultRender()
            .OpenPropertyStore(0)
            .GetValue(PKEY_DeviceInterface_DeviceDesc)
            .GetValue()
        )
    except:
        pass
    return name


def getDefaultCaptureFriendlyName():
    name = ""
    try:
        name = (
            AudioUtilities.GetDefaultCapture()
            .OpenPropertyStore(0)
            .GetValue(PKEY_DeviceInterface_FriendlyName)
            .GetValue()
        )
    except:
        pass
    return name


def getDefaultCaptureDesc():
    name = ""
    try:
        name = (
            AudioUtilities.GetDefaultCapture()
            .OpenPropertyStore(0)
            .GetValue(PKEY_DeviceInterface_DeviceDesc)
            .GetValue()
        )
    except:
        pass
    return name


if __name__ == "__main__":
    print(f"Default Render Friendly Name: {getDefaultRenderFriendlyName()}")
    print(f"Default Render Description: {getDefaultRenderDesc()}")
    print(f"Default Capture Friendly Name: {getDefaultCaptureFriendlyName()}")
    print(f"Default Capture Description: {getDefaultCaptureDesc()}")
    print(AudioUtilities.GetActiveRendersFriendlyName())
