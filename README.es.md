# Attack Shark X82 PRO HE — Firmware Personalizado Tri-Mode (v10)

🌐 [English](README.md) | [Português (BR)](README.pt-BR.md) | **Español**

Firmware personalizado **Tri-Mode v10** de recuperación para el teclado magnético **Attack Shark X82 PRO HE** (75%, 82 teclas Hall Effect, MCU `AT32F405` + chip inalámbrico `PAN1080`), portado desde la plataforma RongYuan (`2949`) con mapeo completo de hardware para la PCB del X82 PRO HE.

> **Aviso / Descargo de responsabilidad:**
> - **Solo para el Attack Shark X82 PRO HE (Tri-Mode, MCU `AT32F405`)** — **NO** instales este firmware en el X82 HE (solo cable), X68 HE ni en otras revisiones de placa/MCU.
> - **Proyecto comunitario independiente:** este repositorio **no tiene ninguna afiliación, patrocinio ni vínculo oficial** con Attack Shark, MonsGeek ni RongYuan.
> - Úsalo bajo tu propia responsabilidad. Aunque este firmware incluye un combo permanente de rescate para entrar en modo bootloader (`BT + Mac + USB`), flashear firmware en hardware siempre conlleva riesgos. **NUNCA hagas clic en "Actualizar Firmware / Firmware Update"** dentro del driver de MonsGeek, ya que sobrescribiría este firmware con el de otro modelo.

---

## Características (v10)

- **82/82 teclas** en distribución ANSI US exacta (incluyendo `Ins`, con correcciones de columna 0 y columna 5 en el ADC1).
- **Conectividad Tri-Mode completa:**
  - **USB por cable** (hasta 8000 Hz)
  - **Inalámbrico 2.4 GHz** (compatible con el dongle original del Attack Shark X82 PRO HE — hasta 8000 Hz)
  - **Bluetooth** (`Fn + E` = BT1, `Fn + R` = BT2, `Fn + T` = BT3; mantén 3s para emparejar)
- **Interruptores físicos nativos:**
  - Interruptor de 3 posiciones **BT / USB / 2.4G** (`PA11` / `PA12`)
  - Interruptor **Win / Mac** (`PC10`)
- **86 LEDs RGB** (por tecla + indicadores alineados + LED indicador inteligente de modo OS).
- **Corrección de la v10:** eliminado el filtro de variación del canal ADC `PA0` en modo inalámbrico (en el X82 PRO HE, `PA0` comparte la columna 4 con la tecla `C`, haciendo que combinaciones como `Command + C` o `Win + Alt+Tab` fallaran en BT y 2.4G).
- **Combo permanente de rescate de bootloader:** si alguna vez ocurre un problema, coloca ambos interruptores en **BT + Mac** al mismo tiempo y conecta el cable USB para forzar el modo bootloader (`3151:502A`).

---

## Estructura del repositorio

```text
x82prohe-custom-firmware/
├── README.md                      # Documentación en inglés
├── README.pt-BR.md                # Documentación en portugués (BR)
├── README.es.md                   # Documentación en español
├── LICENSE                        # Licencia MIT (instaladores y docs)
├── firmware/
│   └── fw_2949_x82_v10.bin        # Firmware Tri-Mode v10 (156.320 bytes)
└── installers/
    ├── macos/
    │   └── flash_macos.py         # Instalador nativo macOS (Python 3 + IOKit, sin dependencias)
    └── windows/
        └── flash_windows.ps1      # Instalador nativo Windows (PowerShell + Win32 HID, sin dependencias)
```

### Integridad del binario

- **Archivo:** `firmware/fw_2949_x82_v10.bin`
- **Tamaño:** `156.320` bytes
- **SHA-256:** `bc23dcd0f66f41b59c2f76c4408506cf7f20ca62e0b75649cac8ec73578cdffd`

---

## Instalación

Antes de empezar:
1. Cierra cualquier software/driver de teclado abierto (Attack Shark, MonsGeek, Akko, etc.).
2. Coloca el interruptor del teclado en **USB** (o conéctalo ya en modo bootloader `3151:502A` si está brickeado) y conecta el cable USB directamente a tu computadora.

### macOS (Apple Silicon e Intel)

**Primera instalación** (viniendo de firmware original, brickeado u otro firmware — reinicia la EEPROM al mapa limpio de 82 teclas):
```bash
python3 installers/macos/flash_macos.py --reset
```

**Actualización** (si ya usas la `v9` y quieres conservar tu calibración y ajustes):
```bash
python3 installers/macos/flash_macos.py
```

### Windows 10 / 11

Abre **PowerShell** dentro de la carpeta del repositorio:

**Primera instalación** (viniendo de firmware original o brickeado):
```powershell
powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1 -Reset
```

**Actualización** (conservando calibración y ajustes de la `v9`):
```powershell
powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1
```

---

## Post-instalación (Calibración y Configuración)

> **Nota:** Por ahora — mientras un configurador dedicado sigue en los planes — toda la calibración magnética, remapeo de teclas, macros, iluminación RGB y tiempos de suspensión inalámbrica se pueden ajustar desde el **driver web de MonsGeek** (funciona en macOS Apple Silicon/Intel y Windows sin instalar nada).

En la **primera instalación**, calibra los switches magnéticos para obtener una actuación precisa:

1. Con el teclado conectado por **USB**, abre el driver web de MonsGeek en Chrome/Edge: `https://web.monsgeek.com` (o `https://app.monsgeek.com`) — se detectará como *M1 V5 TMR*.
2. Ve a **Calibración Magnética**, haz clic en **Iniciar Calibración**, presiona **todas las 82 teclas hasta el fondo** una por una y haz clic en **Finalizar**.
3. Ajuste inicial recomendado: **Press `2.00 mm`**, **Release `1.50 mm`**, Rapid Trigger y FalseTouch desactivados (después personalízalo a tu gusto).
4. **¡NUNCA hagas clic en "Actualizar Firmware"** dentro del panel web de MonsGeek!

---

## Atajos útiles

- **Emparejar Bluetooth:** cambia el interruptor a **BT** y mantén pulsado `Fn + E` (BT1), `Fn + R` (BT2) o `Fn + T` (BT3) durante ~3 segundos hasta que el LED parpadee rápido.
- **Reconectar 2.4 GHz (al desconectar/conectar el dongle):** toque corto en `Fn + Y` (o cambia el interruptor de modo).
- **Forzar Bootloader (rescate):** desconecta el cable USB → coloca ambos interruptores en **BT** y **Mac** a la vez → conecta el cable USB.

---

## Licencia y Descargo de Responsabilidad

- Los scripts instaladores (`installers/`) y la documentación de este repositorio se distribuyen bajo la **Licencia MIT** (ver [LICENSE](LICENSE)).
- Este es un proyecto comunitario **100% independiente**, sin ninguna afiliación, patrocinio ni relación oficial con **Attack Shark**, **MonsGeek** ni **RongYuan**. Todas las marcas registradas y nombres de productos pertenecen a sus respectivos propietarios.
