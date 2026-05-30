"""
tray.py — System tray icon for Karuta overlay app
Windows: pystray must run on its own thread but needs win32 message pump.
"""

import threading
from PIL import Image, ImageDraw
import pystray


def _make_icon_image():
    img  = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.ellipse([4, 4, 60, 60], fill="#5865f2")
    draw.rectangle([20, 16, 27, 48], fill="white")
    draw.polygon([(27, 32), (44, 16), (44, 24), (31, 32), (44, 40), (44, 48)], fill="white")
    return img


class TrayIcon:
    def __init__(self, on_open_settings, on_quit):
        self.on_open_settings = on_open_settings
        self.on_quit          = on_quit
        self._icon            = None

    def start(self):
        img  = _make_icon_image()
        menu = pystray.Menu(
            pystray.MenuItem("Open Settings", self._open_settings, default=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self._quit),
        )
        self._icon = pystray.Icon("KarutaOverlay", img, "Karuta Overlay", menu)
        # Must run in its own non-daemon thread on Windows so the message pump works
        t = threading.Thread(target=self._icon.run, daemon=False)
        t.start()

    def stop(self):
        if self._icon:
            try:
                self._icon.stop()
            except Exception:
                pass

    def _open_settings(self, icon, item):
        self.on_open_settings()

    def _quit(self, icon, item):
        self.stop()
        self.on_quit()
