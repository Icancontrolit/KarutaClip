"""
karuta_overlay.py — Entry point
================================
Run this file to start the Karuta clipboard overlay app.

Requirements:
    pip install pyperclip pyautogui pywin32 Pillow pystray

Usage:
    python karuta_overlay.py
"""

import tkinter as tk

import data as data_module
from overlay import KarutaOverlay, ClipboardWatcher
from settings import SettingsWindow
from tray import TrayIcon


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()   # no main window — lives in tray

        self._active_overlay: KarutaOverlay | None = None

        # Tray
        self.tray = TrayIcon(
            on_open_settings=self._open_settings,
            on_quit=self._quit,
        )
        self.tray.start()

        # Clipboard watcher
        self.watcher = ClipboardWatcher(
            on_card_code=self._on_code,
            on_image=self._on_image,
        )
        self.watcher.start()

        print("[app] Karuta Overlay running. Right-click the tray icon to open settings.")

    def run(self):
        try:
            self.root.mainloop()
        except KeyboardInterrupt:
            self._quit()

    # ── Overlay management ────────────────────────────────────────────────────

    def _on_code(self, code: str):
        self.root.after(0, lambda: self._show_overlay(code))

    def _show_overlay(self, code: str):
        if self._active_overlay and not self._active_overlay.dismissed:
            self._active_overlay.dismiss()
        self._active_overlay = KarutaOverlay(
            self.root,
            code,
            on_attach_image=self._attach_image,
        )

    def _on_image(self, code: str, b64: str):
        """Called when an image is copied shortly after a card code."""
        self.root.after(0, lambda: self._notify_image(code, b64))

    def _notify_image(self, code: str, b64: str):
        if (
            self._active_overlay
            and not self._active_overlay.dismissed
            and self._active_overlay.code == code
        ):
            self._active_overlay.notify_image_ready(b64)

    def _attach_image(self, code: str, b64: str):
        """Save image to the matching favourite."""
        data = data_module.load()
        matched = False
        for fav in data.get("favourites", []):
            if fav["code"] == code:
                fav["image_b64"] = b64
                matched = True
                break
        if not matched:
            # Auto-add as a favourite if not already saved
            data["favourites"].append({"code": code, "nickname": code, "image_b64": b64})
        data_module.save(data)
        print(f"[app] Image attached to card {code}")

    # ── Settings ──────────────────────────────────────────────────────────────

    def _open_settings(self):
        self.root.after(0, lambda: SettingsWindow.open(self.root))

    # ── Quit ──────────────────────────────────────────────────────────────────

    def _quit(self):
        self.watcher.stop()
        self.tray.stop()
        try:
            self.root.quit()
            self.root.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    App().run()
