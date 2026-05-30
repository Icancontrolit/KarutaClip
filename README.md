# KarutaClip

A lightweight Windows desktop companion app for the [Karuta](https://karuta.com) Discord bot. KarutaClip watches your clipboard for Karuta card codes and instantly pops up a command overlay on the right side of your screen — letting you fire commands directly into Discord without breaking your flow.

---

## Features

- **Clipboard detection** — automatically detects Karuta card codes (3–7 character alphanumeric) as soon as you copy them
- **Categorized command overlay** — browse commands by category: Information, Collection, Basic, Trade, and Wishlist
- **Direct Discord injection** — clicking a command types it straight into your focused Discord window, no copy-pasting needed
- **Danger confirmation** — destructive commands like Burn, Trade, and Give require a second confirmation click to prevent accidents
- **Input-driven commands** — commands that need extra arguments (Lookup, Tag, Dye, Morph, Trade) prompt you inline before firing
- **Settings panel** — manage your saved tags, dyes, items, and favourite card codes from a persistent settings window
- **Favourite cards** — save card codes with nicknames and optional card images for quick access
- **Card image attachment** — copy a card image from Discord within 30 seconds of copying a code to attach it to that card's favourite entry
- **Adjustable timeout** — configure how long the overlay stays open, or disable auto-dismiss entirely
- **System tray** — runs quietly in the background, accessible from the system tray

---

## Requirements

- Windows 10 or later
- Python 3.10+
- The following Python packages:

```
pip install pyperclip pyautogui pywin32 Pillow pystray
```

---

## Installation

1. Clone the repo:
```
git clone https://github.com/Icancontrolit/KarutaClip.git
cd KarutaClip
```

2. Install dependencies:
```
pip install pyperclip pyautogui pywin32 Pillow pystray
```

3. Run the app:
```
python karuta_overlay.py
```

The app will start in the background. Look for the **K icon** in your system tray.

---

## Usage

1. In Discord, copy a Karuta card code (e.g. `vwwx534`)
2. The overlay appears on the right side of your screen
3. Select a category, then click a command to fire it into Discord
4. For commands that need input (like Lookup or Trade), type the value and hit **Enter** or **Send**
5. The overlay stays open so you can run multiple commands on the same card

### Settings

Right-click the tray icon → **Open Settings** to:
- Adjust the overlay timeout
- Save your Karuta tags (name + emoji)
- Save dye codes with display names
- Save items with their command syntax
- Manage favourite card codes

---

## Project Structure

```
KarutaClip/
├── karuta_overlay.py   # Entry point
├── overlay.py          # Clipboard watcher + overlay window
├── settings.py         # Settings panel
├── data.py             # Load/save persistent data
├── tray.py             # System tray icon
└── data.json           # Your saved data (auto-created, not tracked by git)
```

---

## Roadmap

- [ ] Card image display in the overlay
- [ ] AniList integration for character metadata
- [ ] Browser extension version
- [ ] Packaged `.exe` installer

---

## License

MIT License — see [LICENSE](LICENSE) for details.
