#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
styles.py — Colores y estilos de la interfaz
=============================================
Tema oscuro: define la paleta ``COLORS`` y los estilos ttk.
"""

import tkinter as tk
from tkinter import ttk

# Paleta de colores, compartida con app.py

COLORS: dict[str, str] = {
    "bg"       : "#1a1d2e",   # fondo principal (azul noche)
    "panel"    : "#252840",   # fondo de paneles y comboboxes
    "accent"   : "#00d4ff",   # cian: botón principal, títulos y datos
    "accent2"  : "#7c3aed",   # violeta: botones DHCP, selección y hover
    "text"     : "#e2e8f0",   # texto principal
    "text_dim" : "#64748b",   # texto secundario / etiquetas
    "success"  : "#22c55e",   # verde: operacion correcta
    "error"    : "#ef4444",   # rojo: error
    "warning"  : "#f59e0b",   # naranja: advertencia
    "border"   : "#334155",   # borde sutil
}


def configure_styles(root: tk.Tk) -> None:
    """
    Configura los estilos ttk y las opciones globales de ``root``.

    Debe llamarse antes de crear los widgets.
    """
    style = ttk.Style(root)
    style.theme_use("clam")
    c = COLORS

    # Marcos
    style.configure("App.TFrame",   background=c["bg"])
    style.configure("Panel.TFrame", background=c["panel"])

    # Etiquetas
    style.configure(
        "App.TLabel",
        background=c["bg"],
        foreground=c["text"],
        font=("DejaVu Sans Mono", 10),
    )
    style.configure(
        "Title.TLabel",
        background=c["bg"],
        foreground=c["accent"],
        font=("DejaVu Sans Mono", 16, "bold"),
    )
    style.configure(
        "Dim.TLabel",
        background=c["panel"],
        foreground=c["text_dim"],
        font=("DejaVu Sans Mono", 9),
    )
    style.configure(
        "Info.TLabel",
        background=c["panel"],
        foreground=c["accent"],
        font=("DejaVu Sans Mono", 10, "bold"),
    )

    # Desplegables
    style.configure(
        "App.TCombobox",
        fieldbackground=c["panel"],
        background=c["accent"],
        foreground=c["text"],
        selectbackground=c["accent2"],
        selectforeground=c["text"],
        insertcolor=c["text"],
        font=("DejaVu Sans Mono", 10),
    )
    style.map(
        "App.TCombobox",
        fieldbackground=[("readonly", c["panel"]), ("disabled", c["bg"])],
        foreground=[("readonly", c["text"]),        ("disabled", c["text_dim"])],
        selectbackground=[("readonly", c["accent2"])],
        selectforeground=[("readonly", c["text"])],
        background=[("readonly", c["accent"]),      ("active", c["accent2"])],
    )

    # La lista desplegable es un Listbox de Tk y no usa estilos ttk
    root.option_add("*TCombobox*Listbox.background",       c["panel"])
    root.option_add("*TCombobox*Listbox.foreground",       c["text"])
    root.option_add("*TCombobox*Listbox.selectBackground", c["accent2"])
    root.option_add("*TCombobox*Listbox.selectForeground", c["text"])
    # Fuente como tupla: como texto se veían mal las tildes en Ubuntu 24.04
    root.option_add("*TCombobox*Listbox.font", ("DejaVu Sans", 10))

    # Botón aplicar
    style.configure(
        "Apply.TButton",
        background=c["accent"],
        foreground=c["bg"],
        font=("DejaVu Sans Mono", 11, "bold"),
        padding=(20, 8),
        relief="flat",
    )
    style.map(
        "Apply.TButton",
        background=[("active", c["accent2"]), ("pressed", c["accent2"])],
        foreground=[("active", c["text"]),    ("pressed", c["text"])],
    )

    # Barra de desplazamiento del log
    style.configure(
        "Log.Vertical.TScrollbar",
        background=c["border"],
        troughcolor=c["panel"],
        bordercolor=c["panel"],
        darkcolor=c["border"],
        lightcolor=c["border"],
        arrowcolor=c["text"],
        arrowsize=14,
        gripcount=0,
    )
    # "disabled" es el estado cuando todo el texto cabe en pantalla
    style.map(
        "Log.Vertical.TScrollbar",
        background=[("disabled", c["panel"]), ("active", c["accent2"])],
        arrowcolor=[("disabled", c["text_dim"])],
    )
