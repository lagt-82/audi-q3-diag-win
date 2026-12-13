import sys
import json
import os
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QPushButton, QTabWidget, QTableWidget,
    QTableWidgetItem, QHeaderView, QTextEdit, QMessageBox, QCheckBox,
    QGroupBox, QLineEdit, QFileDialog, QScrollArea
)
from vag_uds_client import VagUdsClient


class AudiQ3DiagWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Audi Q3 (8U, 2013) — Diagnosis, Long Coding & Adaptaciones")
        self.resize(1040, 720)

        self.client = VagUdsClient()
        self.config = self._load_config()
        self.modules = self.config["modules"]
        self.quick_codings = self.config["quick_codings"]
        self.adaptations = self.config["adaptations"]
        self.quick_checks = []
        self.adapt_widgets = []

        self._build_ui()
        self._refresh_ports()

    def _load_config(self):
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        cfg_path = os.path.join(base_dir, "q3_8u_modules.json")
        with open(cfg_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)

        # Barra superior de conexión
        conn_bar = QHBoxLayout()
        conn_bar.addWidget(QLabel("Puerto OBD2:"))
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(220)
        conn_bar.addWidget(self.port_combo)

        btn_refresh = QPushButton("Actualizar")
        btn_refresh.clicked.connect(self._refresh_ports)
        conn_bar.addWidget(btn_refresh)

        self.btn_connect = QPushButton("Conectar al Audi Q3")
        self.btn_connect.setStyleSheet("font-weight: bold; padding: 6px 14px;")
        self.btn_connect.clicked.connect(self._toggle_connect)
        conn_bar.addWidget(self.btn_connect)

        self.vin_label = QLabel("VIN: No leído")
        self.vin_label.setStyleSheet("font-weight: bold; color: #1b5e20; margin-left: 15px;")
        conn_bar.addWidget(self.vin_label)
        conn_bar.addStretch()
        main_layout.addLayout(conn_bar)

        # Pestañas
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self._build_diag_tab()
        self._build_quick_coding_tab()
        self._build_adaptations_tab()
        self._build_hex_editor_tab()

        # Consola de registro inferior
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(130)
        main_layout.addWidget(QLabel("Registro UDS / ISO-TP:"))
        main_layout.addWidget(self.log_box)

    def _build_diag_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        actions = QHBoxLayout()
        btn_scan = QPushButton("1. Escanear Centralitas y Leer Averías (DTCs)")
        btn_scan.clicked.connect(self._scan_all_modules)
        actions.addWidget(btn_scan)

        btn_clear = QPushButton("2. Borrar Todas las Averías (UDS 0x14)")
        btn_clear.clicked.connect(self._clear_all_dtcs)
        actions.addWidget(btn_clear)
        actions.addStretch()
        layout.addLayout(actions)

        self.diag_table = QTableWidget(len(self.modules), 5)
        self.diag_table.setHorizontalHeaderLabels([
            "Módulo", "Nombre Centralita", "CAN Tx/Rx", "Estado / Averías (DTC)", "Long Coding Actual"
        ])
        self.diag_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for row, mod in enumerate(self.modules):
            self.diag_table.setItem(row, 0, QTableWidgetItem(mod["id"]))
            self.diag_table.setItem(row, 1, QTableWidgetItem(mod["name"]))
            self.diag_table.setItem(row, 2, QTableWidgetItem(f"{mod['tx']} / {mod['rx']}"))
            self.diag_table.setItem(row, 3, QTableWidgetItem("Pendiente"))
            self.diag_table.setItem(row, 4, QTableWidgetItem("-"))
        layout.addWidget(self.diag_table)

        self.tabs.addTab(tab, "1. Diagnosis y Averías")

    def _build_quick_coding_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        btn_read = QPushButton("Leer estado actual desde el Audi Q3")
        btn_read.clicked.connect(self._load_quick_codings_state)
        layout.addWidget(btn_read)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        group = QGroupBox("Funciones ocultas de serie — Audi Q3 (8U, 2013)")
        g_layout = QVBoxLayout(group)
        self.quick_checks.clear()

        for item in self.quick_codings:
            cb = QCheckBox(f"{item['title']} — {item['description']}")
            g_layout.addWidget(cb)
            self.quick_checks.append((cb, item))

        scroll.setWidget(group)
        layout.addWidget(scroll)

        btn_apply = QPushButton("Guardar Backup Automático y Aplicar Codificaciones")
        btn_apply.setStyleSheet("font-weight: bold; padding: 8px;")
        btn_apply.clicked.connect(self._apply_quick_codings)
        layout.addWidget(btn_apply)

        self.tabs.addTab(tab, "2. Coding Rápido Q3 8U")

    def _build_adaptations_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        btn_read = QPushButton("Leer valores actuales de Adaptación")
        btn_read.clicked.connect(self._load_adaptations_state)
        layout.addWidget(btn_read)

        group = QGroupBox("Canales de Adaptación UDS (Menú Verde MMI, Intermitentes, Hill Hold)")
        g_layout = QVBoxLayout(group)
        self.adapt_widgets.clear()

        for item in self.adaptations:
            row = QHBoxLayout()
            lbl = QLabel(f"{item['title']} (DID 0x{item['did']}):")
            lbl.setMinimumWidth(480)
            combo = QComboBox()
            for opt_label, opt_hex in item["options"].items():
                combo.addItem(opt_label, opt_hex)
            btn_write = QPushButton("Guardar Backup y Escribir")
            btn_write.clicked.connect(lambda _, it=item, cb=combo: self._apply_single_adaptation(it, cb))
            row.addWidget(lbl)
            row.addWidget(combo)
            row.addWidget(btn_write)
            g_layout.addLayout(row)
            self.adapt_widgets.append((combo, item))

        layout.addWidget(group)
        layout.addStretch()
        self.tabs.addTab(tab, "3. Adaptaciones UDS")

    def _build_hex_editor_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        top = QHBoxLayout()
        top.addWidget(QLabel("Centralita:"))
        self.hex_mod_combo = QComboBox()
        for mod in self.modules:
            self.hex_mod_combo.addItem(mod["name"], mod)
        top.addWidget(self.hex_mod_combo)

        btn_read_hex = QPushButton("Leer Long Coding (0x0600)")
        btn_read_hex.clicked.connect(self._read_manual_hex)
        top.addWidget(btn_read_hex)

        btn_restore = QPushButton("Restaurar desde Backup JSON...")
        btn_restore.clicked.connect(self._restore_backup)
        top.addWidget(btn_restore)
        top.addStretch()
        layout.addLayout(top)

        layout.addWidget(QLabel("Cadena Hexadecimal de Long Coding (editable):"))
        self.hex_input = QLineEdit()
        self.hex_input.setStyleSheet("font-family: Consolas, monospace; font-size: 14px; padding: 6px;")
        layout.addWidget(self.hex_input)

        btn_write_hex = QPushButton("Guardar Backup Automático y Escribir Long Coding")
        btn_write_hex.clicked.connect(self._write_manual_hex)
        layout.addWidget(btn_write_hex)
        layout.addStretch()

        self.tabs.addTab(tab, "4. Editor Hexadecimal y Backups")

    def _log(self, msg: str):
        self.log_box.append(f"• {msg}")

    def _refresh_ports(self):
        self.port_combo.clear()
        for p in self.client.list_ports():
            self.port_combo.addItem(p)

    def _toggle_connect(self):
        if self.client.ser and self.client.ser.is_open:
            self.client.disconnect()
            self.btn_connect.setText("Conectar al Audi Q3")
            self._log("Desconectado.")
            return

        ok, msg = self.client.connect(self.port_combo.currentText())
        self._log(msg)
        if ok:
            self.btn_connect.setText("Desconectar")
            vin = self.client.read_vin()
            if vin:
                self.vin_label.setText(f"VIN: {vin}")
                self._log(f"Bastidor (VIN) verificado: {vin}")
            else:
                self.vin_label.setText("VIN: No disponible")

    def _scan_all_modules(self):
        if not self.client.ser or not self.client.ser.is_open:
            QMessageBox.warning(self, "Sin conexión", "Conecta primero al adaptador OBD2.")
            return
        self._log("Escaneando todas las centralitas del Audi Q3...")
        for row, mod in enumerate(self.modules):
            dtcs = self.client.read_dtcs(mod["tx"], mod["rx"])
            coding = self.client.read_long_coding(mod["tx"], mod["rx"])
            if coding is None and not dtcs:
                if not self.client.send_uds(mod["tx"], mod["rx"], "1001").startswith("50"):
                    self.diag_table.setItem(row, 3, QTableWidgetItem("No equipado / Sin respuesta"))
                    self.diag_table.setItem(row, 4, QTableWidgetItem("-"))
                    continue
            dtc_txt = f"{len(dtcs)} fallo(s): " + ", ".join(d["code"] for d in dtcs) if dtcs else "OK (0 averías)"
            self.diag_table.setItem(row, 3, QTableWidgetItem(dtc_txt))
            self.diag_table.setItem(row, 4, QTableWidgetItem(coding or "N/A"))
        self._log("Escaneo finalizado.")

    def _clear_all_dtcs(self):
        if not self.client.ser or not self.client.ser.is_open:
            return
        for mod in self.modules:
            if self.client.clear_dtcs(mod["tx"], mod["rx"]):
                self._log(f"[{mod['id']}] Averías borradas.")
        self._scan_all_modules()

    def _get_module_by_id(self, mod_id: str) -> dict | None:
        return next((m for m in self.modules if m["id"] == mod_id), None)

    def _load_quick_codings_state(self):
        if not self.client.ser or not self.client.ser.is_open:
            QMessageBox.warning(self, "Sin conexión", "Conecta primero al adaptador OBD2.")
            return
        cache = {}
        for cb, item in self.quick_checks:
            mid = item["module_id"]
            if mid not in cache:
                mod = self._get_module_by_id(mid)
                cache[mid] = self.client.read_long_coding(mod["tx"], mod["rx"]) if mod else None
            hex_str = cache[mid]
            if hex_str and len(hex_str) >= (item["byte"] + 1) * 2:
                b = bytes.fromhex(hex_str)
                cb.setChecked(bool((b[item["byte"]] >> item["bit"]) & 1))
        self._log("Estado actual de Long Coding leído.")

    def _apply_quick_codings(self):
        if not self.client.ser or not self.client.ser.is_open:
            return
        grouped = {}
        for cb, item in self.quick_checks:
            grouped.setdefault(item["module_id"], []).append((cb.isChecked(), item))

        for mid, changes in grouped.items():
            mod = self._get_module_by_id(mid)
            if not mod:
                continue
            curr_hex = self.client.read_long_coding(mod["tx"], mod["rx"])
            if not curr_hex:
                continue
            raw = bytearray.fromhex(curr_hex)
            modified = False
            for checked, item in changes:
                idx, bit = item["byte"], item["bit"]
                if idx < len(raw) and bool((raw[idx] >> bit) & 1) != checked:
                    if checked:
                        raw[idx] |= (1 << bit)
                    else:
                        raw[idx] &= ~(1 << bit)
                    modified = True
            if modified:
                bkp = self.client.save_backup(mid, mod["name"], "0600", curr_hex)
                self._log(f"Backup guardado: {bkp}")
                ok, msg = self.client.write_long_coding(
                    mod["tx"], mod["rx"], raw.hex().upper(), mod.get("security_key", "")
                )
                self._log(f"[{mid}] {msg}")

    def _load_adaptations_state(self):
        if not self.client.ser or not self.client.ser.is_open:
            return
        for combo, item in self.adapt_widgets:
            mod = self._get_module_by_id(item["module_id"])
            if not mod:
                continue
            val = self.client.read_did(mod["tx"], mod["rx"], item["did"])
            if val:
                idx = combo.findData(val[:item["byte_len"] * 2])
                if idx >= 0:
                    combo.setCurrentIndex(idx)
        self._log("Canales de adaptación leídos.")

    def _apply_single_adaptation(self, item: dict, combo: QComboBox):
        if not self.client.ser or not self.client.ser.is_open:
            return
        mod = self._get_module_by_id(item["module_id"])
        if not mod:
            return
        curr = self.client.read_did(mod["tx"], mod["rx"], item["did"])
        if curr:
            bkp = self.client.save_backup(mod["id"], mod["name"], item["did"], curr)
            self._log(f"Backup adaptación guardado: {bkp}")
        new_val = combo.currentData()
        ok, msg = self.client.write_did(
            mod["tx"], mod["rx"], item["did"], new_val, mod.get("security_key", "")
        )
        self._log(f"[{mod['id']} DID 0x{item['did']}] {msg}")

    def _read_manual_hex(self):
        mod = self.hex_mod_combo.currentData()
        curr = self.client.read_long_coding(mod["tx"], mod["rx"])
        if curr:
            self.hex_input.setText(curr)
            self._log(f"[{mod['id']}] Long Coding leído ({len(curr)//2} bytes).")

    def _write_manual_hex(self):
        mod = self.hex_mod_combo.currentData()
        new_hex = self.hex_input.text().strip().replace(" ", "").upper()
        if len(new_hex) % 2 != 0:
            QMessageBox.warning(self, "Error", "La cadena hexadecimal debe tener longitud par.")
            return
        curr = self.client.read_long_coding(mod["tx"], mod["rx"])
        if curr:
            bkp = self.client.save_backup(mod["id"], mod["name"], "0600", curr)
            self._log(f"Backup guardado: {bkp}")
        ok, msg = self.client.write_long_coding(mod["tx"], mod["rx"], new_hex, mod.get("security_key", ""))
        self._log(f"[{mod['id']}] {msg}")

    def _restore_backup(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar Backup JSON", "backups", "JSON (*.json)")
        if not path:
            return
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        mod = self._get_module_by_id(data["module_id"])
        if not mod:
            return
        did = data.get("did", "0600")
        val = data.get("value_hex") or data.get("long_coding_hex")
        ok, msg = self.client.write_did(mod["tx"], mod["rx"], did, val, mod.get("security_key", ""))
        if did == "0600":
            self.hex_input.setText(val)
        self._log(f"Restauración [{mod['id']} DID 0x{did}]: {msg}")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = AudiQ3DiagWindow()
    win.show()
    sys.exit(app.exec())
