#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
constants.py — Constantes globales de IPSwitcher
=================================================
Metadatos de la aplicación, rutas, opciones de subproceso y límites de
tiempo. Este módulo no depende de ningún otro módulo del proyecto.
"""

import platform
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Metadatos de la aplicación
# APP_VERSION sigue SemVer y solo se define aquí: los scripts de compilación
# y el workflow la leen de esta línea. Al cambiarla, actualizar CHANGELOG.md.
# ---------------------------------------------------------------------------

APP_NAME    = "IPSwitcher"
APP_VERSION = "1.5.0"
APP_REPO    = "https://github.com/WhiteHornet13/IPSwitcher"

# Rutas de ips.json y assets/
#   _BASE_DIR   : carpeta del ejecutable, o raíz del proyecto.
#   _BUNDLE_DIR : archivos incluidos dentro del ejecutable de PyInstaller.
#                 Desde código fuente coincide con _BASE_DIR.
# Los archivos externos tienen prioridad, para poder editarlos sin recompilar.
# ---------------------------------------------------------------------------

if getattr(sys, "frozen", False):
    _BASE_DIR: Path = Path(sys.executable).resolve().parent
    _BUNDLE_DIR: Path = Path(getattr(sys, "_MEIPASS", _BASE_DIR))
else:
    _BASE_DIR = Path(__file__).resolve().parent.parent
    _BUNDLE_DIR = _BASE_DIR


def _find_profiles_file() -> Path:
    """Devuelve la ruta de ips.json según el orden de prioridad."""
    candidates = [_BASE_DIR / "ips.json"]
    # El paquete .deb instala el ejecutable en /usr/bin y los datos aparte
    if _BASE_DIR == Path("/usr/bin"):
        candidates.append(Path("/usr/share/ipswitcher/ips.json"))

    for path in candidates:
        if path.is_file():
            return path
    return _BUNDLE_DIR / "ips.json"


PROFILES_FILE: Path = _find_profiles_file()
ASSETS_DIR: Path = (
    _BASE_DIR / "assets"
    if (_BASE_DIR / "assets").is_dir()
    else _BUNDLE_DIR / "assets"
)

# ---------------------------------------------------------------------------
# Argumentos extra para subprocess.run()
# En Windows, CREATE_NO_WINDOW evita que netsh, PowerShell, etc. abran una
# consola visible. En otros sistemas no añade ningún argumento.
# ---------------------------------------------------------------------------

_POPEN_FLAGS: dict = (
    {"creationflags": subprocess.CREATE_NO_WINDOW}
    if platform.system() == "Windows"
    else {}
)

# ---------------------------------------------------------------------------
# Límites de tiempo (segundos)
# ---------------------------------------------------------------------------

APPLY_TIMEOUT_S = 5       # total por adaptador al aplicar IP estática
DHCP_TIMEOUT_S = 5        # total por adaptador al activar DHCP
DHCP_RENEW_TIMEOUT_S = 5  # tope de "ipconfig /renew", dentro del anterior
STATUS_TIMEOUT_S = 8      # por comando al consultar estado y red

QUERY_TIMEOUT_S = 5       # consulta de un solo adaptador
LIST_TIMEOUT_S = 10       # consulta de todos los adaptadores


# Retardos de refresco de la GUI (milisegundos)

STATUS_DELAY_MS = 50             # espera a que mainloop() esté en marcha
REFRESH_AFTER_APPLY_MS = 800     # margen para que el sistema registre la IP
REFRESH_AFTER_DHCP_MS = 1500     # margen para que llegue la concesión