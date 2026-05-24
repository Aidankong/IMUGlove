# Local Toolchain Status

Checked on 2026-05-24 in `D:\CodexProject\BNO085carrier`.

## Available

- Python: `C:\Python314\python.exe`
- Python: `C:\Users\Aidan\AppData\Local\Programs\Python\Python313\python.exe`
- Winget: `C:\Users\Aidan\AppData\Local\Microsoft\WindowsApps\winget.exe`

## Not Found

- `arduino-cli`
- `kicad-cli`

## Impact

- Python protocol and logging tests can run locally.
- Firmware compile must be run later after Arduino CLI or Arduino IDE with
  STM32duino core is installed.
- KiCad ERC/DRC and fabrication export must be run later in KiCad GUI or after
  installing `kicad-cli`.
