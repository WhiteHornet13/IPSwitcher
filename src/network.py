#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
network.py — Operaciones de red de IPSwitcher
=============================================
Encapsula toda la logica de sistema relacionada con la red:

- Deteccion de adaptadores de red (Linux / Windows).
- Consulta del hardware de cada adaptador.
- Aplicacion de configuracion IP estatica (iproute2 en Linux, netsh en Windows).
- Configuracion de DHCP automatico.

Dependencias del sistema
------------------------
Linux  : iproute2 (``ip``), udevadm, dhclient o dhcpcd.
Windows: netsh, ipconfig, PowerShell/WMI.
"""

import logging
import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from .constants import APP_NAME, _POPEN_FLAGS
from .i18n import t

logger = logging.getLogger(APP_NAME)

# Sistema operativo detectado una sola vez al importar el modulo
_OS = platform.system()


# ===========================================================================
# Deteccion de adaptadores
# ===========================================================================

def get_network_adapters() -> list[str]:
    """
    Devuelve la lista de nombres de adaptadores de red activos en el sistema.

    Linux  : Lee ``/sys/class/net`` excluyendo la interfaz de loopback ``lo``.
    Windows: Parsea la salida de ``netsh interface show interface``.

    Returns
    -------
    list[str]
        Lista ordenada alfabeticamente. Puede estar vacia si no se detectan
        adaptadores o el sistema operativo no esta soportado.
    """
    adapters: list[str] = []

    if _OS == "Linux":
        net_path = Path("/sys/class/net")
        if net_path.exists():
            adapters = [
                iface.name
                for iface in net_path.iterdir()
                if iface.name != "lo"
            ]

    elif _OS == "Windows":
        try:
            result = subprocess.run(
                ["netsh", "interface", "show", "interface"],
                capture_output=True, text=True, timeout=10, **_POPEN_FLAGS,
            )
            lines = [l for l in result.stdout.splitlines() if l.strip()]
            for line in lines[2:]:   # salta cabecera y separador de guiones
                parts = line.split()
                if len(parts) >= 4:
                    adapters.append(" ".join(parts[3:]))
        except (subprocess.SubprocessError, FileNotFoundError) as exc:
            logger.warning("No se pudo listar adaptadores (Windows): %s", exc)

    else:
        logger.warning("Sistema operativo no soportado: %s", _OS)

    return sorted(adapters)


# ===========================================================================
# Deteccion de hardware de adaptadores
# ===========================================================================

def get_adapter_hardware(adapter: str, _cache: Optional[dict] = None) -> str:
    """
    Devuelve una descripcion del hardware asociado a un adaptador de red.

    Linux  : Lee ``ID_MODEL_FROM_DATABASE`` / ``ID_MODEL`` de udevadm.
             Fallback al nombre del driver en
             ``/sys/class/net/<iface>/device/driver``.
    Windows: Usa el diccionario pre-cargado ``_cache`` generado por
             :func:`get_all_adapter_hardware` para evitar un proceso
             PowerShell por cada adaptador. Si no hay cache realiza una
             consulta individual (mas lenta).

    Parameters
    ----------
    adapter : str
        Nombre del adaptador (ej: ``'eth0'``, ``'Ethernet'``).
    _cache : dict, optional
        En Windows, dict ``{nombre_adaptador: descripcion}`` pre-cargado.
        Si es ``None`` se realiza la consulta individual.

    Returns
    -------
    str
        Descripcion del hardware o cadena vacia si no se pudo determinar.
    """
    if _OS == "Linux":
        try:
            result = subprocess.run(
                ["udevadm", "info", "--query=property",
                 "--path=/sys/class/net/{}".format(adapter)],
                capture_output=True, text=True, timeout=5, **_POPEN_FLAGS,
            )
            for line in result.stdout.splitlines():
                if line.startswith("ID_MODEL_FROM_DATABASE="):
                    return line.split("=", 1)[1].strip()
                if line.startswith("ID_MODEL="):
                    return line.split("=", 1)[1].strip()
        except Exception:
            pass

        driver_path = Path("/sys/class/net/{}/device/driver".format(adapter))
        if driver_path.is_symlink():
            return "drv:{}".format(Path(os.readlink(str(driver_path))).name)

        type_path = Path("/sys/class/net/{}/type".format(adapter))
        if type_path.exists():
            return "(virtual)"

    elif _OS == "Windows":
        if _cache is not None:
            return _cache.get(adapter, "")
        # Fallback individual si se llama sin cache
        try:
            script = (
                "Get-WmiObject Win32_NetworkAdapter | "
                "Where-Object {{ $_.NetConnectionID -eq '{name}' }} | "
                "Select-Object -ExpandProperty Name"
            ).format(name=adapter.replace("'", "''"))
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                capture_output=True, text=True, timeout=5, **_POPEN_FLAGS,
            )
            lines = result.stdout.strip().splitlines()
            if lines:
                return lines[0].strip()
        except Exception:
            pass

    return ""


def get_all_adapter_hardware() -> dict[str, str]:
    """
    Consulta el hardware de TODOS los adaptadores en una sola operacion.

    Linux  : Llama a :func:`get_adapter_hardware` por cada interfaz
             (udevadm es rapido y no abre ventana de consola).
    Windows: Una sola llamada PowerShell/WMI que devuelve todos los
             adaptadores serializados como JSON, evitando el parpadeo de
             consola que causaria un proceso por cada interfaz.

    Returns
    -------
    dict[str, str]
        ``{nombre_adaptador: descripcion_hardware}``.
        Diccionario vacio si la consulta falla.
    """
    result_map: dict[str, str] = {}

    if _OS == "Linux":
        for iface in get_network_adapters():
            hw = get_adapter_hardware(iface)
            if hw:
                result_map[iface] = hw

    elif _OS == "Windows":
        try:
            script = (
                "Get-WmiObject Win32_NetworkAdapter | "
                "Where-Object { $_.NetConnectionID -ne $null } | "
                "Select-Object NetConnectionID, Name | "
                "ConvertTo-Json -Compress"
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                capture_output=True, text=True, timeout=10, **_POPEN_FLAGS,
            )
            raw = proc.stdout.strip()
            if raw:
                import json
                parsed = json.loads(raw)
                # PowerShell devuelve objeto unico (no array) si hay 1 sola NIC
                if isinstance(parsed, dict):
                    parsed = [parsed]
                for entry in parsed:
                    cid  = (entry.get("NetConnectionID") or "").strip()
                    name = (entry.get("Name") or "").strip()
                    if cid and name:
                        result_map[cid] = name
        except Exception as exc:
            logger.debug("get_all_adapter_hardware (Windows) fallo: %s", exc)

    return result_map


def get_current_ip(adapter: str) -> str:
    """
    Consulta la direccion IP actualmente asignada a un adaptador de red.

    Linux  : ``ip -o -4 addr show dev <adapter>``
    Windows: Parsea la salida de ``ipconfig`` buscando el bloque del adaptador.

    Parameters
    ----------
    adapter : str
        Nombre real del adaptador (sin etiqueta de hardware).

    Returns
    -------
    str
        Direccion IPv4 o cadena vacia si no se pudo determinar.
    """
    ip = ""
    try:
        if _OS == "Linux":
            result = subprocess.run(
                ["ip", "-o", "-4", "addr", "show", "dev", adapter],
                capture_output=True, text=True, **_POPEN_FLAGS,
            )
            for line in result.stdout.splitlines():
                parts = line.split()
                if len(parts) >= 4:
                    ip = parts[3].split("/")[0]
                    break

        elif _OS == "Windows":
            # No se usa -InterfaceAlias porque trata el valor como wildcard:
            # nombres como "LAN [X1 P1]" no coinciden ([ ] son una clase de
            # caracteres). Se filtra con -eq, que compara el texto literal
            # (sin distinguir mayusculas). Las llaves van duplicadas porque
            # el script pasa por str.format().
            script = (
                "Get-NetIPAddress"
                " -AddressFamily IPv4"
                " -ErrorAction SilentlyContinue"
                " | Where-Object {{ $_.InterfaceAlias -eq '{name}'"
                " -and $_.IPAddress -notlike '169.254.*' }}"
                " | Select-Object -ExpandProperty IPAddress"
            ).format(name=adapter.replace("'", "''"))
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", script],
                capture_output=True, text=True, timeout=5, **_POPEN_FLAGS,
            )
            lines = [l.strip() for l in result.stdout.splitlines() if l.strip()]
            if lines:
                ip = lines[0]
    
    except Exception as exc:
        logger.debug("get_current_ip(%s) fallo: %s", adapter, exc)

    logger.debug("get_current_ip(%s) -> %r", adapter, ip)
    return ip

    return ip


# ===========================================================================
# Aplicacion de configuracion IP
# ===========================================================================

def apply_profile(adapter: str, profile: dict) -> None:
    """
    Aplica una configuracion IP estatica a un adaptador de red.

    Delega en :func:`_apply_linux` o :func:`_apply_windows` segun el SO.

    Parameters
    ----------
    adapter : str
        Nombre del adaptador de red.
    profile : dict
        Diccionario con claves ``'ip'``, ``'mask'`` y ``'gateway'``.

    Raises
    ------
    RuntimeError
        Si el comando subyacente falla o el SO no esta soportado.
    """
    ip      = profile["ip"]
    mask    = profile["mask"]
    gateway = profile.get("gateway", "").strip()

    logger.info(
        t("log_applying", "{}/{}/{}".format(ip, mask, gateway), adapter)
    )

    if _OS == "Linux":
        _apply_linux(adapter, ip, mask, gateway)
    elif _OS == "Windows":
        _apply_windows(adapter, ip, mask, gateway)
    else:
        raise RuntimeError("Sistema operativo no soportado: {}".format(_OS))

    logger.info(t("log_success"))


def set_dhcp(adapter: str) -> None:
    """
    Configura un adaptador para obtener IP por DHCP automaticamente.

    Equivale a marcar "Obtener direccion IP automaticamente" y desmarcar
    "Usar la siguiente direccion IP" en el panel de red del sistema.

    Linux  : Usa ``nmcli`` (NetworkManager, Ubuntu 20.04+) como primera
             opcion, operando sobre el dispositivo para no depender del
             nombre exacto del perfil de conexion. Si NetworkManager no
             esta disponible usa ``dhclient`` y luego ``dhcpcd`` como
             fallback para distribuciones sin NM.
    Windows: ``netsh interface ip set address source=dhcp`` seguido de
             ``netsh interface ip set dns source=dhcp`` para limpiar
             tambien el DNS estatico si lo hubiera.

    Parameters
    ----------
    adapter : str
        Nombre del adaptador de red.

    Raises
    ------
    RuntimeError
        Si no hay cliente DHCP disponible, el comando falla o el SO no
        esta soportado.
    """
    if _OS == "Linux":
        if shutil.which("nmcli"):
            _set_dhcp_nmcli(adapter)
        elif shutil.which("dhclient"):
            subprocess.run(
                ["ip", "addr", "flush", "dev", adapter],
                capture_output=True, **_POPEN_FLAGS,
            )
            _run(["dhclient", "-r", adapter])
            _run(["dhclient", adapter])
        elif shutil.which("dhcpcd"):
            subprocess.run(
                ["ip", "addr", "flush", "dev", adapter],
                capture_output=True, **_POPEN_FLAGS,
            )
            _run(["dhcpcd", adapter])
        else:
            raise RuntimeError(
                "No se encontro nmcli, dhclient ni dhcpcd. "
                "Instala NetworkManager: sudo apt install network-manager"
            )

    elif _OS == "Windows":
        _set_dhcp_windows(adapter)

    else:
        raise RuntimeError("Sistema operativo no soportado: {}".format(_OS))


def _set_dhcp_nmcli(adapter: str) -> None:
    """
    Activa DHCP en un adaptador mediante NetworkManager (nmcli).

    Estrategia
    ----------
    1. Obtiene el nombre del perfil de conexion activo del dispositivo.
       Si el dispositivo no tiene perfil activo crea uno temporal.
    2. Modifica ese perfil para que use DHCP (ipv4.method=auto) y borra
       la IP estatica, gateway y DNS fijos.
    3. Desactiva y reactiva la conexion para que NM aplique los cambios
       y solicite una concesion DHCP al servidor.

    Parameters
    ----------
    adapter : str
        Nombre del dispositivo de red (ej: ``'eth0'``, ``'enp3s0'``).

    Raises
    ------
    RuntimeError
        Si ningun comando nmcli tiene exito.
    """
    # --- 1. Obtener el perfil activo del dispositivo ----------------------
    result = subprocess.run(
        ["nmcli", "-t", "-f", "GENERAL.CONNECTION", "dev", "show", adapter],
        capture_output=True, text=True, **_POPEN_FLAGS,
    )
    connection_name = ""
    for line in result.stdout.splitlines():
        # Formato terse: "GENERAL.CONNECTION:nombre-del-perfil"
        if line.startswith("GENERAL.CONNECTION:"):
            connection_name = line.split(":", 1)[1].strip()
            break

    if not connection_name or connection_name == "--":
        # Sin perfil activo: pedir a NM que conecte el dispositivo.
        # NM creara un perfil automatico con DHCP.
        _run(["nmcli", "dev", "connect", adapter])
        return

    # --- 2. Modificar el perfil para DHCP ---------------------------------
    _run([
        "nmcli", "con", "modify", connection_name,
        "ipv4.method",    "auto",
        "ipv4.addresses", "",
        "ipv4.gateway",   "",
        "ipv4.dns",       "",
    ])

    # --- 3. Ciclo down/up para aplicar cambios ----------------------------
    subprocess.run(
        ["nmcli", "con", "down", connection_name],
        capture_output=True, **_POPEN_FLAGS,
    )
    _run(["nmcli", "con", "up", connection_name, "ifname", adapter])


def _set_dhcp_windows(adapter: str) -> None:
    """
    Activa DHCP en un adaptador Windows de forma robusta.

    ``netsh ... source=dhcp`` falla con "DHCP ya esta habilitado" cuando el
    flag DHCP de la interfaz esta desincronizado respecto a la configuracion
    real (adaptador pasado a manual desde el panel de red). Equivale al
    boton "Aceptar" del dialogo de propiedades IPv4: reescribe la
    configuracion completa de la interfaz.

    Pasos (PowerShell):
    1. Localiza la interfaz por ``ifIndex`` (comparacion literal con -eq;
       ``-Name``/``-InterfaceAlias`` interpretan ``[ ]`` como wildcard).
    2. Fuerza ``-Dhcp Enabled`` en la interfaz IPv4.
    3. Elimina gateway por defecto e IPs de origen ``Manual``.
    4. Restablece los servidores DNS a automaticos.
    5. Renueva la concesion con ``ipconfig /renew``.

    Parameters
    ----------
    adapter : str
        Nombre del adaptador (``NetConnectionID``).

    Raises
    ------
    RuntimeError
        Si PowerShell falla o se agota el tiempo de espera.
    """
    # Se usa un marcador en lugar de str.format() para no duplicar llaves
    script = (
        "$ErrorActionPreference = 'Stop';"
        "$idx = (Get-NetAdapter | Where-Object { $_.Name -eq '__NAME__' })"
        ".ifIndex;"
        "if (-not $idx) { throw 'Adaptador no encontrado: __NAME__' };"
        "Set-NetIPInterface -InterfaceIndex $idx -AddressFamily IPv4"
        " -Dhcp Enabled;"
        "Get-NetRoute -InterfaceIndex $idx -AddressFamily IPv4"
        " -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue"
        " | Remove-NetRoute -Confirm:$false -ErrorAction SilentlyContinue;"
        "Get-NetIPAddress -InterfaceIndex $idx -AddressFamily IPv4"
        " -ErrorAction SilentlyContinue"
        " | Where-Object { $_.PrefixOrigin -eq 'Manual' }"
        " | Remove-NetIPAddress -Confirm:$false -ErrorAction SilentlyContinue;"
        "Set-DnsClientServerAddress -InterfaceIndex $idx"
        " -ResetServerAddresses;"
    ).replace("__NAME__", adapter.replace("'", "''"))

    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, text=True, timeout=30, **_POPEN_FLAGS,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())

        # Renovar la concesion; un fallo aqui no es critico (el adaptador ya
        # esta en DHCP y obtendra IP por si solo), por eso se ignora.
        subprocess.run(
            ["ipconfig", "/renew", adapter],
            capture_output=True, timeout=45, **_POPEN_FLAGS,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Tiempo de espera agotado: {}".format(exc))
    except FileNotFoundError as exc:
        raise RuntimeError("PowerShell no disponible: {}".format(exc))


# ===========================================================================
# Helpers privados
# ===========================================================================

def _run(cmd: list[str]) -> None:
    """
    Ejecuta un comando del sistema y lanza ``RuntimeError`` si falla.

    Parameters
    ----------
    cmd : list[str]
        Tokens del comando a ejecutar.

    Raises
    ------
    RuntimeError
        Con el mensaje de error de stderr (o stdout si stderr esta vacio).
    """
    logger.debug("Ejecutando: %s", " ".join(cmd))
    result = subprocess.run(cmd, capture_output=True, text=True, **_POPEN_FLAGS)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())


def _mask_to_cidr(mask: str) -> int:
    """
    Convierte mascara en notacion decimal punteada a longitud de prefijo CIDR.

    Parameters
    ----------
    mask : str
        Mascara en formato ``'x.x.x.x'`` (ej: ``'255.255.255.0'``).

    Returns
    -------
    int
        Longitud del prefijo (ej: 24).
    """
    return sum(bin(int(octet)).count("1") for octet in mask.split("."))


def _find_adapter_with_ip(ip: str) -> Optional[str]:
    """
    Busca en que adaptador del sistema esta asignada una direccion IP.

    Solo funciona en Linux. Recorre la salida de ``ip -o -4 addr show``.

    Parameters
    ----------
    ip : str
        Direccion IPv4 a buscar (sin mascara).

    Returns
    -------
    str or None
        Nombre del adaptador que tiene esa IP, o ``None`` si no se encuentra.
    """
    try:
        result = subprocess.run(
            ["ip", "-o", "-4", "addr", "show"],
            capture_output=True, text=True, **_POPEN_FLAGS,
        )
        for line in result.stdout.splitlines():
            # Formato: "2: eth0    inet 192.168.1.10/24 ..."
            parts = line.split()
            if len(parts) >= 4:
                addr = parts[3].split("/")[0]
                if addr == ip:
                    return parts[1].rstrip(":")
    except Exception:
        pass
    return None


def _find_adapter_with_ip_windows(ip: str, exclude: str) -> Optional[str]:
    """
    Busca en Windows otro adaptador que ya tenga asignada una direccion IP.

    Consulta dos fuentes:

    1. Las direcciones activas (``Get-NetIPAddress``).
    2. La configuracion estatica del registro, para cubrir adaptadores sin
       cable o deshabilitados cuya IP puede no figurar como activa.

    Parameters
    ----------
    ip : str
        Direccion IPv4 a buscar (sin mascara).
    exclude : str
        Adaptador destino. Se ignora: reaplicarle su propia IP es valido.

    Returns
    -------
    str or None
        Nombre del adaptador que ya tiene la IP, o ``None`` si esta libre.

    Raises
    ------
    RuntimeError
        Si no se puede hacer la comprobacion. Ante la duda no se modifica
        el adaptador.
    """
    # Marcadores en lugar de str.format() para no duplicar las llaves
    script = r"""
$ErrorActionPreference = 'Stop'
$ip = '__IP__'
$target = '__NAME__'
$owner = Get-NetIPAddress -AddressFamily IPv4 |
    Where-Object { $_.IPAddress -eq $ip -and $_.InterfaceAlias -ne $target } |
    Select-Object -First 1 -ExpandProperty InterfaceAlias
if (-not $owner) {
    foreach ($nic in Get-NetAdapter) {
        if ($nic.Name -eq $target) { continue }
        $key = 'HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters\Interfaces\' + $nic.InterfaceGuid
        $cfg = Get-ItemProperty -Path $key -ErrorAction SilentlyContinue
        # Con DHCP activo, el valor IPAddress del registro no se usa
        if ($cfg.EnableDHCP -eq 0 -and @($cfg.IPAddress) -contains $ip) {
            $owner = $nic.Name
            break
        }
    }
}
if ($owner) { Write-Output $owner }
""".replace("__IP__", ip.replace("'", "''"))
    script = script.replace("__NAME__", exclude.replace("'", "''"))

    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", script],
            capture_output=True, text=True, timeout=15, **_POPEN_FLAGS,
        )
    except (subprocess.SubprocessError, OSError) as exc:
        raise RuntimeError("No se pudo comprobar la IP: {}".format(exc))

    if proc.returncode != 0:
        raise RuntimeError(
            "No se pudo comprobar la IP: {}".format(proc.stderr.strip())
        )

    return proc.stdout.strip() or None

def _apply_linux(adapter: str, ip: str, mask: str, gateway: str) -> None:
    """
    Aplica configuracion IP en Linux usando iproute2.

    Pasos:
    1. Comprueba conflictos de IP en otros adaptadores.
    2. Elimina las direcciones IP previas del adaptador destino.
    3. Asigna la nueva IP con prefijo CIDR.
    4. Levanta el interfaz si estuviera caido.
    5. Establece la ruta predeterminada si se indico gateway.

    Parameters
    ----------
    adapter : str
        Nombre del interfaz (ej: ``'eth0'``, ``'enp3s0'``).
    ip      : str
        Direccion IPv4 a asignar.
    mask    : str
        Mascara de subred.
    gateway : str
        Puerta de enlace predeterminada. Cadena vacia para no configurar.

    Raises
    ------
    RuntimeError
        Si la IP ya esta asignada a otro adaptador o el comando falla.
    """
    cidr = _mask_to_cidr(mask)

    # La comprobacion de conflicto se hace ANTES de cualquier modificacion
    # para no dejar el adaptador sin IP si hay conflicto.
    existing = _find_adapter_with_ip(ip)
    if existing and existing != adapter:
        raise RuntimeError(t("error_ip_in_use", ip, existing))

    # Si la IP ya esta en este adaptador no hay nada que hacer
    if existing == adapter:
        return

    _run(["ip", "addr", "flush", "dev", adapter])
    _run(["ip", "addr", "add", "{}/{}".format(ip, cidr), "dev", adapter])
    _run(["ip", "link", "set", adapter, "up"])

    if gateway:
        subprocess.run(
            ["ip", "route", "del", "default", "dev", adapter],
            capture_output=True, **_POPEN_FLAGS,
        )
        _run(["ip", "route", "add", "default", "via", gateway, "dev", adapter])


def _apply_windows(adapter: str, ip: str, mask: str, gateway: str) -> None:
    """
    Aplica configuracion IP en Windows usando netsh.

    Parameters
    ----------
    adapter : str
        Nombre del adaptador (ej: ``'Local Area Connection'``).
    ip      : str
        Direccion IPv4 a asignar.
    mask    : str
        Mascara de subred.
    gateway : str
        Puerta de enlace predeterminada. Cadena vacia para no configurar.

    Raises
    ------
    RuntimeError
        Si el comando netsh falla.
    """

    # Comprobar ANTES de tocar nada: netsh puede dejar el adaptador en
    # manual y fallar despues con "El objeto ya existe".
    existing = _find_adapter_with_ip_windows(ip, exclude=adapter)
    if existing:
        raise RuntimeError(t("error_ip_in_use", ip, existing))

    cmd = [
        "netsh", "interface", "ip", "set", "address",
        "name={}".format(adapter),
        "source=static",
        "address={}".format(ip),
        "mask={}".format(mask),
    ]
    if gateway:
        cmd += ["gateway={}".format(gateway), "gwmetric=1"]
    _run(cmd)
