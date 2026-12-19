<#
.SYNOPSIS
  Firmware flasher (Tri-Mode v10) for Attack Shark X82 PRO HE on Windows.
  Zero external dependencies: uses built-in PowerShell + Win32 HID API.

.USAGE
  powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1
  powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1 -Reset
  powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1 -FirmwarePath .\firmware\fw_2949_x82_v10.bin
#>

param(
    [string]$FirmwarePath = "",
    [switch]$Reset
)

$ErrorActionPreference = "Stop"

$code = @"
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;
using Microsoft.Win32.SafeHandles;

public class X82ProHeWinFlasherV10 {
    [StructLayout(LayoutKind.Sequential)] struct SP_DEVICE_INTERFACE_DATA { public int cbSize; public Guid InterfaceClassGuid; public int Flags; public IntPtr Reserved; }
    [StructLayout(LayoutKind.Sequential)] struct HIDD_ATTRIBUTES { public int Size; public ushort VendorID; public ushort ProductID; public ushort VersionNumber; }
    [StructLayout(LayoutKind.Sequential)] struct HIDP_CAPS {
        public ushort Usage; public ushort UsagePage; public ushort a1,a2,a3;
        [MarshalAs(UnmanagedType.ByValArray, SizeConst = 17)] public ushort[] Reserved;
        public ushort a,b,c,d,e,f,g,h,i,j;
    }
    [DllImport("hid.dll")] static extern void HidD_GetHidGuid(out Guid hidGuid);
    [DllImport("hid.dll")] static extern bool HidD_GetAttributes(SafeFileHandle h, ref HIDD_ATTRIBUTES attr);
    [DllImport("hid.dll")] static extern bool HidD_GetPreparsedData(SafeFileHandle h, out IntPtr p);
    [DllImport("hid.dll")] static extern bool HidD_FreePreparsedData(IntPtr p);
    [DllImport("hid.dll")] static extern int HidP_GetCaps(IntPtr p, out HIDP_CAPS caps);
    [DllImport("hid.dll", SetLastError = true)] static extern bool HidD_SetFeature(SafeFileHandle h, byte[] buf, int len);
    [DllImport("hid.dll", SetLastError = true)] static extern bool HidD_GetFeature(SafeFileHandle h, byte[] buf, int len);
    [DllImport("setupapi.dll", CharSet = CharSet.Auto, SetLastError = true)] static extern IntPtr SetupDiGetClassDevs(ref Guid classGuid, IntPtr e, IntPtr h, uint f);
    [DllImport("setupapi.dll", SetLastError = true)] static extern bool SetupDiEnumDeviceInterfaces(IntPtr i, IntPtr d, ref Guid g, uint idx, ref SP_DEVICE_INTERFACE_DATA data);
    [DllImport("setupapi.dll", CharSet = CharSet.Auto, SetLastError = true)] static extern bool SetupDiGetDeviceInterfaceDetail(IntPtr i, ref SP_DEVICE_INTERFACE_DATA data, IntPtr det, uint sz, out uint req, IntPtr d);
    [DllImport("setupapi.dll")] static extern bool SetupDiDestroyDeviceInfoList(IntPtr i);
    [DllImport("kernel32.dll", CharSet = CharSet.Auto, SetLastError = true)] static extern SafeFileHandle CreateFile(string n, uint a, uint s, IntPtr sec, uint d, uint f, IntPtr t);

    static readonly int[] KEYBOARD_PIDS = new int[] { 0x5030, 0x502D, 0x502F };

    static SafeFileHandle OpenHid(ushort vid, int[] pidFilters, ushort up, int uFilter, out ushort matchedPid) {
        matchedPid = 0;
        Guid g; HidD_GetHidGuid(out g);
        IntPtr info = SetupDiGetClassDevs(ref g, IntPtr.Zero, IntPtr.Zero, 0x12);
        if (info == (IntPtr)(-1)) return null;
        try {
            uint idx = 0;
            while (true) {
                var did = new SP_DEVICE_INTERFACE_DATA { cbSize = Marshal.SizeOf(typeof(SP_DEVICE_INTERFACE_DATA)) };
                if (!SetupDiEnumDeviceInterfaces(info, IntPtr.Zero, ref g, idx++, ref did)) break;
                uint req = 0; SetupDiGetDeviceInterfaceDetail(info, ref did, IntPtr.Zero, 0, out req, IntPtr.Zero);
                IntPtr det = Marshal.AllocHGlobal((int)req);
                try {
                    Marshal.WriteInt32(det, IntPtr.Size == 8 ? 8 : 6);
                    if (!SetupDiGetDeviceInterfaceDetail(info, ref did, det, req, out req, IntPtr.Zero)) continue;
                    string path = Marshal.PtrToStringAuto(IntPtr.Add(det, 4));
                    var h = CreateFile(path, 0xC0000000u, 3u, IntPtr.Zero, 3u, 0u, IntPtr.Zero);
                    if (h.IsInvalid) h = CreateFile(path, 0u, 3u, IntPtr.Zero, 3u, 0u, IntPtr.Zero);
                    if (h.IsInvalid) continue;
                    var attr = new HIDD_ATTRIBUTES { Size = Marshal.SizeOf(typeof(HIDD_ATTRIBUTES)) };
                    if (HidD_GetAttributes(h, ref attr) && attr.VendorID == vid) {
                        bool pidOk = (pidFilters == null || pidFilters.Length == 0);
                        if (!pidOk) {
                            for (int k = 0; k < pidFilters.Length; k++) {
                                if (attr.ProductID == pidFilters[k]) { pidOk = true; break; }
                            }
                        }
                        if (pidOk) {
                            IntPtr pp;
                            if (HidD_GetPreparsedData(h, out pp)) {
                                HIDP_CAPS caps; HidP_GetCaps(pp, out caps); HidD_FreePreparsedData(pp);
                                if (caps.UsagePage == up && (uFilter < 0 || caps.Usage == uFilter)) {
                                    matchedPid = attr.ProductID;
                                    return h;
                                }
                            }
                        }
                    }
                    h.Dispose();
                } finally { Marshal.FreeHGlobal(det); }
            }
        } finally { SetupDiDestroyDeviceInfoList(info); }
        return null;
    }

    static bool SendRaw(SafeFileHandle h, byte[] data64) {
        byte[] buf = new byte[65]; buf[0] = 0;
        Array.Copy(data64, 0, buf, 1, 64);
        return HidD_SetFeature(h, buf, 65);
    }
    static byte[] RecvRaw(SafeFileHandle h) {
        byte[] buf = new byte[65]; buf[0] = 0;
        if (!HidD_GetFeature(h, buf, 65)) return null;
        byte[] r = new byte[64]; Array.Copy(buf, 1, r, 0, 64);
        return r;
    }
    static byte[] MakeBit7(params byte[] p) {
        byte[] f = new byte[64]; int sum = 0;
        for (int i = 0; i < p.Length && i < 7; i++) { f[i] = p[i]; sum += p[i]; }
        f[7] = (byte)((0xFF - (sum & 0xFF)) & 0xFF);
        return f;
    }
    static byte[] XferBit7(SafeFileHandle h, int delayMs, params byte[] p) {
        if (!SendRaw(h, MakeBit7(p))) return null;
        Thread.Sleep(delayMs);
        return RecvRaw(h);
    }

    public static int Flash(string imagePath, bool doReset) {
        if (!File.Exists(imagePath)) {
            Console.WriteLine("[ERROR] Firmware not found: " + imagePath);
            return 1;
        }
        byte[] img = File.ReadAllBytes(imagePath);
        if (img.Length < 0x5208 || Encoding.ASCII.GetString(img, 0x5000, 14) != "AT32F405 8KMKB") {
            Console.WriteLine("[ERROR] Invalid firmware image (missing AT32F405 8KMKB signature).");
            return 1;
        }
        int slcLen = img.Length - 0x5000;
        if (slcLen > (0x28000 - 0x5000)) {
            Console.WriteLine("[ERROR] Firmware exceeds application region (144 KB).");
            return 1;
        }
        uint sp = BitConverter.ToUInt32(img, 0x5200);
        uint rv = BitConverter.ToUInt32(img, 0x5204);
        if (!(sp >= 0x20000000u && sp <= 0x20020000u && (rv & 1u) == 1u && (rv & ~1u) >= 0x08005200u && (rv & ~1u) < 0x08028000u)) {
            Console.WriteLine("[ERROR] Invalid ARM vector table in firmware.");
            return 1;
        }

        int cc = (slcLen + 63) / 64;
        byte[][] chunks = new byte[cc][];
        long cksSum = 0;
        for (int i = 0; i < cc; i++) {
            chunks[i] = new byte[64];
            for (int j = 0; j < 64; j++) {
                int off = 0x5000 + i * 64 + j;
                byte b = (off < img.Length) ? img[off] : (byte)0xFF;
                chunks[i][j] = b; cksSum += b;
            }
        }
        uint cks = (uint)(cksSum & 0xFFFFFF);
        Console.WriteLine(string.Format("Loaded {0}: slice={1}B, chunks={2}, checksum=0x{3:x6}", Path.GetFileName(imagePath), slcLen, cc, cks));

        Console.WriteLine("Searching for keyboard over USB (3151:5030/502d or bootloader 3151:502a)...");
        ushort foundPid;
        SafeFileHandle boot = OpenHid(0x3151, new int[] { 0x502A }, 0xFF01, -1, out foundPid);
        if (boot == null) {
            SafeFileHandle norm = OpenHid(0x3151, KEYBOARD_PIDS, 0xFFFF, 2, out foundPid);
            if (norm == null) {
                Console.WriteLine("[ERROR] Keyboard not detected. Check USB cable, set switch to USB, and close any open drivers.");
                return 2;
            }
            Console.WriteLine(string.Format("[FOUND] Keyboard in normal mode (3151:{0:x4}); entering bootloader...", foundPid));
            using (norm) {
                SendRaw(norm, MakeBit7(0xC5, 0x3A)); Thread.Sleep(100);
                SendRaw(norm, MakeBit7(0x7F, 0x55, 0xAA, 0x55, 0xAA));
            }
            for (int t = 0; t < 40; t++) {
                Thread.Sleep(500);
                boot = OpenHid(0x3151, new int[] { 0x502A }, 0xFF01, -1, out foundPid);
                if (boot != null) break;
            }
        }
        if (boot == null) { Console.WriteLine("[ERROR] Bootloader timeout."); return 3; }

        Console.WriteLine("[OK] Keyboard found in BOOTLOADER mode (3151:502a)!");
        using (boot) {
            Thread.Sleep(300);
            byte[] start = new byte[64];
            start[0] = 0xBA; start[1] = 0xC0;
            start[2] = (byte)(cc & 0xFF); start[3] = (byte)((cc >> 8) & 0xFF);
            start[4] = (byte)(slcLen & 0xFF); start[5] = (byte)((slcLen >> 8) & 0xFF); start[6] = (byte)((slcLen >> 16) & 0xFF);
            if (!SendRaw(boot, start)) { Console.WriteLine("[ERROR] FW_TRANSFER_START failed."); return 4; }
            Console.WriteLine(string.Format("[FLASHING] Sending {0} chunks...", cc));
            Thread.Sleep(50);
            for (int i = 0; i < cc; i++) {
                if (!SendRaw(boot, chunks[i])) { Console.WriteLine("[ERROR] Chunk " + (i + 1) + " failed."); return 5; }
                if ((i + 1) % 350 == 0 || (i + 1) == cc) {
                    Console.WriteLine(string.Format("  progress: {0}/{1} ({2}%)", i + 1, cc, (i + 1) * 100 / cc));
                }
                Thread.Sleep(2);
            }
            Thread.Sleep(50);
            byte[] comp = new byte[64];
            comp[0] = 0xBA; comp[1] = 0xC2;
            comp[2] = (byte)(cc & 0xFF); comp[3] = (byte)((cc >> 8) & 0xFF);
            comp[4] = (byte)(cks & 0xFF); comp[5] = (byte)((cks >> 8) & 0xFF); comp[6] = (byte)((cks >> 16) & 0xFF);
            SendRaw(boot, comp);
            Thread.Sleep(80);
            byte[] ack = RecvRaw(boot);
            if (ack != null) Console.WriteLine("[FLASHING] Bootloader ACK: " + BitConverter.ToString(ack, 0, 8).Replace("-", ""));
        }

        Console.WriteLine("Waiting for keyboard to reboot in normal mode (3151:5030)...");
        SafeFileHandle norm2 = null;
        for (int t = 0; t < 40; t++) {
            Thread.Sleep(400);
            norm2 = OpenHid(0x3151, KEYBOARD_PIDS, 0xFFFF, 2, out foundPid);
            if (norm2 != null) break;
        }
        if (norm2 == null) { Console.WriteLine("[WARN] Normal mode timeout; check USB cable."); return 6; }
        using (norm2) {
            Console.WriteLine(string.Format("[SUCCESS] Keyboard rebooted in normal mode (3151:{0:x4})!", foundPid));
            if (doReset) {
                Thread.Sleep(800);
                Console.WriteLine("Sending SET_RESET (0x01) to initialize clean 82-key layout...");
                XferBit7(norm2, 1500, 0x01);
            }
            Thread.Sleep(600);
            byte[] opt = XferBit7(norm2, 50, 0x89);
            if (opt != null) {
                string mode = (opt[1] == 1) ? "Mac" : "Windows";
                Console.WriteLine("  GET_KBOPTION (0x89): " + BitConverter.ToString(opt, 0, 8).Replace("-", "") + " (current mode: " + mode + ")");
            }
        }
        Console.WriteLine("Done!");
        return 0;
    }
}
"@

Add-Type -TypeDefinition $code -Language CSharp

if ([string]::IsNullOrWhiteSpace($FirmwarePath)) {
    $scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
    $candidates = @(
        (Join-Path $scriptDir "fw_2949_x82_v10.bin"),
        (Join-Path $scriptDir "firmware\fw_2949_x82_v10.bin"),
        (Join-Path $scriptDir "..\..\firmware\fw_2949_x82_v10.bin"),
        (Join-Path (Get-Location).Path "firmware\fw_2949_x82_v10.bin")
    )
    foreach ($c in $candidates) {
        if (Test-Path $c) { $FirmwarePath = (Resolve-Path $c).Path; break }
    }
    if ([string]::IsNullOrWhiteSpace($FirmwarePath)) {
        $FirmwarePath = $candidates[2]
    }
}

exit ([X82ProHeWinFlasherV10]::Flash($FirmwarePath, $Reset.IsPresent))
