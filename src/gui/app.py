#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
app.py — Ventana principal de IPSwitcher
=========================================
De arriba abajo: cabecera con la versión y el estado del adaptador,
selección de adaptador y perfil, detalle del perfil, botones y log.

Aplicar IP, activar DHCP y consultar el estado se hacen en hilos daemon
para no bloquear la ventana. El resto de consultas va en el hilo principal.
"""

import threading
import tkinter as tk
from tkinter import messagebox, ttk

from ..constants import APP_NAME, APP_VERSION, _BASE_DIR
from ..i18n import t
from ..network import (
    apply_profile,
    get_adapter_hardware,
    get_all_adapter_hardware,
    get_current_ip,
    get_network_adapters,
    set_dhcp,
    OperationTimeout,
    AdapterStatus,
    get_adapter_status,
)
from ..privileges import check_privileges
from .styles import COLORS, configure_styles


class IPSwitcherGUI:
    """
       Ventana principal de la aplicación IPSwitcher.
    """

    def __init__(self, root: tk.Tk, profiles: dict[str, dict]) -> None:
        self.root     = root
        self.profiles = profiles
        self.adapters : list[str] = []

        # Texto del desplegable -> nombre real del adaptador
        self._adapter_map: dict[str, str] = {}

        # Numero de la ultima consulta de estado; descarta respuestas antiguas
        self._status_seq = 0

        configure_styles(root)
        self._setup_window()
        self._build_ui()
        self._refresh_adapters()

    # =========================================================================
    # Configuracion de la ventana
    # =========================================================================

    def _setup_window(self) -> None:
        """Configura título, tamaño, posición centrada e icono."""
        self.root.title(t("title"))
        self.root.resizable(False, False)
        self.root.configure(bg=COLORS["bg"])

        w, h = 800, 640
        sx   = self.root.winfo_screenwidth()
        sy   = self.root.winfo_screenheight()
        x    = (sx - w) // 2
        y    = (sy - h) // 2
        self.root.geometry("{}x{}+{}+{}".format(w, h, x, y))

        # Icono de la aplicacion (.ico en Windows, .png en Linux)
        try:
            ico = _BASE_DIR / "assets" / "ipswitcher.ico"
            png = _BASE_DIR / "assets" / "ipswitcher.png"
            if ico.exists():
                self.root.iconbitmap(str(ico))
            elif png.exists():
                img = tk.PhotoImage(file=str(png))
                self.root.iconphoto(True, img)
        except Exception:
            pass

    # =========================================================================
    # Construccion de la UI
    # =========================================================================

    def _build_ui(self) -> None:
        """Crea y coloca los widgets."""
        c = COLORS

        # Cabecera
        header = ttk.Frame(self.root, style="App.TFrame")
        header.pack(fill="x", padx=18, pady=(18, 4))

        ttk.Label(
            header,
            text="◈  " + APP_NAME,
            style="Title.TLabel",
        ).pack(side="left")

        ttk.Label(
            header,
            text="v{}".format(APP_VERSION),
            style="App.TLabel",
        ).pack(side="left", padx=(6, 0), pady=(6, 0))

        # Indicador de privilegios
        priv_ok  = check_privileges()
        priv_txt = "● admin" if priv_ok else "● sin privilegios"
        priv_clr = c["success"] if priv_ok else c["error"]
        tk.Label(
            header,
            text=priv_txt,
            bg=c["bg"],
            fg=priv_clr,
            font=("DejaVu Sans Mono", 8),
        ).pack(side="right")

        # Label de IP actual (se actualiza al cambiar adaptador o aplicar perfil)
        self._lbl_current_ip = tk.Label(
            header,
            text="IP Actual: \u2014",
            bg=c["bg"],
            fg=c["accent"],
            font=("DejaVu Sans Mono", 9, "bold"),
        )
        self._lbl_current_ip.pack(side="left", padx=(24, 0))

        # Indicadores: activado/desactivado y red conectada
        self._lbl_status = tk.Label(
            header, bg=c["bg"], font=("DejaVu Sans Mono", 9, "bold"),
        )
        self._lbl_status.pack(side="left", padx=(14, 0))

        self._lbl_network = tk.Label(
            header, bg=c["bg"], font=("DejaVu Sans Mono", 9),
        )
        self._lbl_network.pack(side="left", padx=(10, 0))

        # Separador horizontal
        tk.Frame(self.root, bg=c["accent"], height=1).pack(
            fill="x", padx=18, pady=(4, 10)
        )

        # Panel de selección
        sel_frame = ttk.Frame(self.root, style="Panel.TFrame")
        sel_frame.pack(fill="x", padx=18, pady=4, ipady=10)

        # Fila: seleccion de adaptador + boton Actualizar
        row1 = ttk.Frame(sel_frame, style="Panel.TFrame")
        row1.pack(fill="x", padx=12, pady=(8, 4))

        tk.Label(
            row1, text=t("select_adapter"),
            bg=c["panel"], fg=c["text_dim"],
            font=("DejaVu Sans Mono", 9),
        ).pack(side="left")

        self._adapter_var = tk.StringVar()
        self._cb_adapter  = ttk.Combobox(
            row1,
            textvariable=self._adapter_var,
            state="readonly",
            width=58,
            style="App.TCombobox",
        )
        self._cb_adapter.pack(side="left", padx=(8, 0))
        self._cb_adapter.bind("<<ComboboxSelected>>", self._on_adapter_change)

        tk.Button(
            row1,
            text="\u27f3 " + t("btn_refresh"),
            bg=c["accent"], fg=c["bg"],
            activebackground=c["accent2"], activeforeground=c["text"],
            font=("DejaVu Sans Mono", 9, "bold"),
            relief="flat", bd=0, padx=10, pady=4, cursor="hand2",
            command=self._refresh_adapters,
        ).pack(side="left", padx=(8, 0))

        # Fila: seleccion de perfil
        row2 = ttk.Frame(sel_frame, style="Panel.TFrame")
        row2.pack(fill="x", padx=12, pady=4)

        tk.Label(
            row2, text=t("select_profile"),
            bg=c["panel"], fg=c["text_dim"],
            font=("DejaVu Sans Mono", 9),
        ).pack(side="left")

        self._profile_var = tk.StringVar()
        self._cb_profile  = ttk.Combobox(
            row2,
            textvariable=self._profile_var,
            values=sorted(self.profiles.keys()),
            state="readonly",
            width=46,
            style="App.TCombobox",
        )
        self._cb_profile.pack(side="left", padx=(8, 0))
        self._cb_profile.bind("<<ComboboxSelected>>", self._on_profile_change)

        # Panel de detalle del perfil seleccionado
        detail = ttk.Frame(self.root, style="Panel.TFrame")
        detail.pack(fill="x", padx=18, pady=4, ipady=8)

        self._lbl_ip   = self._add_detail_col(detail, t("new_ip"))
        self._lbl_mask = self._add_detail_col(detail, t("mask"))
        self._lbl_gw   = self._add_detail_col(detail, t("destino"))

        # Boton Aplicar
        ttk.Button(
            self.root,
            text="\u25b6  " + t("btn_apply"),
            style="Apply.TButton",
            command=self._apply,
        ).pack(fill="x", padx=18, pady=(10, 4))

        # Botones DHCP
        dhcp_row = ttk.Frame(self.root, style="App.TFrame")
        dhcp_row.pack(fill="x", padx=18, pady=(0, 4))

        for text, cmd in [
            ("\u21c4 " + t("btn_dhcp_one"), self._dhcp_selected),
            ("\u21c4 " + t("btn_dhcp_all"), self._dhcp_all),
        ]:
            tk.Button(
                dhcp_row,
                text=text,
                bg=c["accent2"], fg=c["text"],
                activebackground=c["accent"], activeforeground=c["bg"],
                font=("DejaVu Sans Mono", 9, "bold"),
                relief="flat", bd=0, padx=10, pady=4, cursor="hand2",
                command=cmd,
            ).pack(side="left", expand=True, fill="x", padx=(0, 4))

        # Area de log
        log_frame = ttk.Frame(self.root, style="App.TFrame")
        log_frame.pack(fill="both", expand=True, padx=18, pady=(4, 16))

        tk.Label(
            log_frame, text="LOG",
            bg=c["bg"], fg=c["text_dim"],
            font=("DejaVu Sans Mono", 8),
        ).pack(anchor="w")

        # La barra se empaqueta ANTES que el Text: asi pack le reserva su
        # ancho y el Text ocupa solo el espacio restante.
        log_scroll = ttk.Scrollbar(
            log_frame,
            orient="vertical",
            style="Log.Vertical.TScrollbar",
        )
        log_scroll.pack(side="right", fill="y")

        self._log_box = tk.Text(
            log_frame,
            bg=c["panel"], fg=c["text"],
            font=("DejaVu Sans Mono", 9),
            relief="flat", height=8, state="disabled",
            bd=0, wrap="word",
            yscrollcommand=log_scroll.set,   # el Text mueve la barra
        )
        self._log_box.pack(side="left", fill="both", expand=True)
        log_scroll.configure(command=self._log_box.yview)  # la barra mueve el Text

        # Tags de color para las entradas del log
        self._log_box.tag_configure("ok",      foreground=c["success"])
        self._log_box.tag_configure("err",     foreground=c["error"])
        self._log_box.tag_configure("info",    foreground=c["accent"])
        self._log_box.tag_configure("warning", foreground=c["warning"])

    def _add_detail_col(self, parent: ttk.Frame, label_text: str) -> tk.Label:
        """Crea una columna etiqueta/valor y devuelve la del valor."""
        c = COLORS
        col = ttk.Frame(parent, style="Panel.TFrame")
        col.pack(side="left", expand=True, fill="x", padx=12)

        tk.Label(
            col, text=label_text,
            bg=c["panel"], fg=c["text_dim"],
            font=("DejaVu Sans Mono", 8),
        ).pack(anchor="w")

        lbl = tk.Label(
            col, text="\u2014",
            bg=c["panel"], fg=c["accent"],
            font=("DejaVu Sans Mono", 11, "bold"),
        )
        lbl.pack(anchor="w")
        return lbl

    # =========================================================================
    # Callbacks y logica
    # =========================================================================

    def _refresh_adapters(self) -> None:
        """Recarga los adaptadores y selecciona el primero."""
        raw      = get_network_adapters()
        hw_cache = get_all_adapter_hardware()

        self._adapter_map = {}
        labels: list[str] = []

        for name in raw:
            hw    = get_adapter_hardware(name, _cache=hw_cache)
            label = "{:<12} {}".format(name, hw).rstrip() if hw else name
            self._adapter_map[label] = name
            labels.append(label)

        self.adapters = raw
        self._cb_adapter.configure(values=labels)

        if labels:
            self._cb_adapter.current(0)
            self._update_current_ip(raw[0])

        self._log("info", "Adaptadores detectados: {}".format(len(raw)))

    def _update_current_ip(self, adapter: str) -> None:
        """Muestra la IP del adaptador y actualiza su estado."""
        ip = get_current_ip(adapter)
        self._lbl_current_ip.configure(
            text="IP Actual: {}".format(ip) if ip else "IP Actual: \u2014"    
        )
        # Aviso en el log si no se detecta IP
        if not ip:
            self._log("warning", "Sin IP detectada en '{}'.".format(adapter))
        # Diferido: el hilo debe arrancar con mainloop() ya en marcha
        self.root.after(50, self._refresh_status)



    def _refresh_status(self) -> None:
        """Consulta en segundo plano el estado del adaptador seleccionado."""

        label   = self._adapter_var.get()
        adapter = self._adapter_map.get(label, label)
        if not adapter:
            return

        self._status_seq += 1
        seq = self._status_seq

        # Limpiar para no mostrar datos del adaptador anterior
        self._lbl_status.configure(text="\u2026", fg=COLORS["text_dim"])
        self._lbl_network.configure(text="")

        def worker() -> None:
            status = get_adapter_status(adapter)
            self.root.after(0, self._show_status, seq, status)

        threading.Thread(target=worker, daemon=True).start()

    def _show_status(self, seq: int, status: AdapterStatus) -> None:
        """Pinta los indicadores (siempre en el hilo principal)."""
        if seq != self._status_seq:
            return   # el usuario ya pidio una consulta mas reciente

        if status.enabled is None:
            icon, key, color = "?", "st_unknown", "text_dim"
        elif status.enabled:
            icon, key, color = "\u2714", "st_enabled", "success"
        else:
            icon, key, color = "\u2716", "st_disabled", "error"
        self._lbl_status.configure(
            text="{} {}".format(icon, t(key)), fg=COLORS[color]
        )

        text, color = "", "accent"
        if status.enabled:
            if status.connected:
                text = status.network or t("st_connected")
            else:
                text, color = t("st_no_network"), "warning"
            # La ventana es de ancho fijo: recortar nombres largos
            if len(text) > 18:
                text = text[:17] + "\u2026"
            text = "\u21c6 " + text
        self._lbl_network.configure(text=text, fg=COLORS[color])





    def _on_adapter_change(self, _event=None) -> None:
        """Muestra IP y estado del adaptador elegido y lo anota en el log."""
        label   = self._adapter_var.get()
        adapter = self._adapter_map.get(label, label)
        self._update_current_ip(adapter)
        self._log("info", "Adaptador: {}".format(adapter))

    def _on_profile_change(self, _event=None) -> None:
        """Muestra los datos del perfil elegido."""
        key = self._profile_var.get()
        if key and key in self.profiles:
            p = self.profiles[key]
            self._lbl_ip.configure(text=p["ip"])
            self._lbl_mask.configure(text=p["mask"])
            self._lbl_gw.configure(text=p["destino"])

    def _apply(self) -> None:
        """Valida, pide confirmación y aplica el perfil en segundo plano."""
        label       = self._adapter_var.get().strip()
        adapter     = self._adapter_map.get(label, label)
        profile_key = self._profile_var.get().strip()

        if not adapter:
            self._log("err", t("error_adapter", "(vacio)"))
            return
        if not profile_key:
            self._log("err", t("error_profile", "(vacio)"))
            return

        profile = self.profiles[profile_key]
        if not messagebox.askyesno(
            t("confirm_title"),
            t("confirm_msg", profile["ip"], adapter),
            parent=self.root,
        ):
            return

        threading.Thread(
            target=self._apply_thread,
            args=(adapter, profile_key, profile),
            daemon=True,
        ).start()

    def _apply_thread(
        self, adapter: str, profile_key: str, profile: dict
    ) -> None:
        """Aplica el perfil en segundo plano y refresca la IP."""
        self._log("info", t("log_applying", profile_key, adapter))
        try:
            apply_profile(adapter, profile)
            self._log("ok", t("success"))
        except OperationTimeout as exc:
            self._log("err", t("error_timeout", adapter, exc))
        except Exception as exc:
            self._log("err", t("error_apply", exc))
        # Refrescar siempre: tras un fallo el adaptador puede haber cambiado
        self.root.after(800, self._update_current_ip, adapter)

    def _dhcp_selected(self) -> None:
        """Pide confirmación y activa DHCP en el adaptador seleccionado."""
        label   = self._adapter_var.get().strip()
        adapter = self._adapter_map.get(label, label)
        if not adapter:
            self._log("err", t("error_adapter", "(vacio)"))
            return
        if not messagebox.askyesno(
            t("confirm_title"),
            t("confirm_dhcp_one", adapter),
            parent=self.root,
        ):
            return
        threading.Thread(
            target=self._dhcp_thread,
            args=([adapter],),
            daemon=True,
        ).start()

    def _dhcp_all(self) -> None:
        """Pide confirmación y activa DHCP en todos los adaptadores."""
        if not self.adapters:
            self._log("warning", t("no_adapters"))
            return
        if not messagebox.askyesno(
            t("confirm_title"),
            t("confirm_dhcp_all"),
            parent=self.root,
        ):
            return
        threading.Thread(
            target=self._dhcp_thread,
            args=(list(self.adapters),),
            daemon=True,
        ).start()

    def _dhcp_thread(self, adapters: list[str]) -> None:
        """Activa DHCP en cada adaptador; un fallo no detiene el resto."""
        for adapter in adapters:
            self._log("info", "DHCP \u2192 {}".format(adapter))
            try:
                set_dhcp(adapter)
                self._log("ok", "DHCP aplicado en {}.".format(adapter))
            except OperationTimeout as exc:
                self._log("err", t("error_timeout", adapter, exc))
            except Exception as exc:  # ningun fallo debe detener el resto
                self._log("err", t("error_apply", "{}: {}".format(adapter, exc)))

        label   = self._adapter_var.get()
        current = self._adapter_map.get(label, label)
        self.root.after(1500, self._update_current_ip, current)

    # =========================================================================
    # Utilidades de la GUI
    # =========================================================================

    def _log(self, tag: str, message: str) -> None:
        """
        Añade una línea al log. Puede llamarse desde cualquier hilo.

        Solo desplaza la vista si el usuario ya estaba al final.

        Parameters
        ----------
        tag : str
            ``'ok'``, ``'err'``, ``'info'`` o ``'warning'``.
        message : str
            Texto a mostrar.
        """
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, self._log, tag, message)
            return

        # Debe consultarse ANTES de insertar: despues la vista ya no esta al final
        at_end = self._log_box.yview()[1] >= 0.999

        self._log_box.configure(state="normal")
        self._log_box.insert("end", message + "\n", tag)
        if at_end:
            self._log_box.see("end")
        self._log_box.configure(state="disabled")