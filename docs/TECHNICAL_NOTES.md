# Technical Notes — Attack Shark X82 PRO HE (`AT32F405` + `PAN1080`)

This document captures the hardware reverse-engineering findings, memory/patch map for the **Tri-Mode v10** firmware (`fw_2949_x82_v10.bin`), and HID protocol details for developers who want to audit the patches, build from source, or create an open-source configurator.

---

## 1. Hardware Architecture

| Subsystem | Details |
|---|---|
| **Main MCU** | Artery **AT32F405** (ARM Cortex-M4F, 144 KB application flash region `0x08005000..0x08028000`, SRAM `0x20000000..0x20018000`) |
| **Wireless SoC** | **PAN1080** (2.4 GHz + Bluetooth 5.x, connected over **SPI3**) |
| **Layout** | 75% ANSI US, **82 magnetic Hall Effect keys** (6 rows × 15 columns) |
| **Bootloader** | RongYuan HID DFU bootloader (`0x08000000..0x08004FFF`), USB `VID:PID = 3151:502A`, UsagePage `0xFF01` |
| **Application USB ID** | `3151:5030` (inherited from `2949` platform), vendor config interface UsagePage `0xFFFF`, Usage `0x02` |
| **2.4 GHz Dongle** | Original Attack Shark 2.4G dongle (`3151:5026`), natively compatible with `2949`'s `PAN1080` SPI3 protocol |

### Pinout & Matrix Map

- **15 ADC1 Columns (`DMA1 Ch5`, 15 channels, 7.5-cycle sample time):**
  - Rank 1–4: `PC0` (ch10), `PC1` (ch11), `PC2` (ch12), `PC3` (ch13)
  - Rank 5–12: `PA0` (ch0) .. `PA7` (ch7)
  - Rank 13–14: `PC4` (ch14), `PC5` (ch15)
  - Rank 15: `PB0` (ch8)
- **6 One-Hot Row Select Pins:**
  - Rows 0–3: `PC6`, `PC7`, `PC8`, `PC9`
  - Rows 4–5: `PA8`, `PA9`
- **Physical Mode Switches & Sense Pins:**
  - `PA11` + `PA12`: 3-way **BT / USB / 2.4G** slide switch (active-low pull-up)
  - `PC10`: **Win / Mac** slide switch (`0 = Windows`, `1 = Mac`)
  - `PC13`: **USB VBUS** detect (`0 = USB connected`, `1 = unplugged / battery`)
- **RGB LED Chain:**
  - Driven via **SPI2** (`PA10`), **86 addressable LEDs** (`0x56`) total:
    - Keys + status/side LEDs
    - `0x21..0x25`: BT1 (`E`), BT2 (`R`), BT3 (`T`), 2.4G (`Y`), USB (`U`)
    - `0x53`: CapsLock white indicator
    - `0x54`: Smart OS-mismatch indicator (between Backspace & Home)
    - `0x55`: WinLock white indicator

---

## 2. Firmware Patch Map (`2949` → `fw_2949_x82_v10.bin`)

Base image: RongYuan / MonsGeek M1 V5 TMR (`2949`, loaded at `0x08004000`, bootloader signature `AT32F405 8KMKB` at file offset `0x5000`, vector table at `0x5200`).

> All file offsets below are relative to the start of the `.bin` image (`flash_addr = 0x08004000 + file_offset`).

### Core Hardware Adaptation (v8)

1. **82nd Key (`Ins`):**
   - `0x23D4E`: set `c14r0` Layer 0 keycode to `0x49` (`HID Insert`).
2. **ADC1 Timing & Clock:**
   - `0x140E6`: set ADC clock divider to `0x01` (matches `2782`).
   - `0x1410C..0x141B4` (step `+12`, 15 channels): sample time `0x01 → 0x02` (7.5 cycles).
3. **One-Hot Row Selector (`select_row`):**
   - `0x132C4`: replaced original row multiplexer with direct one-hot drive of `PC6..PC9` (rows 0–3) and `PA8..PA9` (rows 4–5) plus a short analog settle loop (`0xC0` iterations).
4. **Physical Switches (`PC10` Win/Mac & `PA11/PA12` 3-way):**
   - `0x16A78`, `0x16A82`, `0x16ADD`: rewired Win/Mac polling handler to `GPIOC` (`0x40020800`), bit 10 (`PC10`), `0 = Win`, `1 = Mac`.
   - `0x18B7E`: skipped legacy boot-time `PA11` Win/Mac read (`b 0x18B8A`).
   - Appended stub handles 3-way `PA11/PA12` live mode switching (`BT / USB / 2.4G`) cleanly.
5. **86-LED Chain & Relocated SPI2 DMA Buffers:**
   - `0x07010`: expanded max LED index `0x52 → 0x56` (86 LEDs).
   - `0x08644, 0x08650, 0x09DB2, 0x150E6, 0x1685E, 0x1687C, 0x17C48, 0x17C54`: expanded SPI2 DMA transfer length `0x07B0 → 0x0810` (`86 × 24` bytes).
   - Relocated SPI2 DMA buffers from `0x200006F8` / `0x20000EA8` to unused high SRAM `0x20013000` / `0x20013900` to prevent SRAM overflow.
   - `0x2597C`: remapped wireless indicator LEDs to `0x21, 0x22, 0x23, 0xFF, 0xFF, 0x24, 0x25`.
   - `0x18D04/0x18D3C` (`CapsLock = 0x53`) & `0x18D5A/0x18D92` (`WinLock = 0x55`).
6. **Appended Code Stubs (`0x26074+`, SRAM scratch `0x20012800`):**
   - **Bootloader Rescue Hatch (`0x26074`, hooked at `0x16724`):** at power-on, if `PC13 == 0` (USB plugged) **AND** `PA11 == 0` (switch on `BT`) **AND** `PC10 == 1` (switch on `Mac`), jumps directly to the `3151:502A` DFU bootloader.
   - **USB OS Fingerprinting (`0x19B8E` hook):** sniffs USB descriptor requests to detect host OS (`Win` vs `Mac`) and lights the smart OS-mismatch LED (`0x54`) when the physical `PC10` switch disagrees with the connected USB host.

### Column 0 & Column 5 ADC Fix (v9)

- In the stock `2949` ADC1 initialization loop, the compiler reused `r3` (the sample-time register, which we changed from `1` to `2`!) as an alias for constant `#1` in two channel setups:
  - `0x1410E` (`0x0801810E`): `1A 46` (`mov r2, r3` — accidentally set Col 0 `PC0` to rank 2!) → **`01 22`** (`movs r2, #1`)
  - `0x1414C` (`0x0801814C`): `19 46` (`mov r1, r3` — accidentally set Col 5 `PA1` to ch 2!) → **`01 21`** (`movs r1, #1`)

### Wireless Keypress-Drop Fix (v10)

- **Root cause (`0x11FC8..0x11FF8` / flash `0x08015FC8..0x08015FF8`):**
  - Inside `key_event_handler` (`0x08015F84`), the MonsGeek `2949` firmware reads `DMA[row=5][col=4]` (`*(uint16_t*)(0x20008658 + 0xadc)` = `PA0` during Row 5), which on the M1 V5 TMR PCB is wired to a battery voltage divider.
  - Whenever `abs(live - avg) > 25` (`0x19`) on a keypress (`pressed != 0`) while in wireless mode (`mode != 6`, i.e., **both BT and 2.4G** — even when powered via USB!), `2949` silently drops the keypress and resets the averaging timer.
  - On the **X82 PRO HE**, `col 4` (`PA0`) is the ADC column of `F4 / 4 / R / F / C` (with **`C`** on Row 4, scanned immediately before Row 5!) and `row 5, col 4` is not the MonsGeek VBAT divider — causing combinations like `Command + C` (macOS) and `Win + Alt+Tab` (Windows) to drop intermittently in BT and 2.4G while working 100% in USB.
- **Patch (2 bytes):**
  - `0x11FF8` (`0x08015FF8`): `E1 D1` (`bne 0x08015fbe`) → **`00 BF`** (`nop`)

---

## 3. HID Protocols (DFU & Configuration)

### HID DFU Bootloader (`3151:502A`, UsagePage `0xFF01`)
All packets are 64-byte HID Feature Reports (Report ID `0`).
1. **Enter Bootloader from Normal Mode (`3151:5030`, UsagePage `0xFFFF`, Usage `2`):**
   - Send Bit7 frame: `C5 3A` (wait ~100 ms)
   - Send Bit7 frame: `7F 55 AA 55 AA`
2. **Start Transfer (`3151:502A`):**
   - `BA C0 <chunks_lo> <chunks_hi> <size_b0> <size_b1> <size_b2> 00...`
   - Slice starts at image offset `0x5000`; last chunk is padded with `0xFF`.
3. **Data Chunks:**
   - Send each 64-byte slice chunk as a Feature Report (`~2 ms` pacing).
4. **Complete & Verify:**
   - `BA C2 <chunks_lo> <chunks_hi> <cks_b0> <cks_b1> <cks_b2> 00...`
   - `cks` is the 24-bit unsigned sum of all bytes across all sent 64-byte chunks (`sum & 0xFFFFFF`).
   - Read Feature Report ACK: `AB C2 ... 55 <cks_le24>` confirms valid flash and triggers reboot.

### Vendor Config Protocol (`3151:5030`, UsagePage `0xFFFF`, Usage `2`)
Commands use 64-byte Feature Reports with a **Bit7** checksum at byte 7:
```text
frame[7] = (0xFF - (sum(frame[0..6]) & 0xFF)) & 0xFF
```
Useful commands:
- `0x01`: `SET_RESET` — resets EEPROM keymap/settings to firmware defaults.
- `0x89`: `GET_KBOPTION` — returns current OS mode in `resp[1]` (`0 = Windows`, `1 = Mac`).
- Full RongYuan / MonsGeek V4 protocol (keymap, magnetic actuation, Rapid Trigger, calibration, RGB, sleep timers) is compatible with `https://web.monsgeek.com`.
