
# WinTextExpander

**WinTextExpander** is a lightweight Windows application for automating repetitive typing. It allows you to define custom text snippets that automatically expand into full phrases, sentences, or even blocks of text. Perfect for boosting productivity, coding, or managing repetitive messages.

---

## Features

- **Graphical User Interface (GUI)** — Easy-to-use interface for managing snippets.  
- **System Tray Integration** — Access and control the app quickly from the tray.  
- **Customizable Snippets** — Define your own text expansions in `config.py`.  
- **Standalone Executable Support** — Use PyInstaller to generate an `.exe` file.  
- **Custom Application Icon** — Customize the app icon using `make_icon.py`.  
- **Windows Batch Scripts** — Convenient scripts for building, running, and installing.  

---

## File Overview

| File | Purpose |
|------|---------|
| `main.py` | Application entry point |
| `gui.py` | Handles GUI functionality |
| `expander.py` | Core text expansion logic |
| `tray.py` | System tray integration |
| `config.py` | Configure your snippets and app settings |
| `make_icon.py` | Utility to generate or change the app icon |
| `requirements.txt` | Python dependencies |
| `app.ico` | Default application icon |
| `build.bat` | Build script |
| `install.bat` | Install script |
| `run.bat` | Run script |
| `WinTextExpander.spec` | PyInstaller spec file for building an executable |
| `.gitignore` | Git ignore rules |

---

## Installation

1. **Clone or download the repository**
2. **Install Python 3.10+** if not already installed.
3. **Install dependencies:**
```bash
pip install -r requirements.txt
````

4. **Customize snippets** in `config.py`:

```python
# Example snippet
snippets = {
    "brb": "Be right back",
    "addr": "1234 Elm Street, City, Country"
}
```

5. **Run the application:**

```bash
python main.py
```

6. *(Optional)* Generate standalone `.exe` with PyInstaller:

```bash
pyinstaller WinTextExpander.spec
```

---

## Usage

1. Launch **WinTextExpander** via `main.py` or the executable.
2. The app will appear in your **system tray**.
3. Add or edit snippets in `config.py`. For example:

   * Typing `brb` → automatically expands to `Be right back`
   * Typing `addr` → expands to `1234 Elm Street, City, Country`
4. The app runs in the background, expanding text wherever typing occurs.

---

## Batch Scripts

* `build.bat` — Builds the application executable.
* `install.bat` — Installs dependencies and sets up the app.
* `run.bat` — Runs the application without building.

---

## Notes

* Ensure **Python is added to PATH**.
* Scripts are designed for **Windows only**.
* Always save and restart the app after editing `config.py`.


