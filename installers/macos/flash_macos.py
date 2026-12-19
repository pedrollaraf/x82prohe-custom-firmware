#!/usr/bin/env python3
"""
Firmware flasher (Tri-Mode v10) for Attack Shark X82 PRO HE on macOS.
Zero external dependencies: uses only Python 3 + native macOS IOKit/CoreFoundation.

Usage:
  python3 flash_macos.py
  python3 flash_macos.py --reset               (recommended on first install from stock/bricked firmware)
  python3 flash_macos.py /path/to/firmware.bin
"""

import ctypes
import os
import struct
import sys
import time

CF = ctypes.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
IO = ctypes.CDLL("/System/Library/Frameworks/IOKit.framework/IOKit")

c_void_p = ctypes.c_void_p
c_int = ctypes.c_int
c_int32 = ctypes.c_int32
c_uint32 = ctypes.c_uint32
c_long = ctypes.c_long
c_double = ctypes.c_double
c_char_p = ctypes.c_char_p

kCFStringEncodingUTF8 = 0x08000100
kCFNumberIntType = 9
kIOHIDReportTypeFeature = 2

CF.CFStringCreateWithCString.argtypes = [c_void_p, c_char_p, c_uint32]
CF.CFStringCreateWithCString.restype = c_void_p
CF.CFNumberCreate.argtypes = [c_void_p, c_long, c_void_p]
CF.CFNumberCreate.restype = c_void_p
CF.CFNumberGetValue.argtypes = [c_void_p, c_long, c_void_p]
CF.CFNumberGetValue.restype = ctypes.c_bool
CF.CFDictionaryCreateMutable.argtypes = [c_void_p, c_long, c_void_p, c_void_p]
CF.CFDictionaryCreateMutable.restype = c_void_p
CF.CFDictionarySetValue.argtypes = [c_void_p, c_void_p, c_void_p]
CF.CFSetGetCount.argtypes = [c_void_p]
CF.CFSetGetCount.restype = c_long
CF.CFSetGetValues.argtypes = [c_void_p, ctypes.POINTER(c_void_p)]
CF.CFSetGetValues.restype = None
CF.CFRelease.argtypes = [c_void_p]
CF.CFRunLoopGetCurrent.argtypes = []
CF.CFRunLoopGetCurrent.restype = c_void_p
CF.CFRunLoopRunInMode.argtypes = [c_void_p, c_double, ctypes.c_bool]
CF.CFRunLoopRunInMode.restype = c_int32

kCFRunLoopDefaultMode = c_void_p.in_dll(CF, "kCFRunLoopDefaultMode")
kCFTypeDictionaryKeyCallBacks = c_void_p.in_dll(CF, "kCFTypeDictionaryKeyCallBacks")
kCFTypeDictionaryValueCallBacks = c_void_p.in_dll(CF, "kCFTypeDictionaryValueCallBacks")

IO.IOHIDManagerCreate.argtypes = [c_void_p, c_uint32]
IO.IOHIDManagerCreate.restype = c_void_p
IO.IOHIDManagerSetDeviceMatching.argtypes = [c_void_p, c_void_p]
IO.IOHIDManagerScheduleWithRunLoop.argtypes = [c_void_p, c_void_p, c_void_p]
IO.IOHIDManagerOpen.argtypes = [c_void_p, c_uint32]
IO.IOHIDManagerOpen.restype = c_int32
IO.IOHIDManagerClose.argtypes = [c_void_p, c_uint32]
IO.IOHIDManagerClose.restype = c_int32
IO.IOHIDManagerCopyDevices.argtypes = [c_void_p]
IO.IOHIDManagerCopyDevices.restype = c_void_p
IO.IOHIDDeviceGetProperty.argtypes = [c_void_p, c_void_p]
IO.IOHIDDeviceGetProperty.restype = c_void_p
IO.IOHIDDeviceOpen.argtypes = [c_void_p, c_uint32]
IO.IOHIDDeviceOpen.restype = c_int32
IO.IOHIDDeviceClose.argtypes = [c_void_p, c_uint32]
IO.IOHIDDeviceClose.restype = c_int32
IO.IOHIDDeviceSetReport.argtypes = [c_void_p, c_uint32, c_long, c_void_p, c_long]
IO.IOHIDDeviceSetReport.restype = c_int32
IO.IOHIDDeviceGetReport.argtypes = [c_void_p, c_uint32, c_long, c_void_p, ctypes.POINTER(c_long)]
IO.IOHIDDeviceGetReport.restype = c_int32

# Valid keyboard PIDs (ignores 0x5026 which is the 2.4G dongle)
KEYBOARD_PIDS = {0x5030, 0x502D, 0x502F}


def cfstr(s):
    return CF.CFStringCreateWithCString(None, s.encode("utf-8"), kCFStringEncodingUTF8)


def cfint(n):
    v = c_int(n)
    return CF.CFNumberCreate(None, kCFNumberIntType, ctypes.byref(v))


K_VID = cfstr("VendorID")
K_PID = cfstr("ProductID")
K_UP = cfstr("PrimaryUsagePage")
K_U = cfstr("PrimaryUsage")


def get_int(dev, key):
    ref = IO.IOHIDDeviceGetProperty(dev, key)
    if not ref:
        return 0
    val = c_int(0)
    if CF.CFNumberGetValue(ref, kCFNumberIntType, ctypes.byref(val)):
        return val.value
    return 0


def make_mgr(vid, up):
    mgr = IO.IOHIDManagerCreate(None, 0)
    match = CF.CFDictionaryCreateMutable(
        None,
        2,
        ctypes.byref(kCFTypeDictionaryKeyCallBacks),
        ctypes.byref(kCFTypeDictionaryValueCallBacks),
    )
    CF.CFDictionarySetValue(match, K_VID, cfint(vid))
    CF.CFDictionarySetValue(match, K_UP, cfint(up))
    IO.IOHIDManagerSetDeviceMatching(mgr, match)
    IO.IOHIDManagerScheduleWithRunLoop(mgr, CF.CFRunLoopGetCurrent(), kCFRunLoopDefaultMode)
    IO.IOHIDManagerOpen(mgr, 0)
    return mgr


def find_dev(mgr, pid_set=None, usage_filter=None):
    CF.CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.05, False)
    devset = IO.IOHIDManagerCopyDevices(mgr)
    if not devset:
        return None
    found = None
    cnt = CF.CFSetGetCount(devset)
    if cnt > 0:
        arr = (c_void_p * cnt)()
        CF.CFSetGetValues(devset, arr)
        for i in range(cnt):
            d = arr[i]
            pid = get_int(d, K_PID)
            u = get_int(d, K_U)
            if (pid_set is None or pid in pid_set) and (usage_filter is None or u == usage_filter):
                found = d
                break
    CF.CFRelease(devset)
    return found


def send_feature(dev, data64):
    assert len(data64) == 64
    buf = (ctypes.c_uint8 * 64)(*data64)
    return IO.IOHIDDeviceSetReport(dev, kIOHIDReportTypeFeature, 0, buf, 64)


def recv_feature(dev):
    buf = (ctypes.c_uint8 * 64)()
    length = c_long(64)
    r = IO.IOHIDDeviceGetReport(dev, kIOHIDReportTypeFeature, 0, buf, ctypes.byref(length))
    if r != 0:
        return None
    return bytes(buf[: length.value])


def hdr_bit7(payload):
    f = bytearray(64)
    f[: len(payload)] = payload
    f[7] = (0xFF - (sum(f[:7]) & 0xFF)) & 0xFF
    return bytes(f)


def xfer_bit7(dev, payload, delay=0.05):
    if send_feature(dev, hdr_bit7(bytes(payload))) != 0:
        return None
    time.sleep(delay)
    return recv_feature(dev)


def load_slice(path):
    with open(path, "rb") as f:
        img = f.read()
    if len(img) < 0x5208 or img[0x5000:0x500E] != b"AT32F405 8KMKB":
        raise ValueError("Invalid firmware image (missing AT32F405 8KMKB signature).")
    slc = img[0x5000:]
    if len(slc) > (0x28000 - 0x5000):
        raise ValueError("Firmware exceeds application region (144 KB).")
    sp, rv = struct.unpack_from("<II", slc, 0x200)
    if not (0x20000000 <= sp <= 0x20020000 and (rv & 1) == 1 and 0x08005200 <= (rv & ~1) < 0x08028000):
        raise ValueError("Invalid ARM vector table in firmware.")
    return slc


def resolve_image_path(args):
    for a in args:
        if not a.startswith("-"):
            return a
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(script_dir, "fw_2949_x82_v10.bin"),
        os.path.join(script_dir, "firmware", "fw_2949_x82_v10.bin"),
        os.path.join(script_dir, "..", "..", "firmware", "fw_2949_x82_v10.bin"),
        os.path.join(os.getcwd(), "firmware", "fw_2949_x82_v10.bin"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return os.path.normpath(c)
    return os.path.normpath(candidates[2])


def main():
    do_reset = "--reset" in sys.argv[1:]
    image_path = resolve_image_path(sys.argv[1:])

    if not os.path.isfile(image_path):
        print(f"[ERROR] Firmware not found: {image_path}")
        print("Place fw_2949_x82_v10.bin in ./firmware/ or pass the path as an argument:")
        print("  python3 flash_macos.py /path/to/fw_2949_x82_v10.bin")
        sys.exit(1)

    slc = load_slice(image_path)
    chunks = []
    for i in range(0, len(slc), 64):
        c = bytearray(b"\xFF" * 64)
        part = slc[i : i + 64]
        c[: len(part)] = part
        chunks.append(bytes(c))
    cc = len(chunks)
    size = len(slc)
    cks = sum(sum(c) for c in chunks) & 0xFFFFFF
    print(f"Loaded {os.path.basename(image_path)}: slice={size}B, chunks={cc}, checksum=0x{cks:06x}", flush=True)

    mgr_norm = make_mgr(0x3151, 0xFFFF)
    mgr_boot = make_mgr(0x3151, 0xFF01)

    print("Searching for keyboard over USB (3151:5030/502d or bootloader 3151:502a)...", flush=True)
    t0 = time.time()
    boot_dev = None
    entered = False
    while True:
        boot_dev = find_dev(mgr_boot, pid_set={0x502A})
        if boot_dev:
            print("[OK] Keyboard found in BOOTLOADER mode (3151:502a)!", flush=True)
            break
        if not entered:
            nd = find_dev(mgr_norm, pid_set=KEYBOARD_PIDS, usage_filter=2)
            if nd:
                pid = get_int(nd, K_PID)
                print(f"[FOUND] Keyboard in normal mode (3151:{pid:04x}); entering bootloader...", flush=True)
                r0 = IO.IOHIDDeviceOpen(nd, 0)
                if r0 == 0:
                    send_feature(nd, hdr_bit7(bytes([0xC5, 0x3A])))
                    time.sleep(0.1)
                    send_feature(nd, hdr_bit7(bytes([0x7F, 0x55, 0xAA, 0x55, 0xAA])))
                    IO.IOHIDDeviceClose(nd, 0)
                    entered = True
                    t0 = time.time()
                    time.sleep(0.5)
                else:
                    print(f"[ERROR] Failed to open HID (0x{r0 & 0xffffffff:x}). Close any open keyboard driver or retry with sudo.", flush=True)
                    sys.exit(2)
        if entered and time.time() - t0 > 20:
            break
        if not entered and time.time() - t0 > 8:
            break
        time.sleep(0.1)

    if not boot_dev:
        print("[ERROR] Keyboard not detected. Check USB cable, set switch to USB, and close any open drivers.", flush=True)
        sys.exit(2)

    r_open = IO.IOHIDDeviceOpen(boot_dev, 0)
    if r_open != 0:
        print(f"[ERROR] Failed to open bootloader (0x{r_open & 0xffffffff:x}).", flush=True)
        sys.exit(3)

    time.sleep(0.3)

    start_frame = bytearray(64)
    start_frame[0:7] = bytes([0xBA, 0xC0, cc & 0xFF, (cc >> 8) & 0xFF, size & 0xFF, (size >> 8) & 0xFF, (size >> 16) & 0xFF])
    r = send_feature(boot_dev, bytes(start_frame))
    if r != 0:
        print(f"[ERROR] FW_TRANSFER_START failed: 0x{r & 0xffffffff:x}", flush=True)
        IO.IOHIDDeviceClose(boot_dev, 0)
        sys.exit(4)

    print(f"[FLASHING] Sending {cc} chunks...", flush=True)
    time.sleep(0.05)

    for idx, ch in enumerate(chunks):
        r = send_feature(boot_dev, ch)
        if r != 0:
            print(f"[ERROR] Chunk {idx + 1}/{cc} failed: 0x{r & 0xffffffff:x}", flush=True)
            IO.IOHIDDeviceClose(boot_dev, 0)
            sys.exit(5)
        if (idx + 1) % 350 == 0 or idx + 1 == cc:
            print(f"  progress: {idx + 1}/{cc} ({(idx + 1) * 100 // cc}%)", flush=True)
        time.sleep(0.002)

    time.sleep(0.05)
    comp_frame = bytearray(64)
    comp_frame[0:7] = bytes([0xBA, 0xC2, cc & 0xFF, (cc >> 8) & 0xFF, cks & 0xFF, (cks >> 8) & 0xFF, (cks >> 16) & 0xFF])
    r = send_feature(boot_dev, bytes(comp_frame))
    print(f"[FLASHING] COMPLETE sent -> 0x{r & 0xffffffff:x}", flush=True)
    time.sleep(0.08)
    ack = recv_feature(boot_dev)
    if ack:
        print(f"[FLASHING] Bootloader ACK: {ack[:8].hex().upper()}", flush=True)
    IO.IOHIDDeviceClose(boot_dev, 0)

    print("Waiting for keyboard to reboot in normal mode (3151:5030)...", flush=True)
    t1 = time.time()
    norm_dev = None
    while time.time() - t1 < 20:
        nd = find_dev(mgr_norm, pid_set=KEYBOARD_PIDS, usage_filter=2)
        if nd:
            norm_dev = nd
            break
        time.sleep(0.3)

    if not norm_dev:
        print("[WARN] Keyboard did not re-enumerate within 20s; check USB cable.", flush=True)
        sys.exit(6)

    pid = get_int(norm_dev, K_PID)
    print(f"[SUCCESS] Keyboard rebooted in normal mode (3151:{pid:04x})!", flush=True)

    if IO.IOHIDDeviceOpen(norm_dev, 0) == 0:
        if do_reset:
            print("Sending SET_RESET (0x01) to initialize clean 82-key layout...", flush=True)
            xfer_bit7(norm_dev, [0x01], delay=1.5)
        time.sleep(0.6)
        opt = xfer_bit7(norm_dev, [0x89], delay=0.05)
        if opt:
            mode = "Mac" if opt[1] == 1 else "Windows"
            print(f"  GET_KBOPTION (0x89): {opt[:8].hex().upper()} (current mode: {mode})", flush=True)
        IO.IOHIDDeviceClose(norm_dev, 0)

    print("Done!", flush=True)


if __name__ == "__main__":
    main()
