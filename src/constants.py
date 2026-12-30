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
# APP_VERSION sigue SemVer. Al cambiarla, actualizar también los scripts de
# compilación, .github/workflows/compilar.yml y CHANGELOG.md.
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