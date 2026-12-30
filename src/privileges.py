#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
privileges.py — Privilegios de administrador
=============================================
Comprueba si la aplicación tiene privilegios elevados y permite relanzarla
con ellos: ``pkexec`` o ``sudo`` en Linux y el diálogo UAC en Windows.
"""

import logging
import os
import platform
import shutil
import sys
from pathlib import Path

from .constants import APP_NAME
from .i18n import t

logger = logging.getLogger(APP_NAME)

_OS = platform.system()


def check_privileges() -> bool:
    """
    Indica si el proceso es Administrador (Windows) o root (Linux).

    En Windows devuelve ``False`` si no se puede comprobar.
    """
    if _OS == "Windows":
        try:
            import ctypes
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    else:
        return os.geteuid() == 0


def relaunch_as_admin() -> None:
    """
    Relanza la aplicación con privilegios elevados.

    En Linux el proceso actual se sustituye por ``pkexec`` (o por ``sudo``
    si ``pkexec`` no está disponible). Si se cancela la autenticación, la
    aplicación se cierra.

    En Windows, si se acepta el diálogo UAC, termina el proceso actual; si
    se cancela, la función retorna y la aplicación sigue sin privilegios.
    """
    logger.debug("sys.executable : %s", sys.executable)
    logger.debug("sys.argv       : %s", sys.argv)
    logger.debug("frozen         : %s", getattr(sys, "frozen", False))

    if _OS == "Linux":
        _relaunch_linux()
    elif _OS == "Windows":
        _relaunch_windows()



def _relaunch_linux() -> None:
    """Sustituye el proceso actual por una copia elevada."""
    # Con PyInstaller, sys.executable ya es la aplicación; no se repite la ruta
    if getattr(sys, "frozen", False):
        target = [str(Path(sys.executable).resolve())]
    else:
        target = [sys.executable, str(Path(sys.argv[0]).resolve())]

    extra_args = sys.argv[1:]

    pkexec = shutil.which("pkexec")
    if pkexec:
        try:
            # pkexec limpia el entorno: se pasan las variables gráficas con env
            os.environ.setdefault("DISPLAY", ":0")
            os.execvp(pkexec, [
                pkexec, "--keep-cwd", "env",
                "DISPLAY={}".format(os.environ.get("DISPLAY", ":0")),
                "XAUTHORITY={}".format(os.environ.get("XAUTHORITY", "")),
            ] + target + extra_args)
        except OSError as exc:
            logger.debug("pkexec fallo: %s", exc)

    sudo = shutil.which("sudo")
    if sudo:
        try:
            os.execvp(sudo, [sudo, "-E"] + target + extra_args)
        except OSError as exc:
            logger.debug("sudo fallo: %s", exc)

    logger.warning(
        "No se pudo elevar a root. "
        "La aplicacion continuara sin privilegios."
    )


def _relaunch_windows() -> None:
    """Lanza una instancia elevada mediante UAC y cierra la actual."""
    import ctypes

    exe    = sys.executable if not getattr(sys, "frozen", False) else sys.argv[0]
    params = " ".join('"{}"'.format(a) for a in sys.argv[1:])

    ret = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", exe, params, None, 1
    )
    if ret > 32:
        # ShellExecuteW devuelve un valor mayor que 32 si tiene éxito
        sys.exit(0)
    else:
        logger.warning(
            "UAC cancelado o error (%s). Continuando sin privilegios.", ret
        )
