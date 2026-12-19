# Attack Shark X82 PRO HE — Custom Tri-Mode Recovery Firmware (v10)

🌐 **English** | [Português (BR)](README.pt-BR.md) | [Español](README.es.md)

Custom **Tri-Mode v10** recovery firmware for the **Attack Shark X82 PRO HE** (75%, 82-key Hall Effect magnetic keyboard, `AT32F405` MCU + `PAN1080` wireless chip), ported from the RongYuan (`2949`) platform with full hardware remapping for the X82 PRO HE PCB.

> **Warning / Disclaimer:**
> - **For Attack Shark X82 PRO HE (Tri-Mode, `AT32F405` MCU) ONLY** — do **NOT** flash this on the wired-only X82 HE, X68 HE, or other PCB/MCU revisions.
> - **Independent community project:** this repository has **no affiliation, endorsement, or official link** with Attack Shark, MonsGeek, or RongYuan.
> - Use at your own risk. While this firmware includes a permanent bootloader rescue combo (`BT + Mac + USB`), flashing hardware firmware always carries risk. **NEVER click "Update Firmware / Firmware Update"** inside the MonsGeek driver, or it will overwrite this firmware with another keyboard's firmware.

---

## Features (v10)

- **82/82 keys** in exact ANSI US layout (including `Ins`, with ADC1 column 0 & column 5 fixes).
- **Full Tri-Mode connectivity:**
  - **USB wired** (up to 8000 Hz)
  - **2.4 GHz wireless** (compatible with the original Attack Shark X82 PRO HE dongle — up to 8000 Hz)
  - **Bluetooth** (`Fn + E` = BT1, `Fn + R` = BT2, `Fn + T` = BT3; hold 3s to pair)
- **Native physical switches:**
  - 3-way **BT / USB / 2.4G** switch (`PA11` / `PA12`)
  - **Win / Mac** switch (`PC10`)
- **86 RGB LEDs** (per-key + aligned indicators + smart OS-mode indicator LED).
- **v10 wireless fix:** removed the `PA0` ADC delta keypress-drop filter in wireless mode (on the X82 PRO HE, `PA0` shares column 4 with the `C` key, causing combos like `Command + C` / `Win + Alt+Tab` to drop in BT and 2.4G).
- **Permanent bootloader rescue combo:** if anything ever goes wrong, set both switches to **BT + Mac** simultaneously and plug in the USB cable to force bootloader mode (`3151:502A`).

---

## Repository Structure

```text
x82prohe-custom-firmware/
├── README.md                      # English documentation
├── README.pt-BR.md                # Portuguese (BR) documentation
├── README.es.md                   # Spanish documentation
├── LICENSE                        # MIT License (installers & docs)
├── firmware/
│   └── fw_2949_x82_v10.bin        # Tri-Mode v10 firmware (156,320 bytes)
└── installers/
    ├── macos/
    │   └── flash_macos.py         # Native macOS flasher (Python 3 + IOKit, zero dependencies)
    └── windows/
        └── flash_windows.ps1      # Native Windows flasher (PowerShell + Win32 HID, zero dependencies)
```

### Binary Integrity

- **File:** `firmware/fw_2949_x82_v10.bin`
- **Size:** `156,320` bytes
- **SHA-256:** `bc23dcd0f66f41b59c2f76c4408506cf7f20ca62e0b75649cac8ec73578cdffd`

---

## Installation

Before starting:
1. Close any running keyboard software/drivers (Attack Shark, MonsGeek, Akko, etc.).
2. Set the keyboard switch to **USB** (or connect it already in bootloader mode `3151:502A` if bricked) and plug the USB cable directly into your computer.

### macOS (Apple Silicon & Intel)

**First-time install** (coming from stock, bricked, or another firmware — resets EEPROM to the clean 82-key layout):
```bash
python3 installers/macos/flash_macos.py --reset
```

**Update** (if already running `v9` and you want to keep your calibration and settings):
```bash
python3 installers/macos/flash_macos.py
```

### Windows 10 / 11

Open **PowerShell** inside the repository folder:

**First-time install** (coming from stock or bricked firmware):
```powershell
powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1 -Reset
```

**Update** (preserving `v9` calibration and settings):
```powershell
powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1
```

---

## Post-Install (Calibration & Configuration)

> **Note:** For now — while a dedicated configurator is still planned — all magnetic switch calibration, key remapping, macros, RGB lighting, and wireless sleep timers can be configured using the **MonsGeek web driver** (works on macOS Apple Silicon/Intel and Windows with no installation required).

On **first-time installation**, calibrate the magnetic switches for accurate actuation:

1. With the keyboard connected via **USB**, open the MonsGeek web driver in Chrome/Edge: `https://web.monsgeek.com` (or `https://app.monsgeek.com`) — it will be detected as *M1 V5 TMR*.
2. Go to **Magnetic Calibration**, click **Start Calibration**, press **all 82 keys all the way down** one by one, and click **Finish**.
3. Recommended initial actuation settings: **Press `2.00 mm`**, **Release `1.50 mm`**, Rapid Trigger and FalseTouch OFF (customize afterwards to your preference).
4. **NEVER click "Update Firmware"** inside the MonsGeek web driver!

---

## Useful Shortcuts

- **Pair Bluetooth:** flip the switch to **BT** and hold `Fn + E` (BT1), `Fn + R` (BT2), or `Fn + T` (BT3) for ~3 seconds until the LED blinks rapidly.
- **Reconnect 2.4 GHz (after replugging the dongle):** short press `Fn + Y` (or toggle the mode switch).
- **Force Bootloader (rescue):** unplug USB → set both switches to **BT** and **Mac** at the same time → plug in the USB cable.

---

## License & Disclaimer

- The installer scripts (`installers/`) and documentation in this repository are licensed under the **MIT License** (see [LICENSE](LICENSE)).
- This is a **100% independent** community project with no affiliation, sponsorship, or official relationship with **Attack Shark**, **MonsGeek**, or **RongYuan**. All trademarks and product names belong to their respective owners.
