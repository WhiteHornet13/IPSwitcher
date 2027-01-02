#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
profiles.py — Perfiles de IP
=============================
Carga ``ips.json`` y convierte su jerarquía en un diccionario plano que
usan la GUI y la CLI.

Formato del archivo::

    {"IPs": {"lineas": [
        {"nombre": "Linea 1", "maquinas": [
            {"nombre": "Maquina 1", "equipos": [
                {"nombre": "Equipo 1",
                 "IP-PC": "192.168.1.10",
                 "Mascara": "255.255.255.0",
                 "IP-Destino": "192.168.1.254"}
            ]}
        ]}
    ]}}

``IP-Destino`` es la IP del equipo al que nos vamos a conectar
"""

import ipaddress
import json
import logging
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

from .constants import APP_NAME, PROFILES_FILE
from .i18n import t

logger = logging.getLogger(APP_NAME)


def load_profiles(path: Path = PROFILES_FILE) -> dict:
    """
    Lee el archivo JSON de perfiles.

    Si no existe, no se puede leer, no está en UTF-8 o no es JSON válido,, registra el error,
    intenta mostrarlo en un diálogo y termina la aplicación.

    Parameters
    ----------
    path : Path, optional
        Ruta del archivo. Por defecto, ``PROFILES_FILE``.

    Returns
    -------
    dict
        Contenido del JSON, sin validar su estructura.

    Raises
    ------
    SystemExit
        Con código 1 si la carga falla.
    """
    if not path.exists():
        msg = t("error_load", str(path))
        logger.error(msg)
        _show_error(msg)
        sys.exit(1)

    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        msg = t("error_load", exc)
        logger.error(msg)
        _show_error(msg)
        sys.exit(1)

    logger.info(t("profiles_loaded", path))
    
    return data



def _is_ipv4(value: object) -> bool:
    """Indica si ``value`` es un texto con una dirección IPv4 válida."""
    if not isinstance(value, str):
        return False
    try:
        ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return True


def _is_netmask(value: object) -> bool:
    """Indica si ``value`` es una máscara IPv4 de unos contiguos, no nula."""
    if not _is_ipv4(value):
        return False
    bits = int(ipaddress.IPv4Address(value))
    inverted = bits ^ 0xFFFFFFFF
    # Con unos contiguos, la inversa tiene la forma 000...0111...1
    return bits != 0 and inverted & (inverted + 1) == 0


def get_flat_profiles(data: dict) -> dict[str, dict]:
    """
    Convierte la jerarquía Línea / Máquina / Equipo en un diccionario plano.

    Parameters
    ----------
    data : dict
        JSON devuelto por :func:`load_profiles`.

    Returns
    Se omiten los equipos sin nombre o con IP o máscara no válidas.
    -------
    dict[str, dict]
        ``{"Linea / Maquina / Equipo": perfil}``, donde cada perfil tiene las
        claves ``ip``, ``mask``, ``destino`` y ``gateway``. Si dos equipos
        generan la misma clave, se conserva el último.
    """
    flat: dict[str, dict] = {}

    for linea in data.get("IPs", {}).get("lineas", []):
        for maquina in linea.get("maquinas", []):
            for equipo in maquina.get("equipos", []):
                names = [i.get("nombre") for i in (linea, maquina, equipo)]
                if not all(isinstance(n, str) and n.strip() for n in names):
                    where = " / ".join(str(n or "?") for n in names)
                    logger.warning(t("warn_no_name", where))
                    continue

                key    = " / ".join(names)
                ip     = equipo.get("IP-PC", "")
                mask   = equipo.get("Mascara", "")
                target = equipo.get("IP-Destino", "")

                if not _is_ipv4(ip):
                    logger.warning(t("warn_bad_ip", key, ip))
                    continue
                if not _is_netmask(mask):
                    logger.warning(t("warn_bad_mask", key, mask))
                    continue
                # Solo informativa: se avisa, pero el perfil sigue siendo útil
                if target and not _is_ipv4(target):
                    logger.warning(t("warn_bad_target", key, target))

                if key in flat:
                    logger.warning(t("warn_duplicate", key))

                flat[key] = {
                    "ip"     : ip,
                    "mask"   : mask,
                    "destino": target,
                    "gateway": "",   # vacio a proposito: evita rutas erroneas
                }

    return flat



def _show_error(message: str) -> None:
    """Muestra el error en un diálogo; no hace nada si no hay entorno gráfico."""
    
    try:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(APP_NAME, message)
        root.destroy()
    except Exception:
        pass
