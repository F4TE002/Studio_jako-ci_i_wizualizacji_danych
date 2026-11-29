"""Wielokrotnie używane elementy interfejsu Tkinter/ttk."""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Protocol

import pandas as pd

NONE_LABEL = "(brak)"


class Notifier(Protocol):
    """Sposób pokazywania komunikatów — w testach podmieniany na atrapę zbierającą komunikaty."""

    def error(self, title: str, message: str) -> None: ...

    def info(self, title: str, message: str) -> None: ...


class MessageBoxNotifier:
    def __init__(self, parent: tk.Misc) -> None:
        self.parent = parent

    def error(self, title: str, message: str) -> None:
        messagebox.showerror(title, message, parent=self.parent)

    def info(self, title: str, message: str) -> None:
        messagebox.showinfo(title, message, parent=self.parent)


def format_value(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)) or value is pd.NA:
        return ""
    if isinstance(value, bool):
        return "tak" if value else "nie"
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


class DataTable(ttk.Frame):
    """Tabela (Treeview) z przewijaniem, wyświetlająca DataFrame."""

    def __init__(self, master: tk.Misc, height: int = 12) -> None:
        super().__init__(master)
        self.tree = ttk.Treeview(self, show="headings", height=height)
        vertical = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def clear(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = ()

    def show(self, frame: pd.DataFrame, index_label: str | None = None, max_rows: int = 200) -> int:
        """Pokazuje pierwsze ``max_rows`` wierszy; zwraca liczbę pokazanych wierszy."""
        self.clear()
        data = frame.head(max_rows)
        columns = ([index_label] if index_label else []) + [str(c) for c in data.columns]
        rows = [
            ([format_value(index)] if index_label else []) + [format_value(v) for v in row]
            for index, row in zip(data.index, data.itertuples(index=False, name=None))
        ]
        self.tree["columns"] = columns
        for position, name in enumerate(columns):
            longest = max([len(name)] + [len(r[position]) for r in rows[:50]])
            self.tree.heading(name, text=name)
            self.tree.column(name, width=min(max(longest * 8 + 16, 60), 320), stretch=False, anchor="w")
        for values in rows:
            self.tree.insert("", "end", values=values)
        return len(data)


class ChoiceBox(ttk.Combobox):
    """Lista wyboru tylko do odczytu, która zachowuje wybór po odświeżeniu, jeśli nadal jest poprawny."""

    def __init__(self, master: tk.Misc, width: int = 24, optional: bool = False) -> None:
        self.variable = tk.StringVar(master)
        super().__init__(master, textvariable=self.variable, state="readonly", width=width)
        self.optional = optional

    def set_choices(self, values: list[str]) -> None:
        options = ([NONE_LABEL] if self.optional else []) + list(values)
        self["values"] = options
        if self.variable.get() not in options:  # poprzedni wybór zniknął (np. nowy plik)
            self.variable.set(options[0] if options else "")

    @property
    def value(self) -> str:
        current = self.variable.get()
        return "" if current == NONE_LABEL else current

    def set_enabled(self, enabled: bool) -> None:
        self.configure(state="readonly" if enabled else "disabled")


class LabeledChoice(ChoiceBox):
    """Lista wyboru pokazująca opisy, a zwracająca wartości techniczne (np. „mediana” → "median")."""

    def __init__(self, master: tk.Misc, labels: dict[str, str], width: int = 24) -> None:
        super().__init__(master, width=width)
        self._labels = labels
        self._values = {label: value for value, label in labels.items()}
        self.set_choices(list(labels.values()))
        self.variable.set(next(iter(labels.values())))

    @property
    def value(self) -> str:
        return self._values.get(self.variable.get(), "")

    def select(self, value: str) -> None:
        self.variable.set(self._labels[value])


def labeled_entry(master: tk.Misc, width: int = 10, default: str = "") -> tuple[ttk.Entry, tk.StringVar]:
    variable = tk.StringVar(master, value=default)
    return ttk.Entry(master, textvariable=variable, width=width), variable
