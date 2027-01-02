#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
i18n.py — Internacionalización de IPSwitcher
=============================================
Textos en español e inglés y función de traducción ``t()``.

Al importar el módulo se activa el idioma del sistema operativo. La opción
``--lang`` de la línea de comandos permite cambiarlo.

Para añadir un texto, definir la misma clave en ``"es"`` y en ``"en"``.
"""

import locale
import os
import platform

# Traducciones: {idioma: {clave: texto}}
# Los "{}" se rellenan, en orden, con los argumentos de t().

# Idioma usado si el del sistema o el solicitado no está soportado
DEFAULT_LANG = "en"


_STRINGS: dict[str, dict[str, str]] = {
    "es": {
        "title"            : "IP Switcher - Cambio de IP",
        "select_adapter"   : "Adaptador de red:",
        "select_profile"   : "Perfil de IP:",
        "btn_apply"        : "Aplicar",
        "btn_refresh"      : "Actualizar",
        "success"          : "IP aplicada correctamente.",
        "error_root"       : "Esta aplicación requiere privilegios de administrador.",
        "error_load"       : "No se pudo cargar el archivo de perfiles: {}",
        "error_adapter"    : "No se encontró el adaptador: {}",
        "error_profile"    : "No se encontró el perfil: {}",
        "error_apply"      : "Error al aplicar la configuración: {}",
        "no_adapters"      : "No se detectaron adaptadores de red.",
        "list_header"      : "Adaptadores de red disponibles:",
        "profile_applied"  : "Perfil '{}' aplicado al adaptador '{}'.",
        "current_ip"       : "IP actual",
        "new_ip"           : "Nueva IP",
        "mask"             : "Máscara",
        "gateway"          : "Puerta de enlace",
        "destino"          : "IP Destino",
        "log_applying"     : "Aplicando perfil '{}' en adaptador '{}'...",
        "log_success"      : "Configuración aplicada correctamente.",
        "confirm_title"    : "Confirmar cambio",
        "error_ip_in_use"  : "La IP {} ya está asignada al adaptador '{}'.",
        "confirm_msg"      : "¿Aplicar IP {} al adaptador {}?",
        "btn_dhcp_one"     : "DHCP adaptador",
        "btn_dhcp_all"     : "DHCP todos",
        "confirm_dhcp_one" : "¿Pasar {} a DHCP automatico?",
        "confirm_dhcp_all" : "¿Pasar todos los adaptadores a DHCP automatico?",
        "error_timeout"    : "ALARMA TIMEOUT en '{}': {}",
        "st_enabled"       : "Activado",
        "st_disabled"      : "Desactivado",
        "st_unknown"       : "Desconocido",
        "st_no_network"    : "Sin red",
        "st_connected"     : "Conectado",
        "no_privileges"    : "sin privilegios",
        "empty"            : "(vacío)",
        "log_adapters"     : "Adaptadores detectados: {}",
        "log_adapter"      : "Adaptador: {}",
        "log_no_ip"        : "Sin IP detectada en '{}'.",
        "log_dhcp_ok"      : "DHCP aplicado en {}.",
        "warn_no_root"     : "No se pudo elevar a root. La aplicación continuará sin privilegios.",
        "warn_uac"         : "UAC cancelado o error ({}). Continuando sin privilegios.",
        "profiles_list"    : "Perfiles disponibles: {}",
        "cli_description"  : "Cambia la IP de adaptadores de red a partir de perfiles JSON.\nRepositorio: {}",
        "cli_examples"     : "Ejemplos:",
        "cli_name"         : "NOMBRE",
        "cli_key"          : "CLAVE",
        "cli_list"         : "Lista los adaptadores de red disponibles y termina.",
        "cli_adapter"      : "Nombre exacto del adaptador a configurar.",
        "cli_profile"      : 'Clave del perfil: "Línea X / Máquina Y / Equipo Z".',
        "cli_gui"          : "Abre la interfaz gráfica (comportamiento por defecto).",
        "cli_lang"         : "Idioma de la interfaz ({}). Por defecto se detecta del SO.",
        "cli_verbose"      : "Activa mensajes de depuración (nivel DEBUG).",
        "profiles_loaded"  : "Perfiles cargados desde {}",
        "err_deadline"     : "límite de tiempo superado en '{}' (máximo total {} s)",
        "step_check_ip"    : "comprobar IP",
        "step_check_used"  : "comprobar IP en uso",
        "step_dhcp"        : "configurar DHCP",
        "warn_list"        : "No se pudo listar adaptadores (Windows): {}",
        "err_os"           : "Sistema operativo no soportado: {}",
        "err_dhcp_tool"    : "No se encontró nmcli, dhclient ni dhcpcd. Instala NetworkManager: sudo apt install network-manager",
        "err_no_ipv4"      : "Adaptador sin IPv4 activo (deshabilitado o protocolo IPv4 desmarcado)",
        "err_no_lease"     : "DHCP activado, pero sin concesión todavía: {}",
        "err_exec"         : "No se pudo ejecutar {}: {}",
        "err_check_ip"     : "No se pudo comprobar la IP: {}",
        "warn_no_name"     : "Perfil omitido, falta un nombre: {}",
        "warn_bad_ip"      : "Perfil '{}' omitido, IP no válida: '{}'",
        "warn_bad_mask"    : "Perfil '{}' omitido, máscara no válida: '{}'",
        "warn_bad_target"  : "Perfil '{}': IP Destino no válida: '{}'",
        "error_duplicate"  : "Hay perfiles duplicados en ips.json:\n{}\nCorrige los nombres para abrir la aplicación.",      
    },
    "en": {
        "title"            : "IP Switcher - IP Changer",
        "select_adapter"   : "Network adapter:",
        "select_profile"   : "IP profile:",
        "btn_apply"        : "Apply",
        "btn_refresh"      : "Refresh",
        "success"          : "IP applied successfully.",
        "error_root"       : "This application requires administrator privileges.",
        "error_load"       : "Could not load profiles file: {}",
        "error_adapter"    : "Adapter not found: {}",
        "error_profile"    : "Profile not found: {}",
        "error_apply"      : "Error applying configuration: {}",
        "no_adapters"      : "No network adapters detected.",
        "list_header"      : "Available network adapters:",
        "profile_applied"  : "Profile '{}' applied to adapter '{}'.",
        "current_ip"       : "Current IP",
        "new_ip"           : "New IP",
        "mask"             : "Subnet mask",
        "gateway"          : "Gateway",
        "destino"          : "Target IP",
        "log_applying"     : "Applying profile '{}' on adapter '{}'...",
        "log_success"      : "Configuration applied successfully.",
        "confirm_title"    : "Confirm change",
        "error_ip_in_use"  : "IP {} is already assigned to adapter '{}'.",
        "confirm_msg"      : "Apply IP {} to adapter {}?",
        "btn_dhcp_one"     : "DHCP adapter",
        "btn_dhcp_all"     : "DHCP all",
        "confirm_dhcp_one" : "Set {} to automatic DHCP?",
        "confirm_dhcp_all" : "Set all adapters to automatic DHCP?",
        "error_timeout"    : "TIMEOUT ALARM on '{}': {}",
        "st_enabled"       : "Enabled",
        "st_disabled"      : "Disabled",
        "st_unknown"       : "Unknown",
        "st_no_network"    : "No network",
        "st_connected"     : "Connected",
        "no_privileges"    : "no privileges",
        "empty"            : "(empty)",
        "log_adapters"     : "Adapters detected: {}",
        "log_adapter"      : "Adapter: {}",
        "log_no_ip"        : "No IP detected on '{}'.",
        "log_dhcp_ok"      : "DHCP applied on {}.",
        "warn_no_root"     : "Could not elevate to root. The application will continue without privileges.",
        "warn_uac"         : "UAC cancelled or failed ({}). Continuing without privileges.",
        "profiles_list"    : "Available profiles: {}",
        "cli_description"  : "Changes network adapter IPs using JSON profiles.\nRepository: {}",
        "cli_examples"     : "Examples:",
        "cli_name"         : "NAME",
        "cli_key"          : "KEY",
        "cli_list"         : "List available network adapters and exit.",
        "cli_adapter"      : "Exact name of the adapter to configure.",
        "cli_profile"      : 'Profile key: "Linea X / Maquina Y / Equipo Z".',
        "cli_gui"          : "Open the graphical interface (default behaviour).",
        "cli_lang"         : "Interface language ({}). Detected from the OS by default.",
        "cli_verbose"      : "Enable debug messages (DEBUG level).",
        "profiles_loaded"  : "Profiles loaded from {}",
        "err_deadline"     : "time limit exceeded at '{}' (total maximum {} s)",
        "step_check_ip"    : "check IP",
        "step_check_used"  : "check IP in use",
        "step_dhcp"        : "configure DHCP",
        "warn_list"        : "Could not list adapters (Windows): {}",
        "err_os"           : "Unsupported operating system: {}",
        "err_dhcp_tool"    : "nmcli, dhclient and dhcpcd not found. Install NetworkManager: sudo apt install network-manager",
        "err_no_ipv4"      : "Adapter without active IPv4 (disabled or IPv4 protocol unchecked)",
        "err_no_lease"     : "DHCP enabled, but no lease yet: {}",
        "err_exec"         : "Could not run {}: {}",
        "err_check_ip"     : "Could not check the IP: {}",
        "warn_no_name"     : "Profile skipped, missing a name: {}",
        "warn_bad_ip"      : "Profile '{}' skipped, invalid IP: '{}'",
        "warn_bad_mask"    : "Profile '{}' skipped, invalid subnet mask: '{}'",
        "warn_bad_target"  : "Profile '{}': invalid target IP: '{}'",
        "error_duplicate"  : "Duplicate profiles in ips.json:\n{}\nFix the names to open the application.",
    },
}

# Se deriva de _STRINGS: un idioma nuevo solo necesita sus textos
SUPPORTED_LANGS: tuple[str, ...] = tuple(_STRINGS)

# Idioma activo. Se modifica solo mediante set_language()

_active_lang: str = DEFAULT_LANG


def _system_locale() -> str:
    """Devuelve el locale del sistema (p. ej. ``es_ES``), o ``""``."""
    if platform.system() == "Windows":
        import ctypes
        # Idioma en el que Windows muestra su interfaz
        lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return locale.windows_locale.get(lang_id, "")

    # Variables POSIX, por orden de prioridad
    for name in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        value = os.environ.get(name)
        if value:
            return value
    return ""


def detect_language() -> str:
    """
    Devuelve el idioma del sistema si está soportado; si no lo está o no se
    puede detectar, devuelve ``DEFAULT_LANG``.
    """
    try:
        # "es_ES.UTF-8" -> "es"
        lang = _system_locale()[:2].lower()
    except Exception:
        return DEFAULT_LANG
    return lang if lang in SUPPORTED_LANGS else DEFAULT_LANG


def set_language(lang: str) -> None:
    """Activa el idioma ``lang``; si no está soportado, ``DEFAULT_LANG``."""
    global _active_lang
    _active_lang = lang if lang in SUPPORTED_LANGS else DEFAULT_LANG


def get_language() -> str:
    """Devuelve el codigo del idioma activo."""
    return _active_lang


def t(key: str, *args: object) -> str:
    """
    Devuelve el texto de ``key`` en el idioma activo.

    Los argumentos ``args`` rellenan los ``{}`` del texto. Si la clave no
    existe se devuelve la propia clave, para detectar textos sin definir.

    Ejemplos
    --------
    >>> set_language("es")
    >>> t("btn_apply")
    'Aplicar'
    """
    text = _STRINGS[_active_lang].get(key, key)
    if args:
        text = text.format(*args)
    return text


# Idioma inicial según el sistema operativo

set_language(detect_language())
