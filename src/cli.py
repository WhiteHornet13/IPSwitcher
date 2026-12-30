#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cli.py — Línea de comandos
===========================
Define los argumentos de IPSwitcher y las acciones sin interfaz gráfica.

Ejemplos::

    python3 main.py --list
    sudo python3 main.py --adapter eth0 --profile "Linea 7 / Bobinadora / PLC Perini"
"""

import argparse
import logging
import sys

from .constants import APP_NAME, APP_VERSION
from .i18n import t
from .network import apply_profile, get_network_adapters

logger = logging.getLogger(APP_NAME)


def build_parser() -> argparse.ArgumentParser:
    """Devuelve el parser de argumentos de IPSwitcher."""
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=(
            "Cambia la IP de adaptadores de red a partir de perfiles JSON.\n"
            "Repositorio: https://github.com/WhiteHornet13/IPSwitcher"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Ejemplos:\n"
            "  ipswitcher --list\n"
            '  ipswitcher --adapter eth0 --profile "Linea 7 / Bobinadora / PLC Perini"\n'
            "  ipswitcher --gui\n"
            "  ipswitcher --lang en --adapter eth0 --profile \"Linea 9 / Tubera / Simotion\"\n"
        ),
    )

    parser.add_argument(
        "--list",
        action="store_true",
        help="Lista los adaptadores de red disponibles y termina.",
    )
    parser.add_argument(
        "--adapter",
        metavar="NOMBRE",
        help="Nombre exacto del adaptador a configurar.",
    )
    parser.add_argument(
        "--profile",
        metavar="CLAVE",
        help='Clave del perfil: "Linea X / Maquina Y / Equipo Z".',
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Abre la interfaz grafica (comportamiento por defecto).",
    )
    parser.add_argument(
        "--lang",
        choices=["es", "en"],
        help="Idioma de la interfaz (es / en). Por defecto se detecta del SO.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Activa mensajes de depuracion (nivel DEBUG).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="{} {}".format(APP_NAME, APP_VERSION),
    )

    return parser


def cli_list(adapters: list[str]) -> None:
    """Imprime numerados los adaptadores, o un aviso si no hay ninguno."""
    print(t("list_header"))
    if not adapters:
        print("  " + t("no_adapters"))
    else:
        for i, adapter in enumerate(adapters, start=1):
            print("  {:2}. {}".format(i, adapter))


def cli_apply(
    adapter: str,
    profile_key: str,
    profiles: dict[str, dict],
) -> None:
    """
    Aplica un perfil a un adaptador.

    Parameters
    ----------
    adapter : str
        Nombre exacto del adaptador.
    profile_key : str
        Clave ``"Linea / Maquina / Equipo"``.
    profiles : dict[str, dict]
        Perfiles devueltos por :func:`~src.profiles.get_flat_profiles`.

    Raises
    ------
    SystemExit
        Con código 1 si el adaptador o el perfil no existen, o si falla la
        aplicación.
    """
    available = get_network_adapters()
    if adapter not in available:
        logger.error(t("error_adapter", adapter))
        sys.exit(1)

    if profile_key not in profiles:
        logger.error(t("error_profile", profile_key))
        logger.info("Perfiles disponibles: %s", list(profiles.keys()))
        sys.exit(1)

    try:
        apply_profile(adapter, profiles[profile_key])
        print(t("profile_applied", profile_key, adapter))
    except RuntimeError as exc:
        logger.error(t("error_apply", exc))
        sys.exit(1)
