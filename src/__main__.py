#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
__main__.py — Arranque de IPSwitcher
=====================================
Lee los argumentos, carga los perfiles y ejecuta uno de estos modos:

- ``--list``: lista los adaptadores.
- ``--adapter`` y ``--profile``: aplica un perfil (requiere privilegios).
- En cualquier otro caso: abre la interfaz gráfica.

Desde el código fuente se ejecuta con ``python3 main.py`` o
``python3 -m src``.
"""

import argparse
import logging
import sys
import tkinter as tk
from tkinter import messagebox

from .cli import build_parser, cli_apply, cli_list
from .constants import APP_NAME
from .i18n import set_language, t
from .network import get_network_adapters
from .privileges import check_privileges, relaunch_as_admin
from .profiles import ProfilesError, get_flat_profiles, load_profiles


def _setup_logging(verbose: bool = False) -> None:
    """Configura el log: nivel DEBUG si ``verbose``; si no, INFO."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(asctime)s] %(levelname)s - %(message)s",
        datefmt="%H:%M:%S",
    )


def _show_error(message: str) -> None:
    """Muestra el error en un diálogo; no hace nada si no hay entorno gráfico."""
    try:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(APP_NAME, message)
        root.destroy()
    except tk.TclError:
        pass

def main() -> None:
    """Punto de entrada de la aplicación."""
    lang_parser = argparse.ArgumentParser(add_help=False)
    lang_parser.add_argument("--lang")
    lang = lang_parser.parse_known_args()[0].lang
    if lang:
        set_language(lang)

    args = build_parser().parse_args()

    _setup_logging(verbose=args.verbose)
    logger = logging.getLogger(APP_NAME)

    load_warnings: list[str] = []
    try:
        profiles = get_flat_profiles(load_profiles(), load_warnings)
    except ProfilesError as exc:
        logger.error(exc)
        # El diálogo solo tiene sentido si se iba a abrir la ventana
        if not (args.list or (args.adapter and args.profile)):
            _show_error(str(exc))
        sys.exit(1)

    if args.list:
        cli_list(get_network_adapters())
        sys.exit(0)

    if args.adapter and args.profile:
        if not check_privileges():
            logger.error(t("error_root"))
            sys.exit(1)
        cli_apply(args.adapter, args.profile, profiles)
        sys.exit(0)

    # Modo GUI: sin privilegios, se intenta relanzar con ellos
    if not check_privileges():
        relaunch_as_admin()

    root = tk.Tk()

    # La GUI se importa solo cuando se va a usar
    from .gui import IPSwitcherGUI  # noqa: PLC0415

    IPSwitcherGUI(root, profiles, load_warnings)
    root.mainloop()


if __name__ == "__main__":
    main()
