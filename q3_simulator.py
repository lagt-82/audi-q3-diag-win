import socket

VIN_HEX = "WAUZZZ8U4DR054321".encode("ascii").hex().upper()

ECUS = {
    "710": {"dids": {"0600": "350100"}, "dtcs": ""},
    "7E0": {"dids": {"0600": "01250012242401080000"}, "dtcs": "0101002F"},
    "713": {"dids": {"0600": "11424012092300FB881202E8901900413500", "053A": "00"}, "dtcs": ""},
    "765": {"dids": {"0600": "48180A3A8825F3C040080080110001E443510088524D8D60648040000040", "051F": "03"}, "dtcs": ""},
    "750": {"dids": {"0600": "100101"}, "dtcs": ""},
    "714": {"dids": {"0600": "160F010002000008010000"}, "dtcs": ""},
    "74B": {"dids": {"0600": "011D02200000410001"}, "dtcs": ""},
    "767": {"dids": {"0600": "010200010000000001", "0506": "00"}, "dtcs": ""},
}

def handle_client(conn):
    current_tx = "710"
    print("Cliente conectado al simulador Audi Q3 (8U, 2013)...")
    while True:
        data = conn.recv(1024)
        if not data:
            break
        for raw_cmd in data.decode("ascii", errors="ignore").split("\r"):
            cmd = raw_cmd.strip().upper()
            if not cmd:
                continue
            if cmd == "ATZ":
                resp = "ELM327 v1.5 (Simulador Audi Q3 8U)\r\r>"
            elif cmd.startswith("ATSH"):
                current_tx = cmd[4:]
                resp = "OK\r\r>"
            elif cmd.startswith("AT"):
                resp = "OK\r\r>"
            elif cmd in ("1001", "1003"):
                resp = f"50{cmd[2:4]}003201F4\r\r>"
            elif cmd == "22F190":
                resp = f"62F190{VIN_HEX}\r\r>"
            elif cmd == "190209":
                ecu = ECUS.get(current_tx, {"dtcs": ""})
                resp = f"5902FF{ecu['dtcs']}\r\r>"
            elif cmd == "14FFFFFF":
                if current_tx in ECUS:
                    ECUS[current_tx]["dtcs"] = ""
                resp = "54\r\r>"
            elif cmd.startswith("22") and len(cmd) == 6:
                did = cmd[2:6]
                ecu = ECUS.get(current_tx)
                val = ecu["dids"].get(did) if ecu else None
                resp = f"62{did}{val}\r\r>" if val is not None else "NO DATA\r\r>"
            elif cmd == "2703":
                resp = "670311223344\r\r>"
            elif cmd.startswith("2704"):
                resp = "6704\r\r>"
            elif cmd.startswith("2E") and len(cmd) > 6:
                did, val = cmd[2:6], cmd[6:]
                ecu = ECUS.get(current_tx)
                if ecu and did in ecu["dids"]:
                    ecu["dids"][did] = val
                    print(f"[ECU {current_tx}] DID 0x{did} actualizado -> {val}")
                    resp = f"6E{did}\r\r>"
                else:
                    resp = "7F2E31\r\r>"
            else:
                resp = "NO DATA\r\r>"
            conn.sendall(resp.encode("ascii"))

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 35000))
    s.listen(1)
    print("Simulador Audi Q3 8U listo en TCP 127.0.0.1:35000...")
    while True:
        c, _ = s.accept()
        with c:
            handle_client(c)
