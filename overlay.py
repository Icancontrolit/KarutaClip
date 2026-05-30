"""
overlay.py — Clipboard watcher + overlay window
"""

import base64
import io
import re
import time
import threading
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageGrab

import data as data_module
from data import BIT_TYPES

try:
    import win32gui
    import win32con
    import ctypes
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False

CARD_CODE_PATTERN = re.compile(r'^[a-zA-Z0-9]{3,7}$')

TYPE_INTERVAL = 0.03
OVERLAY_WIDTH = 280

DARK    = "#1e1f22"
DARKER  = "#16171a"
CARD    = "#2b2d31"
ACCENT  = "#5865f2"
DANGER  = "#ed4245"
DANGER2 = "#a12d2f"
GREEN   = "#57f287"
YELLOW  = "#fee75c"
TEXT    = "#ffffff"
MUTED   = "#b5bac1"
INPUT   = "#383a40"


def make_no_activate(window):
    if not WIN32_AVAILABLE:
        return
    try:
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        win32gui.SetWindowLong(
            hwnd, win32con.GWL_EXSTYLE,
            style | win32con.WS_EX_NOACTIVATE | win32con.WS_EX_TOOLWINDOW,
        )
    except Exception as e:
        print(f"[warn] WS_EX_NOACTIVATE failed: {e}")


def styled_btn(parent, text, command, bg=CARD, fg=TEXT, danger=False, **kw):
    return tk.Button(
        parent, text=text, command=command,
        bg=DANGER if danger else bg,
        fg=fg,
        activebackground=DANGER2 if danger else ACCENT,
        activeforeground=TEXT,
        relief="flat", cursor="hand2",
        font=("Segoe UI", 9),
        pady=6, **kw,
    )


def styled_entry(parent, textvariable=None, width=18, **kw):
    return tk.Entry(
        parent, textvariable=textvariable,
        bg=INPUT, fg=TEXT,
        insertbackground=TEXT,
        relief="flat",
        font=("Segoe UI", 9),
        width=width, **kw,
    )


# ── Category / command definitions ───────────────────────────────────────────

def get_categories(code: str, app_data: dict) -> list:
    tags  = app_data.get("tags",  [])
    dyes  = app_data.get("dyes",  [])
    items = app_data.get("items", [])
    favs  = app_data.get("favourites", [])

    return [
        {
            "label": "ℹ️  Information",
            "commands": [
                {
                    "label":  "Card Info",
                    "type":   "simple",
                    "cmd":    f"k!cardinfo {code}",
                    "danger": False,
                },
                {
                    "label":      "Lookup",
                    "type":       "text_input",
                    "placeholder":"Character name...",
                    "build":      lambda val: f"klu {val}",
                    "danger":     False,
                },
            ],
        },
        {
            "label": "📦  Collection",
            "commands": [
                {
                    "label":  "View",
                    "type":   "simple",
                    "cmd":    f"k!view {code}",
                    "danger": False,
                },
                {
                    "label":   "Tag",
                    "type":    "pick_list",
                    "options": [f"{t.get('emoji','')} {t.get('name','')}" for t in tags],
                    "build":   lambda val: f"ktag {code} {val.split(' ', 1)[-1].strip()}",
                    "empty_msg": "No tags saved — add them in Settings.",
                    "danger":  False,
                },
                {
                    "label":   "Untag",
                    "type":    "pick_list",
                    "options": [f"{t.get('emoji','')} {t.get('name','')}" for t in tags],
                    "build":   lambda val: f"k!untag {code} {val.split(' ', 1)[-1].strip()}",
                    "empty_msg": "No tags saved.",
                    "danger":  False,
                },
                {
                    "label":   "Dye",
                    "type":    "pick_list",
                    "options": [f"{d.get('name','')} ({d.get('code','')})" for d in dyes],
                    "build":   lambda val: f"k!dye {code} {val.split('(')[-1].rstrip(')')}",
                    "empty_msg": "No dyes saved — add them in Settings.",
                    "danger":  False,
                },
                {
                    "label":   "Morph",
                    "type":    "pick_list",
                    "options": BIT_TYPES,
                    "build":   lambda val: f"k!morph {code} {val}",
                    "danger":  False,
                },
                {
                    "label":   "Use Item",
                    "type":    "item_use",
                    "items":   items,
                    "code":    code,
                    "favs":    favs,
                    "danger":  False,
                },
            ],
        },
        {
            "label": "🔥  Basic",
            "commands": [
                {
                    "label":  "Upgrade",
                    "type":   "simple",
                    "cmd":    f"k!upgrade {code}",
                    "danger": False,
                },
                {
                    "label":  "Burn",
                    "type":   "simple",
                    "cmd":    f"k!burn {code}",
                    "danger": True,
                },
                {
                    "label":  "Multiburn",
                    "type":   "simple",
                    "cmd":    f"k!multiburn {code}",
                    "danger": True,
                },
            ],
        },
        {
            "label": "🔁  Trade",
            "commands": [
                {
                    "label":       "Trade",
                    "type":        "text_input",
                    "placeholder": "@username or user ID...",
                    "build":       lambda val: f"k!trade {code} {val}",
                    "danger":      True,
                },
                {
                    "label":       "Give",
                    "type":        "text_input",
                    "placeholder": "@username or user ID...",
                    "build":       lambda val: f"k!give {code} {val}",
                    "danger":      True,
                },
                {
                    "label":       "Multitrade",
                    "type":        "text_input",
                    "placeholder": "@username or user ID...",
                    "build":       lambda val: f"k!multitrade {code} {val}",
                    "danger":      True,
                },
            ],
        },
        {
            "label": "⭐  Wishlist",
            "commands": [
                {
                    "label":  "Wish Add",
                    "type":   "simple",
                    "cmd":    f"k!wishadd {code}",
                    "danger": False,
                },
                {
                    "label":  "Wish Remove",
                    "type":   "simple",
                    "cmd":    f"k!wishremove {code}",
                    "danger": False,
                },
                {
                    "label":  "Wish Watch",
                    "type":   "simple",
                    "cmd":    f"k!wishwatch {code}",
                    "danger": False,
                },
            ],
        },
    ]


# ── Overlay window ────────────────────────────────────────────────────────────

class KarutaOverlay:
    def __init__(self, root, code, on_attach_image=None):
        self.root             = root
        self.code             = code
        self.on_attach_image  = on_attach_image   # callback(code, b64)
        self.dismissed        = False
        self._auto_id         = None
        self._confirm_btn     = None
        self._confirm_reset   = None
        self._pending_image   = None   # b64 of image waiting to be attached

        self.win = tk.Toplevel(root)
        self.win.title("")
        self.win.overrideredirect(True)
        self.win.attributes("-topmost", True)
        self.win.attributes("-alpha", 0.95)
        self.win.configure(bg=DARK)
        self.win.geometry(f"{OVERLAY_WIDTH}x10")

        self.win.update_idletasks()
        make_no_activate(self.win)

        self._content = tk.Frame(self.win, bg=DARK)
        self._content.pack(fill="both", expand=True)

        self._show_categories()

        self.win.update_idletasks()
        self._refit()
        self._restart_auto_dismiss()
        self.win.bind("<Escape>", lambda e: self.dismiss())

    # ── Auto dismiss ─────────────────────────────────────────────────────────

    def _restart_auto_dismiss(self):
        if self._auto_id:
            try:
                self.win.after_cancel(self._auto_id)
            except Exception:
                pass
        timeout = data_module.get_setting("timeout_ms")
        if timeout and timeout > 0:
            self._auto_id = self.win.after(timeout, self.dismiss)

    # ── Layout helpers ───────────────────────────────────────────────────────

    def _clear(self):
        for w in self._content.winfo_children():
            w.destroy()
        self._confirm_btn  = None
        self._confirm_reset = None

    def _refit(self):
        self.win.update_idletasks()
        h  = self._content.winfo_reqheight()
        sw = self.win.winfo_screenwidth()
        sh = self.win.winfo_screenheight()
        x  = sw - OVERLAY_WIDTH - 12
        y  = max(10, (sh - h) // 2)
        y  = min(y, sh - h - 10)
        self.win.geometry(f"{OVERLAY_WIDTH}x{h}+{x}+{y}")

    def _draw_header(self, show_back=False, back_cmd=None):
        bar = tk.Frame(self._content, bg=DARKER)
        bar.pack(fill="x")

        left = tk.Frame(bar, bg=DARKER)
        left.pack(side="left", padx=8, pady=8)

        if show_back:
            back = tk.Label(left, text="← Back", bg=DARKER, fg=ACCENT,
                            font=("Segoe UI", 8, "underline"), cursor="hand2")
            back.pack(side="left")
            back.bind("<Button-1>", lambda e: (back_cmd or self._show_categories)())

        tk.Label(bar, text="Karuta", bg=DARKER, fg=ACCENT,
                 font=("Segoe UI", 9, "bold")).pack(side="left", padx=4, pady=8)

        # Code pill
        tk.Label(bar, text=self.code, bg=ACCENT, fg=TEXT,
                 font=("Consolas", 8, "bold"), padx=6, pady=2).pack(side="right", padx=(0, 8), pady=8)

        close = tk.Label(bar, text="✕", bg=DARKER, fg=MUTED,
                         cursor="hand2", font=("Segoe UI", 10))
        close.pack(side="right", pady=8)
        close.bind("<Button-1>", lambda e: self.dismiss())

        tk.Frame(self._content, bg="#3f4147", height=1).pack(fill="x")

    def _draw_footer(self):
        timeout = data_module.get_setting("timeout_ms")
        hint = f"Auto-closes in {timeout // 1000}s  •  Esc to close" if timeout else "Esc to close"
        tk.Label(self._content, text=hint, bg=DARK, fg=MUTED,
                 font=("Segoe UI", 7)).pack(pady=(4, 8))

    # ── Image attachment banner ───────────────────────────────────────────────

    def notify_image_ready(self, b64: str):
        """Called by clipboard watcher when an image is copied after a code."""
        self._pending_image = b64
        self.win.after(0, self._show_image_banner)

    def _show_image_banner(self):
        if not self._pending_image:
            return
        # Remove existing banner if any
        if hasattr(self, "_banner") and self._banner:
            try:
                self._banner.destroy()
            except Exception:
                pass

        self._banner = tk.Frame(self._content, bg=YELLOW)
        self._banner.pack(fill="x", padx=10, pady=(4, 0))

        tk.Label(self._banner, text="📎 Image copied — attach to this card?",
                 bg=YELLOW, fg=DARK, font=("Segoe UI", 8)).pack(side="left", padx=8, pady=4)

        def attach():
            if self.on_attach_image:
                self.on_attach_image(self.code, self._pending_image)
            self._pending_image = None
            try:
                self._banner.destroy()
            except Exception:
                pass

        def dismiss_banner():
            self._pending_image = None
            try:
                self._banner.destroy()
            except Exception:
                pass

        tk.Button(self._banner, text="Yes", bg=GREEN, fg=DARK,
                  relief="flat", cursor="hand2", font=("Segoe UI", 8, "bold"),
                  padx=6, pady=2, command=attach).pack(side="right", padx=4, pady=4)
        tk.Button(self._banner, text="No", bg=DARKER, fg=MUTED,
                  relief="flat", cursor="hand2", font=("Segoe UI", 8),
                  padx=6, pady=2, command=dismiss_banner).pack(side="right", pady=4)

        self._refit()

    # ── Category view ─────────────────────────────────────────────────────────

    def _show_categories(self):
        self._clear()
        self._draw_header(show_back=False)

        tk.Label(self._content, text="SELECT A CATEGORY",
                 bg=DARK, fg=MUTED, font=("Segoe UI", 7)).pack(anchor="w", padx=12, pady=(8, 4))

        app_data = data_module.load()
        cats = get_categories(self.code, app_data)

        for cat in cats:
            btn = tk.Button(
                self._content,
                text=cat["label"],
                bg=CARD, fg=TEXT,
                activebackground=ACCENT, activeforeground=TEXT,
                relief="flat", cursor="hand2",
                font=("Segoe UI", 9),
                pady=8, anchor="w", padx=12,
                command=lambda c=cat: self._show_commands(c),
            )
            btn.pack(fill="x", padx=10, pady=2)

        self._draw_footer()
        self._refit()

    # ── Command view ──────────────────────────────────────────────────────────

    def _show_commands(self, category: dict):
        self._clear()
        self._draw_header(show_back=True, back_cmd=self._show_categories)

        tk.Label(self._content, text=category["label"], bg=DARK, fg=TEXT,
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=12, pady=(8, 6))

        tk.Frame(self._content, bg="#3f4147", height=1).pack(fill="x", padx=10, pady=(0, 6))

        for item in category["commands"]:
            self._draw_command(item)

        self._draw_footer()
        self._refit()
        self._restart_auto_dismiss()

    def _draw_command(self, item: dict):
        t = item["type"]
        if t == "simple":
            self._draw_simple(item)
        elif t == "text_input":
            self._draw_text_input(item)
        elif t == "pick_list":
            self._draw_pick_list(item)
        elif t == "item_use":
            self._draw_item_use(item)

    # ── Simple button ─────────────────────────────────────────────────────────

    def _draw_simple(self, item):
        label = item["label"]
        cmd   = item["cmd"]
        is_danger = item["danger"]

        btn = tk.Button(
            self._content, text=label,
            bg=DANGER if is_danger else CARD, fg=TEXT,
            activebackground=DANGER2 if is_danger else ACCENT,
            activeforeground=TEXT,
            relief="flat", cursor="hand2",
            font=("Segoe UI", 9), pady=6,
        )
        btn.pack(fill="x", padx=10, pady=2)

        if is_danger:
            btn.configure(command=lambda b=btn, l=label, c=cmd: self._danger_click(b, l, c))
        else:
            btn.configure(command=lambda b=btn, l=label, c=cmd: self._safe_fire(b, l, c))

    # ── Text input command ────────────────────────────────────────────────────

    def _draw_text_input(self, item):
        label       = item["label"]
        placeholder = item.get("placeholder", "")
        build       = item["build"]
        is_danger   = item["danger"]

        frame = tk.Frame(self._content, bg=CARD)
        frame.pack(fill="x", padx=10, pady=2)

        tk.Label(frame, text=label, bg=CARD, fg=MUTED,
                 font=("Segoe UI", 7)).pack(anchor="w", padx=8, pady=(4, 0))

        row = tk.Frame(frame, bg=CARD)
        row.pack(fill="x", padx=6, pady=(2, 6))

        var = tk.StringVar()
        entry = styled_entry(row, textvariable=var, width=18)
        entry.pack(side="left", padx=(0, 4))
        entry.insert(0, placeholder)
        entry.configure(fg=MUTED)

        def on_focus_in(e):
            if entry.get() == placeholder:
                entry.delete(0, "end")
                entry.configure(fg=TEXT)

        def on_focus_out(e):
            if not entry.get():
                entry.insert(0, placeholder)
                entry.configure(fg=MUTED)

        entry.bind("<FocusIn>",  on_focus_in)
        entry.bind("<FocusOut>", on_focus_out)

        def fire():
            val = var.get().strip()
            if not val or val == placeholder:
                entry.configure(bg="#5c2b2b")
                self.win.after(800, lambda: entry.configure(bg=INPUT))
                return
            cmd = build(val)
            self._restart_auto_dismiss()
            self._inject(cmd)

        color = DANGER if is_danger else ACCENT
        btn = tk.Button(row, text="Send", bg=color, fg=TEXT,
                        activebackground=DANGER2 if is_danger else "#4752c4",
                        activeforeground=TEXT,
                        relief="flat", cursor="hand2",
                        font=("Segoe UI", 9), padx=8, pady=4,
                        command=fire)
        btn.pack(side="left")

        entry.bind("<Return>", lambda e: fire())

    # ── Pick list command ─────────────────────────────────────────────────────

    def _draw_pick_list(self, item):
        label     = item["label"]
        options   = item.get("options", [])
        build     = item["build"]
        empty_msg = item.get("empty_msg", "No options available.")
        is_danger = item["danger"]

        frame = tk.Frame(self._content, bg=CARD)
        frame.pack(fill="x", padx=10, pady=2)

        tk.Label(frame, text=label, bg=CARD, fg=MUTED,
                 font=("Segoe UI", 7)).pack(anchor="w", padx=8, pady=(4, 0))

        if not options:
            tk.Label(frame, text=empty_msg, bg=CARD, fg=MUTED,
                     font=("Segoe UI", 8), wraplength=220).pack(anchor="w", padx=8, pady=(2, 6))
            return

        row = tk.Frame(frame, bg=CARD)
        row.pack(fill="x", padx=6, pady=(2, 6))

        var = tk.StringVar(value=options[0])
        dd = ttk.Combobox(row, textvariable=var, values=options,
                          state="readonly", width=18,
                          font=("Segoe UI", 9))
        dd.pack(side="left", padx=(0, 4))

        # Style combobox
        style = ttk.Style()
        style.configure("TCombobox", fieldbackground=INPUT, background=INPUT,
                        foreground=TEXT, selectbackground=ACCENT)

        def fire():
            val = var.get()
            if not val:
                return
            cmd = build(val)
            self._restart_auto_dismiss()
            self._inject(cmd)

        color = DANGER if is_danger else ACCENT
        tk.Button(row, text="Send", bg=color, fg=TEXT,
                  activebackground=DANGER2 if is_danger else "#4752c4",
                  activeforeground=TEXT,
                  relief="flat", cursor="hand2",
                  font=("Segoe UI", 9), padx=8, pady=4,
                  command=fire).pack(side="left")

    # ── Item use command ──────────────────────────────────────────────────────

    def _draw_item_use(self, item):
        items = item.get("items", [])
        code  = item["code"]
        favs  = item.get("favs", [])

        frame = tk.Frame(self._content, bg=CARD)
        frame.pack(fill="x", padx=10, pady=2)

        tk.Label(frame, text="Use Item", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 7)).pack(anchor="w", padx=8, pady=(4, 0))

        if not items:
            tk.Label(frame, text="No items saved — add them in Settings.",
                     bg=CARD, fg=MUTED, font=("Segoe UI", 8),
                     wraplength=220).pack(anchor="w", padx=8, pady=(2, 6))
            return

        item_names = [i["name"] for i in items]
        item_map   = {i["name"]: i["syntax"] for i in items}

        row1 = tk.Frame(frame, bg=CARD)
        row1.pack(fill="x", padx=6, pady=(2, 2))

        tk.Label(row1, text="Item:", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 8)).pack(side="left", padx=(0, 4))

        item_var = tk.StringVar(value=item_names[0])
        ttk.Combobox(row1, textvariable=item_var, values=item_names,
                     state="readonly", width=16,
                     font=("Segoe UI", 9)).pack(side="left")

        # Second code picker (for items like swap orb)
        row2 = tk.Frame(frame, bg=CARD)
        row2.pack(fill="x", padx=6, pady=(2, 2))

        tk.Label(row2, text="2nd card (if needed):", bg=CARD, fg=MUTED,
                 font=("Segoe UI", 7)).pack(side="left", padx=(0, 4))

        fav_codes  = ["(none)"] + [f"{f.get('nickname','')} — {f.get('code','')}" for f in favs]
        code2_var  = tk.StringVar(value=fav_codes[0])
        ttk.Combobox(row2, textvariable=code2_var, values=fav_codes,
                     state="readonly", width=16,
                     font=("Segoe UI", 9)).pack(side="left")

        def fire():
            chosen_item = item_var.get()
            syntax      = item_map.get(chosen_item, "")
            code2_raw   = code2_var.get()
            code2       = "" if code2_raw == "(none)" else code2_raw.split("—")[-1].strip()
            cmd = syntax.replace("{code}", code).replace("{code2}", code2).strip()
            self._restart_auto_dismiss()
            self._inject(cmd)

        tk.Button(frame, text="Send", bg=ACCENT, fg=TEXT,
                  activebackground="#4752c4", activeforeground=TEXT,
                  relief="flat", cursor="hand2",
                  font=("Segoe UI", 9), padx=8, pady=4,
                  command=fire).pack(anchor="e", padx=8, pady=(2, 6))

    # ── Danger confirm ────────────────────────────────────────────────────────

    def _danger_click(self, btn, label, command):
        if self._confirm_btn is btn:
            self._safe_fire(btn, label, command)
            self._cancel_confirm()
            return
        self._cancel_confirm()
        btn.configure(bg=DANGER2, text=f"⚠️  Confirm {label}?")
        self._confirm_btn = btn
        self._confirm_reset = self.win.after(4000, self._cancel_confirm)

    def _cancel_confirm(self):
        if self._confirm_btn:
            try:
                orig = self._confirm_btn.cget("text")
                orig = orig.replace("⚠️  Confirm ", "").replace("?", "")
                self._confirm_btn.configure(bg=DANGER, text=orig)
            except Exception:
                pass
            self._confirm_btn = None
        if self._confirm_reset:
            try:
                self.win.after_cancel(self._confirm_reset)
            except Exception:
                pass
            self._confirm_reset = None

    def _safe_fire(self, btn, label, command):
        btn.configure(bg=GREEN, fg=DARK, text=f"✓  {label}")
        self.win.after(1500, lambda: self._restore_btn(btn, label, False))
        self._inject(command)
        self._restart_auto_dismiss()

    def _restore_btn(self, btn, label, danger):
        try:
            btn.configure(bg=DANGER if danger else CARD, fg=TEXT, text=label)
        except Exception:
            pass

    def _inject(self, command: str):
        threading.Thread(target=self._do_inject, args=(command,), daemon=True).start()

    def _do_inject(self, command: str):
        import pyautogui

        # Step 1: focus Discord window before typing
        if WIN32_AVAILABLE:
            try:
                def find_discord(hwnd, results):
                    title = win32gui.GetWindowText(hwnd)
                    if "discord" in title.lower() and win32gui.IsWindowVisible(hwnd):
                        results.append(hwnd)
                hwnds = []
                win32gui.EnumWindows(find_discord, hwnds)
                if hwnds:
                    win32gui.SetForegroundWindow(hwnds[0])
                    time.sleep(0.15)
            except Exception as e:
                print(f"[inject] Could not focus Discord: {e}")
                time.sleep(0.15)
        else:
            time.sleep(0.2)

        # Step 2: type the command
        pyautogui.typewrite(command, interval=TYPE_INTERVAL)
        pyautogui.press("enter")

    # ── Dismiss ───────────────────────────────────────────────────────────────

    def dismiss(self):
        if self.dismissed:
            return
        self.dismissed = True
        for id_ in [self._auto_id, self._confirm_reset]:
            if id_:
                try:
                    self.win.after_cancel(id_)
                except Exception:
                    pass
        try:
            self.win.destroy()
        except Exception:
            pass


# ── Clipboard watcher ─────────────────────────────────────────────────────────

class ClipboardWatcher:
    def __init__(self, on_card_code, on_image):
        self.on_card_code  = on_card_code
        self.on_image      = on_image
        self._last_text    = ""
        self._last_code    = None   # most recently detected card code
        self._last_code_ts = 0      # timestamp of last code detection
        self._running      = False
        self._image_window = 30     # seconds to wait for image after a code

    def start(self):
        self._running = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop(self):
        self._running = False

    def _loop(self):
        print("[watcher] Started. Copy a Karuta card code to trigger the overlay.")
        while self._running:
            try:
                self._check_text()
                self._check_image()
            except Exception as e:
                print(f"[watcher] Error: {e}")
            time.sleep(0.3)

    def _check_text(self):
        try:
            import pyperclip
            current = pyperclip.paste().strip()
        except Exception:
            return
        if current == self._last_text:
            return
        self._last_text = current
        if CARD_CODE_PATTERN.match(current):
            print(f"[watcher] Code detected: {current}")
            self._last_code    = current
            self._last_code_ts = time.time()
            self.on_card_code(current)

    def _check_image(self):
        # Only bother checking for images if a code was recently copied
        if not self._last_code:
            return
        if time.time() - self._last_code_ts > self._image_window:
            return
        try:
            img = ImageGrab.grabclipboard()
            if not isinstance(img, Image.Image):
                return
            # Convert to b64
            buf = io.BytesIO()
            img.convert("RGBA").save(buf, format="PNG")
            b64 = base64.b64encode(buf.getvalue()).decode()
            # Only fire once per image (track by size as a simple hash)
            sig = f"{img.size}{len(buf.getvalue())}"
            if sig == getattr(self, "_last_image_sig", None):
                return
            self._last_image_sig = sig
            print(f"[watcher] Image detected after code {self._last_code}")
            self.on_image(self._last_code, b64)
        except Exception:
            pass
