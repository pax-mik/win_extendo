from __future__ import annotations
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import os


class SettingsWindow:
    def __init__(self, root: tk.Tk, config, on_toggle=None):
        self.root      = root
        self.config    = config
        self.on_toggle = on_toggle
        self._win: tk.Toplevel | None = None

    # ── public ────────────────────────────────────────────────────────────────
    def show(self):
        if self._win and self._win.winfo_exists():
            self._win.lift()
            self._win.focus_force()
            return
        self._build()

    def destroy(self):
        if self._win and self._win.winfo_exists():
            self._win.destroy()

    # ── window construction ───────────────────────────────────────────────────
    def _build(self):
        win = tk.Toplevel(self.root)
        self._win = win
        win.title("WinTextExpander — Settings")
        win.geometry("640x460")
        win.minsize(500, 360)
        win.protocol("WM_DELETE_WINDOW", win.withdraw)

        # ── toolbar ──────────────────────────────────────────────────────────
        toolbar = tk.Frame(win, bd=1, relief=tk.RAISED)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        self._enabled_var = tk.BooleanVar(value=self.config.is_enabled())
        ttk.Checkbutton(
            toolbar, text="Enabled",
            variable=self._enabled_var,
            command=self._toggle_enabled,
        ).pack(side=tk.LEFT, padx=6, pady=4)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, pady=4)

        for label, cmd in [("Add", self._add), ("Edit", self._edit), ("Delete", self._delete)]:
            ttk.Button(toolbar, text=label, command=cmd, width=7).pack(side=tk.LEFT, padx=4, pady=4)

        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, pady=4)

        ttk.Button(toolbar, text="Open config folder", command=self._open_folder).pack(
            side=tk.LEFT, padx=4, pady=4)

        # ── search bar ───────────────────────────────────────────────────────
        search_frame = tk.Frame(win)
        search_frame.pack(fill=tk.X, padx=8, pady=(6, 0))
        tk.Label(search_frame, text="Search:").pack(side=tk.LEFT)
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", lambda *_: self._refresh())
        ttk.Entry(search_frame, textvariable=self._search_var).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=4)

        # ── treeview ─────────────────────────────────────────────────────────
        frame = tk.Frame(win)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=6)

        cols = ("trigger", "expansion")
        self._tree = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")
        self._tree.heading("trigger",   text="Trigger",   anchor=tk.W)
        self._tree.heading("expansion", text="Expansion", anchor=tk.W)
        self._tree.column("trigger",    width=140, minwidth=80,  stretch=False)
        self._tree.column("expansion",  width=400, minwidth=200, stretch=True)
        self._tree.bind("<Double-1>", lambda _: self._edit())
        self._tree.bind("<Delete>",   lambda _: self._delete())

        vsb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self._tree.yview)
        self._tree.configure(yscrollcommand=vsb.set)
        self._tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)

        # ── status bar ───────────────────────────────────────────────────────
        self._status = tk.StringVar()
        tk.Label(win, textvariable=self._status, anchor=tk.W, relief=tk.SUNKEN,
                 bd=1).pack(side=tk.BOTTOM, fill=tk.X)

        # ── startup checkbox ─────────────────────────────────────────────────
        bottom = tk.Frame(win)
        bottom.pack(side=tk.BOTTOM, fill=tk.X, padx=8, pady=2)
        self._startup_var = tk.BooleanVar(value=self.config.get_startup())
        ttk.Checkbutton(bottom, text="Run at Windows startup",
                        variable=self._startup_var,
                        command=self._toggle_startup).pack(side=tk.LEFT)

        self._refresh()

    # ── data helpers ─────────────────────────────────────────────────────────
    def _refresh(self):
        if self._win is None:
            return
        query = self._search_var.get().lower() if hasattr(self, "_search_var") else ""
        self._tree.delete(*self._tree.get_children())
        exps = self.config.get_expansions()
        for trigger, text in sorted(exps.items()):
            if query and query not in trigger.lower() and query not in text.lower():
                continue
            preview = text.replace("\n", "↵").replace("\t", "→")
            if len(preview) > 80:
                preview = preview[:77] + "..."
            self._tree.insert("", tk.END, values=(trigger, preview))
        n = len(exps)
        status = f"{n} expansion{'s' if n != 1 else ''}  |  " \
                 f"{'ENABLED' if self.config.is_enabled() else 'DISABLED'}"
        self._status.set(status)

    def _selected_trigger(self):
        sel = self._tree.selection()
        if not sel:
            return None
        return self._tree.item(sel[0], "values")[0]

    # ── toolbar actions ───────────────────────────────────────────────────────
    def _toggle_enabled(self):
        self.config.set_enabled(self._enabled_var.get())
        if self.on_toggle:
            self.on_toggle()
        self._refresh()

    def _toggle_startup(self):
        self.config.set_startup(self._startup_var.get())

    def _open_folder(self):
        os.startfile(self.config.config_dir)

    def _add(self):
        _ExpansionDialog(self._win, "Add Expansion", "", "", self._on_add_save)

    def _on_add_save(self, trigger, text):
        if not trigger:
            messagebox.showerror("Error", "Trigger cannot be empty.", parent=self._win)
            return
        existing = self.config.get_expansions()
        if trigger in existing:
            if not messagebox.askyesno("Overwrite?",
                                       f'Trigger "{trigger}" already exists. Overwrite?',
                                       parent=self._win):
                return
        self.config.add_or_update(trigger, text)
        self._refresh()

    def _edit(self):
        trigger = self._selected_trigger()
        if not trigger:
            return
        text = self.config.get_expansions().get(trigger, "")
        _ExpansionDialog(self._win, "Edit Expansion", trigger, text,
                         lambda new_t, new_txt: self._on_edit_save(trigger, new_t, new_txt))

    def _on_edit_save(self, old_trigger, new_trigger, text):
        if not new_trigger:
            messagebox.showerror("Error", "Trigger cannot be empty.", parent=self._win)
            return
        self.config.rename_and_update(old_trigger, new_trigger, text)
        self._refresh()

    def _delete(self):
        trigger = self._selected_trigger()
        if not trigger:
            return
        if messagebox.askyesno("Delete", f'Delete trigger "{trigger}"?', parent=self._win):
            self.config.remove(trigger)
            self._refresh()


# ── Add/Edit dialog ────────────────────────────────────────────────────────────

class _ExpansionDialog:
    def __init__(self, parent, title: str, trigger: str, text: str, callback):
        self._callback = callback
        win = tk.Toplevel(parent)
        win.title(title)
        win.geometry("480x320")
        win.resizable(True, True)
        win.grab_set()
        win.transient(parent)

        pad = {"padx": 10, "pady": 4}

        tk.Label(win, text="Trigger (what you type):", anchor=tk.W).pack(
            fill=tk.X, **pad)
        self._trigger_var = tk.StringVar(value=trigger)
        ttk.Entry(win, textvariable=self._trigger_var, font=("Consolas", 11)).pack(
            fill=tk.X, **pad)

        tk.Label(win, text="Expansion (what it becomes):", anchor=tk.W).pack(
            fill=tk.X, **pad)

        text_frame = tk.Frame(win)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        self._text_widget = tk.Text(text_frame, font=("Consolas", 10), wrap=tk.WORD,
                                    height=8, undo=True)
        vsb = ttk.Scrollbar(text_frame, command=self._text_widget.yview)
        self._text_widget.configure(yscrollcommand=vsb.set)
        self._text_widget.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._text_widget.insert("1.0", text)

        hint = tk.Label(win, text="Variables: {{date}}  {{time}}  {{datetime}}",
                        fg="gray", font=("TkDefaultFont", 8))
        hint.pack(anchor=tk.W, padx=10)

        btn_frame = tk.Frame(win)
        btn_frame.pack(fill=tk.X, padx=10, pady=8)
        ttk.Button(btn_frame, text="Save",   command=lambda: self._save(win)).pack(
            side=tk.RIGHT, padx=4)
        ttk.Button(btn_frame, text="Cancel", command=win.destroy).pack(side=tk.RIGHT)

        win.bind("<Control-Return>", lambda _: self._save(win))
        self._trigger_var.set(trigger)
        self._text_widget.mark_set(tk.INSERT, "end")
        self._text_widget.focus()

    def _save(self, win):
        trigger = self._trigger_var.get().strip()
        text    = self._text_widget.get("1.0", tk.END).rstrip("\n")
        win.destroy()
        self._callback(trigger, text)
