import os
import json
import time
import serial
import serial.tools.list_ports
from datetime import datetime


class VagUdsClient:
    def __init__(self, backup_dir="backups"):
        self.ser = None
        self.backup_dir = backup_dir
        os.makedirs(self.backup_dir, exist_ok=True)
        self.current_vin = "UNKNOWN_VIN"

    @staticmethod
    def list_ports():
        ports = [p.device for p in serial.tools.list_ports.comports()]
        ports.append("socket://127.0.0.1:35000")
        return ports

    def connect(self, port_url: str, baudrate: int = 115200) -> tuple[bool, str]:
        try:
            self.disconnect()
            if port_url.startswith("socket://"):
                self.ser = serial.serial_for_url(port_url, timeout=2.0)
            else:
                self.ser = serial.Serial(port_url, baudrate=baudrate, timeout=2.0)

            init_cmds = ["ATZ", "ATE0", "ATL0", "ATS0", "ATH0", "ATSP6", "ATCAF1"]
            for cmd in init_cmds:
                resp = self._send_at(cmd, delay=0.15 if cmd == "ATZ" else 0.05)
                if "ERROR" in resp:
                    return False, f"Fallo en comando {cmd}: {resp}"

            return True, f"Conectado a {port_url} (CAN 500 kbps ISO 15765-4)"
        except Exception as e:
            return False, f"Error de conexión: {e}"

    def disconnect(self):
        if self.ser and self.ser.is_open:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None

    def _send_at(self, cmd: str, delay: float = 0.05) -> str:
        if not self.ser or not self.ser.is_open:
            return "NO_CONN"
        self.ser.reset_input_buffer()
        self.ser.write((cmd + "\r").encode("ascii"))
        time.sleep(delay)
        raw = b""
        start = time.time()
        while time.time() - start < 2.0:
            chunk = self.ser.read(self.ser.in_waiting or 1)
            if chunk:
                raw += chunk
                if b">" in raw:
                    break
        return raw.decode("ascii", errors="ignore").replace(">", "").strip()

    def target_module(self, tx_id: str, rx_id: str):
        self._send_at(f"ATSH{tx_id}")
        self._send_at(f"ATCRA{rx_id}")

    def send_uds(self, tx_id: str, rx_id: str, hex_payload: str) -> str:
        self.target_module(tx_id, rx_id)
        resp = self._send_at(hex_payload, delay=0.08)
        lines = [
            ln.strip() for ln in resp.splitlines()
            if ln.strip() and not any(k in ln for k in ("SEARCHING", "BUS INIT", "NO DATA", "ERROR", "?"))
        ]
        if not lines:
            return ""
        cleaned = [ln.split(":", 1)[1].strip() if ":" in ln else ln for ln in lines]
        return "".join(cleaned)

    def read_vin(self) -> str | None:
        for tx, rx in [("710", "77A"), ("7E0", "7E8")]:
            resp = self.send_uds(tx, rx, "22F190")
            if resp.startswith("62F190") and len(resp) >= 40:
                try:
                    vin = bytes.fromhex(resp[6:40]).decode("ascii", errors="ignore").strip()
                    if len(vin) == 17:
                        self.current_vin = vin
                        return vin
                except Exception:
                    pass
        return None

    def read_dtcs(self, tx_id: str, rx_id: str) -> list[dict]:
        resp = self.send_uds(tx_id, rx_id, "190209")
        if not resp or not resp.startswith("5902"):
            return []
        data = resp[6:]
        dtcs = []
        for i in range(0, len(data) - 7, 8):
            dtc_hex = data[i:i+6]
            status_hex = data[i+6:i+8]
            dtcs.append({
                "code": self._format_vag_dtc(dtc_hex),
                "raw": dtc_hex,
                "status": f"0x{status_hex}"
            })
        return dtcs

    @staticmethod
    def _format_vag_dtc(dtc_hex: str) -> str:
        try:
            val = int(dtc_hex[:4], 16)
            sub = dtc_hex[4:6]
            prefix = {0: "P", 1: "C", 2: "B", 3: "U"}[(val >> 14) & 0x03]
            return f"{prefix}{val & 0x3FFF:04X}-{sub}"
        except Exception:
            return f"RAW-{dtc_hex}"

    def clear_dtcs(self, tx_id: str, rx_id: str) -> bool:
        return self.send_uds(tx_id, rx_id, "14FFFFFF").startswith("54")

    def read_did(self, tx_id: str, rx_id: str, did_hex: str) -> str | None:
        self.send_uds(tx_id, rx_id, "1003")
        resp = self.send_uds(tx_id, rx_id, f"22{did_hex.upper()}")
        prefix = f"62{did_hex.upper()}"
        if resp.startswith(prefix) and len(resp) > len(prefix):
            return resp[len(prefix):].upper()
        return None

    def read_long_coding(self, tx_id: str, rx_id: str) -> str | None:
        return self.read_did(tx_id, rx_id, "0600")

    def save_backup(self, module_id: str, module_name: str, did: str, value_hex: str) -> str:
        vin_folder = os.path.join(self.backup_dir, self.current_vin)
        os.makedirs(vin_folder, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(vin_folder, f"Mod_{module_id}_DID_{did}_{ts}.json")
        payload = {
            "timestamp": ts,
            "vin": self.current_vin,
            "module_id": module_id,
            "module_name": module_name,
            "did": did,
            "value_hex": value_hex,
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)
        return filepath

    def security_access(self, tx_id: str, rx_id: str, login_code: str) -> bool:
        if not login_code:
            return True
        seed_resp = self.send_uds(tx_id, rx_id, "2703")
        if not seed_resp.startswith("6703") or len(seed_resp) < 12:
            return False
        key_val = int(login_code)
        seed_int = int.from_bytes(bytes.fromhex(seed_resp[4:12]), "big")
        computed_key = (seed_int + key_val) & 0xFFFFFFFF
        return self.send_uds(tx_id, rx_id, f"2704{computed_key:08X}").startswith("6704")

    def write_did(
        self, tx_id: str, rx_id: str, did_hex: str, new_value_hex: str, security_key: str = ""
    ) -> tuple[bool, str]:
        self.send_uds(tx_id, rx_id, "1003")
        if security_key and not self.security_access(tx_id, rx_id, security_key):
            return False, "SecurityAccess (0x27) rechazado por la centralita."
        did_up = did_hex.upper()
        resp = self.send_uds(tx_id, rx_id, f"2E{did_up}{new_value_hex.upper()}")
        if resp.startswith(f"6E{did_up}"):
            return True, f"Escritura confirmada en DID 0x{did_up}."
        return False, f"Escritura rechazada (Respuesta: {resp or 'Sin respuesta'})."

    def write_long_coding(
        self, tx_id: str, rx_id: str, new_coding_hex: str, security_key: str = ""
    ) -> tuple[bool, str]:
        return self.write_did(tx_id, rx_id, "0600", new_coding_hex, security_key)
