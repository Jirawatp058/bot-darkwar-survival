# Darkwar Zombie Auto-Bot

A Python-based automation bot for **DarkWar Survival** with a desktop GUI Launcher, live countdown timer, one-click `git pull` auto-updater, and a standalone **Offline Portable Windows Installer (`.exe`)**.

---

## Features

- **GUI Launcher (`launcher.py`)**:
  - Set the target number of attacks, troop-return wait duration (in seconds), and desired zombie level (`Lv. 1–35`) directly from the UI.
  - Real-time color-coded log viewer with **Start / Stop** controls.
  - Compact **live countdown timer & progress bar** (fixed below the log) while waiting for troops to return.
  - One-click **Update (Git Pull)** from branch `map/ss7`, including automatic `pip install -r requirements.txt` when dependencies change.
  - Quick shortcut button to open the `images/` folder.
- **Offline Portable Windows Installer (`DarkwarBot-Setup.exe`)**:
  - Bundles **Portable Python 3.11** (with all required packages pre-installed), **Portable MinGit**, the Git repository, and a custom app icon (`images/app.ico`).
  - Target PCs do **not** need Python or Git pre-installed.
  - Installs per-user under `%LOCALAPPDATA%\DarkwarZombieBot` (no Admin rights required, so `git pull` and `pip install` work cleanly).
- **Automated Bot Routine (`darkwar-zombie.py`)**:
  - **Window Management**: Automatically focuses and locks the `DarkWar` window to a fixed size/position (`0, 0, 850x950`).
  - **Auto-Attack & Smart Level Selection**: Searches zombies on the world map, drags the level slider and reads `Lv.XX` via **RapidOCR** + fine-tunes with `[+]`/`[-]` buttons before searching, then checks power indicators (`good_enermy.png`, `same_enermy.png`, `warning_enermy.png`) and dispatches rallies.
  - **Safety Stop**: Automatically stops if `frank.png` is detected.
  - **Auto-Recovery**: Recovers from pop-ups/menus using back/world buttons and OpenCV HSV safe-ground detection.
  - **Auto-Energy Replenishment**: Uses 20-energy items automatically when prompted.

---

## Project Structure

```text
bot-darkwar-survival/
├── darkwar-zombie.py         # Core zombie auto-attack bot script
├── launcher.py               # Tkinter GUI launcher with Git Pull updater & live countdown
├── requirements.txt          # Python dependencies
├── images/                   # UI template screenshots (.png) and app icon (app.ico)
└── installer/
    ├── LauncherStub.cs       # Native Windows .exe stub launching runtime\python\pythonw.exe
    ├── DarkwarBot.iss        # Inno Setup 6 installer script
    ├── build_installer.ps1   # Automated Offline Portable Bundle + .exe builder
    └── build.bat             # Double-click wrapper for build_installer.ps1
```

---

## Usage

### Option 1: Windows Installer (Recommended for End Users)

1. Run `DarkwarBot-Setup.exe` and complete the installation (installs to `%LOCALAPPDATA%\DarkwarZombieBot` and creates a Desktop shortcut).
2. Open the **DarkWar** game window.
3. Launch **Darkwar Zombie Auto-Bot** from the Desktop or Start Menu.
4. Set:
   - **จำนวนครั้งที่ต้องการส่งทัพ** (Number of attacks, default `10`)
   - **พักรอทัพกลับมา** (Troop-return wait time in seconds, default `130`)
   - **เลือกเลเวลซอมบี้ก่อนค้นหา (Lv.)** (Optional target zombie level `1–35`, dragged and verified via OCR)
5. Click **เริ่มบอท** to start, or **อัปเดตโค้ด (Git Pull)** to pull the latest code from GitHub (`map/ss7`).

> **Emergency Stop**: Click **หยุดบอท** in the launcher or move your mouse cursor to the top-left corner of the screen (PyAutoGUI failsafe).

---

### Option 2: Run from Source (Python 3.11+)

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the GUI Launcher:
   ```bash
   python launcher.py
   ```
   Or run the bot script directly via CLI:
   ```bash
   python darkwar-zombie.py
   ```
   *(In CLI mode, you have 5 seconds to bring the game window into view. You can optionally set `RETURN_WAIT_SECONDS` in the environment to override the default `100`-second wait time.)*

---

## Building the Offline Portable Installer (`.exe`)

To build a self-contained `dist\DarkwarBot-Setup.exe` on Windows:

1. Install **Inno Setup 6**:
   ```powershell
   winget install JRSoftware.InnoSetup
   ```
2. Commit and push your latest changes to branch `map/ss7`.
3. Run the build script:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\installer\build_installer.ps1 -FromRemote
   ```
   *(Or run `installer\build.bat` to build from your local workspace.)*

The script automatically downloads Portable Python 3.11 and MinGit (cached in `build\cache\`), installs all dependencies from `requirements.txt`, clones branch `map/ss7`, compiles `DarkwarBot.exe` with `images\app.ico`, and packages everything into `dist\DarkwarBot-Setup.exe`.

---

## Required Assets (`images/`)

All template screenshots and icons are stored in the `images/` directory:

- `app.ico` — Application, window, and installer icon.
- `zoom.png` — Search/radar button to open the search menu.
- `join.png` — Active rally/join tab.
- `sumo_icon.png` — Zombie target tab icon.
- `minus_btn.png`, `plus_btn.png` — Level slider `[-]` / `[+]` buttons (matched in multi-scale grayscale so both active and disabled states are detected).
- `find.png` — Search confirmation button.
- `rally.png` — Rally/attack button on the target.
- `good_enermy.png`, `same_enermy.png`, `warning_enermy.png` — Enemy power indicators.
- `start-rally.png` — Confirm troop deployment button.
- `cancle.png` — Cancel button used to detect already-engaged targets.
- `frank.png` — Safety-stop trigger image.
- `back.png` — Back button to exit menus.
- `world.png` — Button to switch to the world map.
- `add-energy.png` — Prompt to replenish energy.
- `energy20.png` — 20-energy item icon.
- `trucknotavailable.png` — Indicator when no march queues are available.

---

## Troubleshooting

- **Script not clicking anything**: Ensure the `DarkWar` window is visible and not obscured. If your display scaling or resolution differs, retake the `.png` snippets inside `images/` (you can click **เปิดโฟลเดอร์ images** in the launcher).
- **Game ignores clicks**: If the game runs elevated, right-click `DarkwarBot.exe` and choose **Run as administrator**.
- **Image matching too strict/loose**: Adjust the `confidence` parameter in `find_and_click` / `find` inside `darkwar-zombie.py` (default `0.8`).

---

## Disclaimer

Use this bot at your own risk. Automating gameplay may violate the game's Terms of Service and could result in account penalties or bans.
