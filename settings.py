"""
settings.py — Settings panel for Karuta overlay app
"""

import base64
import io
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk

import data as data_module

# ── Theme ─────────────────────────────────────────────────────────────────────
DARK   = "#1e1f22"
DARKER = "#16171a"
CARD   = "#2b2d31"
ACCENT = "#5865f2"
DANGER = "#ed4245"
GREEN  = "#57f287"
TEXT   = "#ffffff"
MUTED  = "#b5bac1"
INPUT  = "#383a40"

THUMB_SIZE = (64, 64)


def _img_b64_to_photoimage(b64: str, size=THUMB_SIZE):
    try:
        raw = base64.b64decode(b64)
        img = Image.open(io.BytesIO(raw)).convert("RGBA")
        img.thumbnail(size, Image.LANCZOS)
        return ImageTk.PhotoImage(img)
    except Exception:
        return None


def styled_btn(parent, text, command, bg=CARD, fg=TEXT, danger=False, **kw):
    b = tk.Button(
        parent, text=text, command=command,
        bg=DANGER if danger else bg,
        fg=fg,
        activebackground="#a12d2f" if danger else ACCENT,
        activeforeground=TEXT,
        relief="flat", cursor="hand2",
        font=("Segoe UI", 9),
        pady=5, padx=10,
        **kw,
    )
    return b


def styled_entry(parent, textvariable=None, width=20):
    e = tk.Entry(
        parent,
        textvariable=textvariable,
        bg=INPUT, fg=TEXT,
        insertbackground=TEXT,
        relief="flat",
        font=("Segoe UI", 9),
        width=width,
    )
    return e


class SettingsWindow:
    _instance = None

    @classmethod
    def open(cls, root):
        if cls._instance and cls._instance.win.winfo_exists():
            cls._instance.win.lift()
            return
        cls._instance = SettingsWindow(root)

    def __init__(self, root):
        self.root = root
        self.data = data_module.load()

        self.win = tk.Toplevel(root)
        self.win.title("Karuta — Settings")
        self.win.configure(bg=DARK)
        self.win.geometry("520x540")
        self.win.resizable(False, True)
        self.win.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build()

    def _on_close(self):
        SettingsWindow._instance = None
        self.win.destroy()

    def _save(self):
        data_module.save(self.data)

    def _build(self):
        # Title bar
        bar = tk.Frame(self.win, bg=DARKER)
        bar.pack(fill="x")
        tk.Label(bar, text="Karuta Settings", bg=DARKER, fg=ACCENT,
                 font=("Segoe UI", 11, "bold")).pack(side="left", padx=14, pady=10)

        # Notebook tabs
        style = ttk.Style()
        style.theme_use("default")
        style.configure("TNotebook",         background=DARK,   borderwidth=0)
        style.configure("TNotebook.Tab",     background=CARD,   foreground=MUTED,
                        font=("Segoe UI", 9), padding=[12, 6])
        style.map("TNotebook.Tab",
                  background=[("selected", ACCENT)],
                  foreground=[("selected", TEXT)])

        nb = ttk.Notebook(self.win)
        nb.pack(fill="both", expand=True, padx=10, pady=10)

        self._build_general(nb)
        self._build_favourites(nb)
        self._build_tags(nb)
        self._build_dyes(nb)
        self._build_items(nb)

    # ── Helpers ──────────────────────────────────────────────────────────────

    def _tab_frame(self, nb, label):
        f = tk.Frame(nb, bg=DARK)
        nb.add(f, text=label)
        return f

    def _section_label(self, parent, text):
        tk.Label(parent, text=text, bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", padx=12, pady=(10, 2))

    def _divider(self, parent):
        tk.Frame(parent, bg="#3f4147", height=1).pack(fill="x", padx=10, pady=4)

    # ── General tab ──────────────────────────────────────────────────────────

    def _build_general(self, nb):
        f = self._tab_frame(nb, "⚙️  General")

        self._section_label(f, "OVERLAY TIMEOUT")

        timeout_ms = self.data["settings"].get("timeout_ms", 20000)

        row = tk.Frame(f, bg=DARK)
        row.pack(fill="x", padx=12, pady=4)

        self._timeout_label_var = tk.StringVar()

        def ms_to_label(ms):
            if ms == 0:
                return "Never"
            return f"{ms // 1000}s"

        self._timeout_label_var.set(ms_to_label(timeout_ms))

        tk.Label(row, text="Auto-dismiss after:", bg=DARK, fg=TEXT,
                 font=("Segoe UI", 9)).pack(side="left")
        tk.Label(row, textvariable=self._timeout_label_var, bg=DARK, fg=ACCENT,
                 font=("Segoe UI", 9, "bold"), width=8).pack(side="left", padx=6)

        slider_val = tk.IntVar(value=timeout_ms // 1000)

        def on_slider(val):
            v = int(float(val))
            slider_val.set(v)
            ms = v * 1000
            self._timeout_label_var.set(ms_to_label(ms))
            self.data["settings"]["timeout_ms"] = ms
            self._save()

        slider = tk.Scale(
            f, from_=0, to=120, orient="horizontal",
            variable=slider_val, command=on_slider,
            bg=DARK, fg=TEXT, troughcolor=CARD,
            highlightthickness=0, sliderrelief="flat",
            activebackground=ACCENT, length=300,
            showvalue=False,
        )
        slider.pack(padx=12, pady=4, anchor="w")

        tk.Label(f, text="Set to 0 for the overlay to never auto-dismiss.",
                 bg=DARK, fg=MUTED, font=("Segoe UI", 8)).pack(anchor="w", padx=12)

    # ── Favourites tab ───────────────────────────────────────────────────────

    def _build_favourites(self, nb):
        f = self._tab_frame(nb, "⭐  Favourites")
        self._fav_frame = f
        self._refresh_favourites()

    def _refresh_favourites(self):
        for w in self._fav_frame.winfo_children():
            w.destroy()

        self._section_label(self._fav_frame, "SAVED CARD CODES")

        scroll_frame = tk.Frame(self._fav_frame, bg=DARK)
        scroll_frame.pack(fill="both", expand=True, padx=10)

        canvas = tk.Canvas(scroll_frame, bg=DARK, highlightthickness=0)
        scrollbar = tk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
        inner = tk.Frame(canvas, bg=DARK)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        favs = self.data.get("favourites", [])
        self._fav_photo_refs = []  # keep refs to avoid GC

        for i, fav in enumerate(favs):
            row = tk.Frame(inner, bg=CARD)
            row.pack(fill="x", pady=2)

            # Thumbnail
            thumb_label = tk.Label(row, bg=CARD, width=6, height=3)
            thumb_label.pack(side="left", padx=6, pady=4)
            if fav.get("image_b64"):
                ph = _img_b64_to_photoimage(fav["image_b64"])
                if ph:
                    thumb_label.configure(image=ph)
                    self._fav_photo_refs.append(ph)

            # Info
            info = tk.Frame(row, bg=CARD)
            info.pack(side="left", fill="x", expand=True, padx=4)
            tk.Label(info, text=fav.get("nickname", "Unnamed"), bg=CARD, fg=TEXT,
                     font=("Segoe UI", 9, "bold"), anchor="w").pack(fill="x")
            tk.Label(info, text=fav.get("code", ""), bg=CARD, fg=MUTED,
                     font=("Consolas", 8), anchor="w").pack(fill="x")

            # Delete
            idx = i
            styled_btn(row, "✕", command=lambda ix=idx: self._delete_fav(ix),
                       danger=True, pady=2, padx=6).pack(side="right", padx=6, pady=6)

        # Add row
        self._divider(self._fav_frame)
        add_row = tk.Frame(self._fav_frame, bg=DARK)
        add_row.pack(fill="x", padx=10, pady=4)

        self._fav_code_var = tk.StringVar()
        self._fav_nick_var = tk.StringVar()

        tk.Label(add_row, text="Code:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=0, sticky="w", padx=4)
        styled_entry(add_row, self._fav_code_var, width=10).grid(row=0, column=1, padx=4)
        tk.Label(add_row, text="Nickname:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=2, sticky="w", padx=4)
        styled_entry(add_row, self._fav_nick_var, width=14).grid(row=0, column=3, padx=4)
        styled_btn(add_row, "+ Add", command=self._add_fav).grid(row=0, column=4, padx=6)

    def _add_fav(self):
        code = self._fav_code_var.get().strip()
        nick = self._fav_nick_var.get().strip()
        if not code:
            messagebox.showwarning("Missing code", "Please enter a card code.", parent=self.win)
            return
        self.data["favourites"].append({"code": code, "nickname": nick or code, "image_b64": None})
        self._save()
        self._refresh_favourites()

    def _delete_fav(self, idx):
        if messagebox.askyesno("Delete", "Remove this favourite?", parent=self.win):
            del self.data["favourites"][idx]
            self._save()
            self._refresh_favourites()

    def attach_image_to_fav(self, code: str, image_b64: str):
        """Called from overlay when user pastes an image to attach to a code."""
        favs = self.data.get("favourites", [])
        for fav in favs:
            if fav["code"] == code:
                fav["image_b64"] = image_b64
                self._save()
                self._refresh_favourites()
                return True
        return False

    # ── Tags tab ─────────────────────────────────────────────────────────────

    def _build_tags(self, nb):
        f = self._tab_frame(nb, "🏷️  Tags")
        self._tags_frame = f
        self._refresh_tags()

    def _refresh_tags(self):
        for w in self._tags_frame.winfo_children():
            w.destroy()

        self._section_label(self._tags_frame, "YOUR KARUTA TAGS")

        inner = tk.Frame(self._tags_frame, bg=DARK)
        inner.pack(fill="both", expand=True, padx=10)

        for i, tag in enumerate(self.data.get("tags", [])):
            row = tk.Frame(inner, bg=CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=f"{tag.get('emoji','')}  {tag.get('name','')}",
                     bg=CARD, fg=TEXT, font=("Segoe UI", 9)).pack(side="left", padx=10, pady=6)
            idx = i
            styled_btn(row, "✕", command=lambda ix=idx: self._delete_tag(ix),
                       danger=True, pady=2, padx=6).pack(side="right", padx=6, pady=4)

        self._divider(self._tags_frame)
        add_row = tk.Frame(self._tags_frame, bg=DARK)
        add_row.pack(fill="x", padx=10, pady=4)

        self._tag_name_var  = tk.StringVar()
        self._tag_emoji_var = tk.StringVar()

        tk.Label(add_row, text="Emoji:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=0, sticky="w", padx=4)
        styled_entry(add_row, self._tag_emoji_var, width=5).grid(row=0, column=1, padx=4)
        tk.Label(add_row, text="Name:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=2, sticky="w", padx=4)
        styled_entry(add_row, self._tag_name_var, width=16).grid(row=0, column=3, padx=4)
        styled_btn(add_row, "+ Add", command=self._add_tag).grid(row=0, column=4, padx=6)

    def _add_tag(self):
        name  = self._tag_name_var.get().strip()
        emoji = self._tag_emoji_var.get().strip()
        if not name:
            messagebox.showwarning("Missing name", "Please enter a tag name.", parent=self.win)
            return
        self.data["tags"].append({"name": name, "emoji": emoji})
        self._save()
        self._refresh_tags()

    def _delete_tag(self, idx):
        if messagebox.askyesno("Delete", "Remove this tag?", parent=self.win):
            del self.data["tags"][idx]
            self._save()
            self._refresh_tags()

    # ── Dyes tab ─────────────────────────────────────────────────────────────

    def _build_dyes(self, nb):
        f = self._tab_frame(nb, "🎨  Dyes")
        self._dyes_frame = f
        self._refresh_dyes()

    def _refresh_dyes(self):
        for w in self._dyes_frame.winfo_children():
            w.destroy()

        self._section_label(self._dyes_frame, "YOUR DYE CODES")

        inner = tk.Frame(self._dyes_frame, bg=DARK)
        inner.pack(fill="both", expand=True, padx=10)

        for i, dye in enumerate(self.data.get("dyes", [])):
            row = tk.Frame(inner, bg=CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=dye.get("name", ""), bg=CARD, fg=TEXT,
                     font=("Segoe UI", 9)).pack(side="left", padx=10, pady=6)
            tk.Label(row, text=dye.get("code", ""), bg=CARD, fg=MUTED,
                     font=("Consolas", 8)).pack(side="left", padx=4)
            idx = i
            styled_btn(row, "✕", command=lambda ix=idx: self._delete_dye(ix),
                       danger=True, pady=2, padx=6).pack(side="right", padx=6, pady=4)

        self._divider(self._dyes_frame)
        add_row = tk.Frame(self._dyes_frame, bg=DARK)
        add_row.pack(fill="x", padx=10, pady=4)

        self._dye_code_var = tk.StringVar()
        self._dye_name_var = tk.StringVar()

        tk.Label(add_row, text="Code:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=0, sticky="w", padx=4)
        styled_entry(add_row, self._dye_code_var, width=10).grid(row=0, column=1, padx=4)
        tk.Label(add_row, text="Name:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=2, sticky="w", padx=4)
        styled_entry(add_row, self._dye_name_var, width=14).grid(row=0, column=3, padx=4)
        styled_btn(add_row, "+ Add", command=self._add_dye).grid(row=0, column=4, padx=6)

    def _add_dye(self):
        code = self._dye_code_var.get().strip()
        name = self._dye_name_var.get().strip()
        if not code:
            messagebox.showwarning("Missing code", "Please enter a dye code.", parent=self.win)
            return
        self.data["dyes"].append({"code": code, "name": name or code})
        self._save()
        self._refresh_dyes()

    def _delete_dye(self, idx):
        if messagebox.askyesno("Delete", "Remove this dye?", parent=self.win):
            del self.data["dyes"][idx]
            self._save()
            self._refresh_dyes()

    # ── Items tab ─────────────────────────────────────────────────────────────

    def _build_items(self, nb):
        f = self._tab_frame(nb, "🎒  Items")
        self._items_frame = f

        self._section_label(f, "ITEMS IN YOUR INVENTORY")
        tk.Label(f, text="Syntax: use {code} for the target card, {code2} for a second card.",
                 bg=DARK, fg=MUTED, font=("Segoe UI", 7), wraplength=460,
                 justify="left").pack(anchor="w", padx=12, pady=(0, 4))
        tk.Label(f, text='Examples:  "kuse tetromino frame {code}"  |  "kuse swap orb {code} {code2}"',
                 bg=DARK, fg=MUTED, font=("Consolas", 7), wraplength=460,
                 justify="left").pack(anchor="w", padx=12, pady=(0, 6))

        self._items_inner_frame = f
        self._refresh_items()

    def _refresh_items(self):
        # Only clear the list portion, not the header labels
        if hasattr(self, "_items_list_frame"):
            self._items_list_frame.destroy()

        self._items_list_frame = tk.Frame(self._items_inner_frame, bg=DARK)
        self._items_list_frame.pack(fill="both", expand=True, padx=10)

        for i, item in enumerate(self.data.get("items", [])):
            row = tk.Frame(self._items_list_frame, bg=CARD)
            row.pack(fill="x", pady=2)
            tk.Label(row, text=item.get("name", ""), bg=CARD, fg=TEXT,
                     font=("Segoe UI", 9)).pack(side="left", padx=10, pady=6)
            tk.Label(row, text=item.get("syntax", ""), bg=CARD, fg=MUTED,
                     font=("Consolas", 7)).pack(side="left", padx=4)
            idx = i
            styled_btn(row, "✕", command=lambda ix=idx: self._delete_item(ix),
                       danger=True, pady=2, padx=6).pack(side="right", padx=6, pady=4)

        self._divider(self._items_inner_frame)
        if hasattr(self, "_items_add_row"):
            self._items_add_row.destroy()

        self._items_add_row = tk.Frame(self._items_inner_frame, bg=DARK)
        self._items_add_row.pack(fill="x", padx=10, pady=4)

        self._item_name_var   = tk.StringVar()
        self._item_syntax_var = tk.StringVar()

        tk.Label(self._items_add_row, text="Name:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=0, sticky="w", padx=4)
        styled_entry(self._items_add_row, self._item_name_var, width=14).grid(row=0, column=1, padx=4)
        tk.Label(self._items_add_row, text="Syntax:", bg=DARK, fg=MUTED,
                 font=("Segoe UI", 8)).grid(row=0, column=2, sticky="w", padx=4)
        styled_entry(self._items_add_row, self._item_syntax_var, width=22).grid(row=0, column=3, padx=4)
        styled_btn(self._items_add_row, "+ Add", command=self._add_item).grid(row=0, column=4, padx=6)

    def _add_item(self):
        name   = self._item_name_var.get().strip()
        syntax = self._item_syntax_var.get().strip()
        if not name or not syntax:
            messagebox.showwarning("Missing fields", "Please enter both a name and syntax.", parent=self.win)
            return
        self.data["items"].append({"name": name, "syntax": syntax})
        self._save()
        self._refresh_items()

    def _delete_item(self, idx):
        if messagebox.askyesno("Delete", "Remove this item?", parent=self.win):
            del self.data["items"][idx]
            self._save()
            self._refresh_items()
