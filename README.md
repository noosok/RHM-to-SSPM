# RHM to SSPM

A small Windows app that converts Rhythia `.rhm` maps to `.sspm` v2.

Drop a `.rhm` file or click **Choose file**, then click **Save .sspm**.
Everything runs locally. No account or internet connection is needed.

The converter includes notes, audio and cover art. Quantum positions use SSPM float32 encoding. The "requires mods" flag stays off, matching ordinary SSQE exports and allowing legacy SoundSpacePlus to load the map. Files up to 200 MB are supported. A map without audio will not play in the legacy client.

## Run from source

Install Python 3.10+ for Windows with Tkinter, then run:

```powershell
python -m pip install -r requirements.txt
python src/rhm-to-sspm.py
```

## Build the Windows app

```powershell
python -m PyInstaller --onefile --windowed --name "RHM to SSPM" --icon src/assets/app.ico --add-data "src/assets;assets" --collect-all tkinterdnd2 --distpath outputs src/rhm-to-sspm.py
```

The executable is written to `outputs/RHM to SSPM.exe`.

## Build on GitHub

The **Build Windows app** workflow builds the executable after a push, and can also be started manually in the Actions tab. Download the `RHM-to-SSPM-Windows` artifact from the finished run and unzip it.

The repository contains source code and the application icon; generated executables and private map/audio files are excluded.
