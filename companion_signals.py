"""Optional Windows signals used for nonverbal desktop-pet reactions."""

import ctypes
import math
import sys
import uuid


IS_WINDOWS = sys.platform == "win32"
HRESULT = ctypes.c_long


class KeyboardRhythm:
    """Count key-down notifications without reading their event data."""

    def __init__(self):
        self._hook = None
        self._callback = None
        self._user32 = None
        self._count = 0
        self._last_sample = None
        self._level = 0.0

    def start(self):
        """Install on the UI thread, whose event loop delivers the notifications."""
        if self._hook:
            return True
        if not IS_WINDOWS:
            return False
        try:
            if self._callback is None:
                callback_type = ctypes.WINFUNCTYPE(
                    ctypes.c_ssize_t, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t
                )
                self._user32 = ctypes.WinDLL("user32")
                self._user32.SetWindowsHookExW.argtypes = [
                    ctypes.c_int, callback_type, ctypes.c_void_p, ctypes.c_uint32
                ]
                self._user32.SetWindowsHookExW.restype = ctypes.c_void_p
                self._user32.CallNextHookEx.argtypes = [
                    ctypes.c_void_p, ctypes.c_int, ctypes.c_size_t, ctypes.c_ssize_t
                ]
                self._user32.CallNextHookEx.restype = ctypes.c_ssize_t
                self._user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
                self._user32.UnhookWindowsHookEx.restype = ctypes.c_int
                self._callback = callback_type(self._on_notification)
            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
            kernel32.GetModuleHandleW.restype = ctypes.c_void_p
            self._hook = self._user32.SetWindowsHookExW(13, self._callback, kernel32.GetModuleHandleW(None), 0)
        except (OSError, AttributeError):
            return False
        return bool(self._hook)

    def _on_notification(self, code, message, event_data):
        # The opaque event pointer is forwarded, never dereferenced.
        if code == 0 and message in (0x0100, 0x0104) and self._count < 255:
            self._count += 1
        return self._user32.CallNextHookEx(None, code, message, event_data)

    def stop(self):
        if self._hook:
            self._user32.UnhookWindowsHookEx(self._hook)
            self._hook = None
        self._count = 0
        self._last_sample = None
        self._level = 0.0

    def sample(self, now):
        if not self._hook:
            return 0.0
        if self._last_sample is None:
            self._last_sample = now
            return 0.0
        elapsed = now - self._last_sample
        if elapsed < 0.08:
            return self._level
        self._last_sample = now
        count, self._count = self._count, 0
        target = min(1.0, count / elapsed / 9.0)
        time_constant = 0.18 if target > self._level else 0.50
        self._level = target + (self._level - target) * math.exp(-elapsed / time_constant)
        return self._level


class _GUID(ctypes.Structure):
    _fields_ = [
        ("data1", ctypes.c_uint32), ("data2", ctypes.c_uint16), ("data3", ctypes.c_uint16),
        ("data4", ctypes.c_ubyte * 8),
    ]


_DEVICE_CLASS = _GUID.from_buffer_copy(uuid.UUID("bcde0395-e52f-467c-8e3d-c4579291692e").bytes_le)
_ENUMERATOR = _GUID.from_buffer_copy(uuid.UUID("a95664d2-9614-4f35-a746-de8db63617e6").bytes_le)
_AUDIO_METER = _GUID.from_buffer_copy(uuid.UUID("c02216f6-8c67-4b5b-9d00-d008e73e0064").bytes_le)


def _method(instance, slot, result, *arguments):
    table = ctypes.cast(instance, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    return ctypes.WINFUNCTYPE(result, ctypes.c_void_p, *arguments)(table[slot])


def _release(instance):
    if instance:
        _method(instance, 2, ctypes.c_ulong)(instance)


class AudioMeter:
    """Read the default playback endpoint's peak level without accessing audio samples."""

    def __init__(self):
        self._ole32 = None
        self._owns_com = False
        self._enumerator = None
        self._meter = None
        self._read_peak = None
        self._next_connection = 0.0
        self._next_sample = 0.0
        self._level = 0.0

    def _create_enumerator(self):
        if self._enumerator:
            return True
        if self._ole32 is None:
            self._ole32 = ctypes.WinDLL("ole32")
            self._ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            self._ole32.CoInitializeEx.restype = HRESULT
            self._ole32.CoUninitialize.argtypes = []
            self._ole32.CoUninitialize.restype = None
            self._ole32.CoCreateInstance.argtypes = [
                ctypes.POINTER(_GUID), ctypes.c_void_p, ctypes.c_uint32,
                ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p),
            ]
            self._ole32.CoCreateInstance.restype = HRESULT
            result = self._ole32.CoInitializeEx(None, 2)
            self._owns_com = result >= 0
            if not self._owns_com and (result & 0xFFFFFFFF) != 0x80010106:
                self._ole32 = None
                return False
        enumerator = ctypes.c_void_p()
        result = self._ole32.CoCreateInstance(
            ctypes.byref(_DEVICE_CLASS), None, 1, ctypes.byref(_ENUMERATOR), ctypes.byref(enumerator)
        )
        if result >= 0 and enumerator:
            self._enumerator = enumerator
            return True
        _release(enumerator)
        return False

    def _drop_meter(self):
        _release(self._meter)
        self._meter = self._read_peak = None

    def _connect(self):
        device = ctypes.c_void_p()
        meter = ctypes.c_void_p()
        if not self._create_enumerator():
            self._drop_meter()
            return False
        endpoint = _method(
            self._enumerator, 4, HRESULT, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)
        )
        if endpoint(self._enumerator, 0, 1, ctypes.byref(device)) < 0 or not device:
            _release(device)
            self._drop_meter()
            return False
        try:
            activate = _method(
                device, 3, HRESULT, ctypes.POINTER(_GUID), ctypes.c_uint32, ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p)
            )
            result = activate(device, ctypes.byref(_AUDIO_METER), 23, None, ctypes.byref(meter))
        finally:
            _release(device)
        self._drop_meter()
        if result < 0 or not meter:
            _release(meter)
            return False
        self._meter = meter
        self._read_peak = _method(meter, 3, HRESULT, ctypes.POINTER(ctypes.c_float))
        return True

    def sample(self, now):
        if not IS_WINDOWS:
            return 0.0
        if now < self._next_sample:
            return self._level
        self._next_sample = now + 0.12
        if now >= self._next_connection:
            try:
                connected = self._connect()
            except (OSError, AttributeError):
                self._drop_meter()
                connected = False
            self._next_connection = now + (8.0 if connected else 2.0)
        if self._read_peak is None:
            self._level = 0.0
            return self._level
        peak = ctypes.c_float()
        if self._read_peak(self._meter, ctypes.byref(peak)) < 0:
            self._drop_meter()
            self._next_connection = now + 0.8
        self._level = max(0.0, min(1.0, peak.value)) if self._meter and math.isfinite(peak.value) else 0.0
        return self._level

    def close(self):
        self._drop_meter()
        _release(self._enumerator)
        self._enumerator = None
        if self._owns_com:
            self._ole32.CoUninitialize()
        self._owns_com = False
        self._ole32 = None
        self._next_sample = self._next_connection = self._level = 0.0
