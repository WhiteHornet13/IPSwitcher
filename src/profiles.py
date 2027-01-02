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
from pathlib import Path
from typing import Optional, TypedDict

from .constants import APP_NAME, PROFILES_FILE
from .i18n import t

logger = logging.getLogger(APP_NAME)

# Campos de ips.json
_F_ROOT     = "IPs"
_F_LINES    = "lineas"
_F_MACHINES = "maquinas"
_F_DEVICES  = "equipos"
_F_NAME     = "nombre"
_F_IP       = "IP-PC"
_F_MASK     = "Mascara"
_F_TARGET   = "IP-Destino"

# Separador de la clave "Línea / Máquina / Equipo" (también se usa en --profile)
_KEY_SEPARATOR = " / "

class Profile(TypedDict):
    """Configuración de red de un equipo."""

    ip: str        # IP que se asigna al adaptador
    mask: str      # máscara de subred
    destino: str   # IP del equipo al que se conecta (informativa)
    gateway: str   # puerta de enlace; vacía para no modificar rutas

class ProfilesError(RuntimeError):
    """No se pudo cargar el archivo de perfiles."""

def load_profiles(path: Path = PROFILES_FILE) -> dict:
    """
    Lee el archivo JSON de perfiles.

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
    ProfilesError
        Si no existe, no se puede leer, no está en UTF-8 o no es JSON válido.
    """
    if not path.exists():
        raise ProfilesError(t("error_load", path))

    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    # ValueError abarca JSON no válido y codificación distinta de UTF-8
    except (OSError, ValueError) as exc:
        raise ProfilesError(t("error_load", exc)) from exc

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


def get_flat_profiles(
    data: dict, warnings: Optional[list[str]] = None
) -> dict[str, Profile]:
    """
    Convierte la jerarquía Línea / Máquina / Equipo en un diccionario plano.

    Parameters
    ----------
    data : dict
        JSON devuelto por :func:`load_profiles`.
    warnings : list[str], optional
        Si se indica, recibe los avisos para mostrarlos en la interfaz.

    Returns
    -------
    dict[str, Profile]
        ``{"Linea / Maquina / Equipo": perfil}``. Se omiten los equipos sin
        nombre o con IP o máscara no válidas.

    Raises
    ------
    ProfilesError
        Si dos equipos generan la misma clave.
    """
    def warn(message: str) -> None:
        logger.warning(message)
        if warnings is not None:
            warnings.append(message)

    flat: dict[str, Profile] = {}
    seen: set[str] = set()
    duplicates: list[str] = []

    for linea in data.get(_F_ROOT, {}).get(_F_LINES, []):
        for maquina in linea.get(_F_MACHINES, []):
            for equipo in maquina.get(_F_DEVICES, []):
                names = [i.get(_F_NAME) for i in (linea, maquina, equipo)]
                if not all(isinstance(n, str) and n.strip() for n in names):
                    where = _KEY_SEPARATOR.join(str(n or "?") for n in names)
                    warn(t("warn_no_name", where))
                    continue

                key    = _KEY_SEPARATOR.join(names)
                # Se comprueba antes de validar IP y máscara: un nombre
                # repetido es un error aunque uno de los dos esté incompleto
                if key in seen:
                    duplicates.append(key)
                    continue
                seen.add(key)
                ip     = equipo.get(_F_IP, "")
                mask   = equipo.get(_F_MASK, "")
                target = equipo.get(_F_TARGET, "")

                if not _is_ipv4(ip):
                    warn(t("warn_bad_ip", key, ip))
                    continue
                if not _is_netmask(mask):
                    warn(t("warn_bad_mask", key, mask))
                    continue
                # Solo informativa: se avisa, pero el perfil sigue siendo útil
                if target and not _is_ipv4(target):
                    warn(t("warn_bad_target", key, target))

                flat[key] = {
                    "ip"     : ip,
                    "mask"   : mask,
                    "destino": target,
                    "gateway": "",   # vacio a proposito: evita rutas erroneas
                }

    if duplicates:
        # dict.fromkeys quita repetidos y conserva el orden
        names_list = "\n".join(dict.fromkeys(duplicates))
        raise ProfilesError(t("error_duplicate", names_list))

    return flat



