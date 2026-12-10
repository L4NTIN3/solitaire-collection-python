# 🃏 Solitaire Collection (Python & Pygame)

A classic Solitaire collection built with Python and Pygame.

## 💡 Why I Built This

I created this project because I wanted a clean, classic Solitaire game I could play completely offline—with no internet connection required and zero ads. 

This entire collection was built through **vibe coding**.

---

## 🌍 Languages & Adding New Translations

The game includes built-in support for **English** (default), **Finnish**, **German**, **Estonian**, **Swedish**, **Northern Sami**, and **Persian (Farsi)**. You can switch languages anytime from the **Settings** menu in the top-right corner.

All UI strings are stored in **`translations.json`**. To add a new language:
1. Open `translations.json`.
2. Copy the `"en"` block, give it a new language code (e.g., `"es"`), and set `"_name": "Español"`.
3. Translate the text values—the new language will automatically appear in the in-game Settings menu.

---

## 📦 Creating a Standalone Desktop Application (Double-Click to Run)

You can package this game into a standalone executable application so you can launch it directly by double-clicking an icon on your desktop—without opening a terminal or running Python commands every time.

> **Note:** PyInstaller builds an executable for the operating system you run it on. Follow the steps for your OS below.

### Prerequisites

* **Python 3.10** or newer
* Clone or download this repository and open a terminal inside the project folder once to build the app.

*(**Conda users:** Activate your environment first with `conda activate YOUR_ENV_NAME` and use `pip` instead of `pip3` in the steps below).*

---

### 🍎 macOS (`.app` Application)

Run the following commands once in **Terminal** inside the project folder:

```bash
pip3 install pygame pyinstaller
pyinstaller --noconfirm --onedir --windowed --add-data "translations.json:." --name "Solitaire" main.py
```

* Your clickable macOS application is created at **`dist/Solitaire.app`**.
* Drag **`Solitaire.app`** to your **Desktop** or **Applications** folder and double-click it to play.

*(Tip: If you are using Conda and the built app fails to open, install PyInstaller via `conda install -c conda-forge pyinstaller` and run the `pyinstaller` command again).*

---

### 🪟 Windows (`.exe` Executable)

Run the following commands once in **Command Prompt** or **PowerShell** inside the project folder:

```bash
pip install pygame pyinstaller
pyinstaller --noconfirm --onefile --windowed --add-data "translations.json;." --name "Solitaire" main.py
```

* Your clickable Windows executable is created at **`dist\Solitaire.exe`**.
* Move or copy **`Solitaire.exe`** to your **Desktop** and double-click it to play.

---

### 🐧 Linux (Standalone Executable)

Run the following commands once in **Terminal** inside the project folder:

```bash
pip3 install pygame pyinstaller
pyinstaller --noconfirm --onefile --windowed --add-data "translations.json:." --name "Solitaire" main.py
```

* Your executable binary is created at **`dist/Solitaire`**.
* Make sure it has execute permissions (`chmod +x dist/Solitaire`), move it to your **Desktop**, and double-click it to launch the game.