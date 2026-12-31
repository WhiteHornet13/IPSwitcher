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

# ---------------------------------------------------------------------------
# Ruta base, donde se buscan ips.json y assets/
#   - Compilado con PyInstaller (frozen): carpeta del ejecutable.
#   - Ejecutado desde código fuente: raíz del proyecto.
# ---------------------------------------------------------------------------

if getattr(sys, "frozen", False):
    _BASE_DIR: Path = Path(sys.executable).parent
else:
    _BASE_DIR = Path(__file__).resolve().parent.parent

PROFILES_FILE: Path = _BASE_DIR / "ips.json"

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