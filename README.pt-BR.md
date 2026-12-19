# Attack Shark X82 PRO HE — Firmware Customizado Tri-Mode (v10)

🌐 [English](README.md) | **Português (BR)** | [Español](README.es.md)

Firmware customizado **Tri-Mode v10** para recuperar e utilizar o teclado magnético **Attack Shark X82 PRO HE** (75%, 82 teclas, MCU `AT32F405` + rádio `PAN1080`), portado a partir da plataforma RongYuan (`2949`) com mapeamento completo de hardware para a placa do X82 PRO HE.

> **Aviso / Disclaimer:**
> - **Somente para o Attack Shark X82 PRO HE (Tri-Mode, MCU `AT32F405`)** — **NÃO** use este firmware no X82 HE (somente cabo), X68 HE ou outras revisões de placa/MCU.
> - **Projeto independente:** este repositório é um projeto comunitário **sem qualquer vínculo, afiliação ou endosso** da Attack Shark, MonsGeek ou RongYuan.
> - Use por sua conta e risco. Embora o firmware inclua um combo permanente de entrada em bootloader (`BT + Mac + USB`), gravar firmware em hardware sempre envolve riscos. **NUNCA clique em "Atualizar Firmware / Firmware Update"** dentro do driver da MonsGeek, pois isso gravará o firmware de outro modelo por cima deste.

---

## O que funciona na v10

- **82/82 teclas** no layout ANSI US exato (incluindo `Ins`, coluna 0 e coluna 5 corrigidas no ADC1).
- **Tri-Mode completo:**
  - **USB** (até 8000 Hz)
  - **2.4 GHz** (compatível com o dongle original do Attack Shark X82 PRO HE — até 8000 Hz)
  - **Bluetooth** (`Fn + E` = BT1, `Fn + R` = BT2, `Fn + T` = BT3; segure 3s para parear)
- **Chaves físicas nativas:**
  - Chave de 3 posições **BT / USB / 2.4G** (`PA11` / `PA12`)
  - Chave **Win / Mac** (`PC10`)
- **86 LEDs RGB** (teclas + barra/indicadores alinhados + indicador inteligente de modo OS).
- **Correção da v10:** removido o filtro de variação do canal ADC `PA0` no modo sem fio (que no X82 PRO HE compartilha coluna com a tecla `C` e derrubava combinações como `Command + C` / `Win + Alt+Tab` em BT e 2.4G).
- **Resgate permanente de bootloader:** se algo der errado no futuro, coloque as chaves em **BT + Mac** simultaneamente e conecte o cabo USB para forçar entrada imediata em modo bootloader (`3151:502A`).

---

## Estrutura do repositório

```text
x82prohe-custom-firmware/
├── README.md                      # Documentação em inglês
├── README.pt-BR.md                # Documentação em português (BR)
├── README.es.md                   # Documentação em espanhol
├── LICENSE                        # Licença MIT (instaladores e docs)
├── firmware/
│   └── fw_2949_x82_v10.bin        # Firmware Tri-Mode v10 (156.320 bytes)
└── installers/
    ├── macos/
    │   └── flash_macos.py         # Instalador nativo macOS (Python 3 + IOKit, zero dependências)
    └── windows/
        └── flash_windows.ps1      # Instalador nativo Windows (PowerShell + Win32 HID, zero dependências)
```

### Integridade do binário

- **Arquivo:** `firmware/fw_2949_x82_v10.bin`
- **Tamanho:** `156.320` bytes
- **SHA-256:** `bc23dcd0f66f41b59c2f76c4408506cf7f20ca62e0b75649cac8ec73578cdffd`

---

## Como instalar

Antes de começar:
1. Feche qualquer driver/software de teclado aberto (Attack Shark, MonsGeek, Akko, etc.).
2. Coloque a chave do teclado em **USB** (ou conecte já em modo bootloader `3151:502A` se estiver brickado) e conecte o cabo USB diretamente no computador.

### macOS (Apple Silicon & Intel)

**Primeira instalação** (vindo de firmware original, brickado ou outro firmware — reseta a EEPROM para o mapa de 82 teclas):
```bash
python3 installers/macos/flash_macos.py --reset
```

**Atualização** (se já está usando a `v9` e quer manter calibração e configurações):
```bash
python3 installers/macos/flash_macos.py
```

### Windows 10 / 11

Abra o **PowerShell** na pasta do projeto:

**Primeira instalação** (vindo de firmware original ou brickado):
```powershell
powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1 -Reset
```

**Atualização** (mantendo calibração e configurações da `v9`):
```powershell
powershell -ExecutionPolicy Bypass -File .\installers\windows\flash_windows.ps1
```

---

## Pós-instalação (Calibração & Configuração)

> **Nota:** Por enquanto — enquanto um configurador dedicado ainda está nos planos — toda a calibração magnética, remapeamento de teclas, macros, RGB e tempo de suspensão podem ser configurados pelo **driver web da MonsGeek** (funciona no macOS Apple Silicon/Intel e no Windows, sem precisar instalar nada).

Na **primeira instalação**, calibre os switches magnéticos para garantir atuação precisa:

1. Com o teclado conectado via **USB**, abra o driver web da MonsGeek no Chrome/Edge: `https://web.monsgeek.com` (ou `https://app.monsgeek.com`) — o teclado será reconhecido como *M1 V5 TMR*.
2. Vá na aba de **Calibração Magnética**, clique em **Iniciar Calibração**, pressione **todas as 82 teclas até o fundo** uma por uma e clique em **Concluir**.
3. Ajuste recomendado de atuação inicial: **Press `2.00 mm`**, **Release `1.50 mm`**, Rapid Trigger e FalseTouch desativados (depois personalize como preferir).
4. **NUNCA clique em "Atualizar Firmware"** dentro do painel da MonsGeek!

---

## Atalhos úteis

- **Parear Bluetooth:** vire a chave para **BT** e segure `Fn + E` (BT1), `Fn + R` (BT2) ou `Fn + T` (BT3) por ~3 segundos até o LED piscar rápido.
- **Reconectar 2.4 GHz (após tirar/colocar o dongle):** toque rápido em `Fn + Y` (ou alterne a chave de modo).
- **Forçar Bootloader (resgate):** desligue o cabo USB → coloque as chaves em **BT** e **Mac** ao mesmo tempo → conecte o cabo USB.

---

## Licença e Isenção de Afiliação

- Os scripts instaladores (`installers/`) e a documentação deste repositório são distribuídos sob a **Licença MIT** (veja [LICENSE](LICENSE)).
- Este é um projeto comunitário **100% independente**, sem qualquer afiliação, patrocínio ou vínculo oficial com **Attack Shark**, **MonsGeek** ou **RongYuan**. Todas as marcas registradas e nomes de produtos pertencem aos seus respectivos proprietários.
