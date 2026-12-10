"""Strona WWW do demonstracji szyfrowania DES (tryby CBC/CFB) - Grupa 2.

Uruchomienie:   python serwer_www.py      a potem otwórz  http://127.0.0.1:8000
Serwer używa wyłącznie biblioteki standardowej i NASZEGO kodu (Lab6_gr_1.py, Lab6_gr_2.py);
strona (strona.html) tylko wysyła dane i wyświetla wynik. Serwer słucha tylko na tym komputerze.
"""
import base64
import json
import os
import secrets
import sys
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import Lab6_gr_1 as g1
import Lab6_gr_2 as g2

HERE = os.path.dirname(os.path.abspath(__file__))
HOST, PORT = "127.0.0.1", 8000
MAX_BYTES = 2_000_000      # maksymalny rozmiar danych (większe szyfrowałyby się bardzo długo)
MAX_STEPS = 40             # tyle pierwszych bloków rozpisujemy krok po kroku


# ------------------------------------------------ odczyt danych z formularza ----

def parse_hex(text: str, what: str) -> bytes:
    """Zamienia tekst hex (spacje i entery ignorowane) na bajty."""
    try:
        return bytes.fromhex("".join(text.split()))
    except ValueError:
        raise ValueError(f"{what}: oczekiwano zapisu szesnastkowego (hex), np. 0123456789ABCDEF.")


def parse_key(text: str) -> bytes:
    """Klucz: 16 znaków hex albo dokładnie 8 znaków zwykłego tekstu (8 bajtów)."""
    if len(text) == 16:
        key = parse_hex(text, "Klucz")
    else:
        key = text.encode("utf-8")
    if len(key) != 8:
        raise ValueError("Klucz musi mieć 8 bajtów: 16 znaków hex albo 8 znaków tekstu.")
    return key


def parse_iv(text: str) -> bytes:
    """IV: 16 znaków hex; puste pole = losowy IV."""
    if text == "":
        return secrets.token_bytes(8)
    iv = parse_hex(text, "IV")
    if len(iv) != 8:
        raise ValueError("IV musi mieć 8 bajtów (16 znaków hex) albo zostać puste (wtedy losowy).")
    return iv


def get_input(req: dict, action: str) -> bytes:
    """Dane wejściowe: załączony plik (base64) albo tekst z pola.
    Przy deszyfrowaniu tekst musi być zapisem hex formatu IV + szyfrogram."""
    if req.get("file_b64"):
        data = base64.b64decode(req["file_b64"])
    elif action == "decrypt":
        data = parse_hex(req.get("text", ""), "Dane do deszyfrowania")
    else:
        data = req.get("text", "").encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError(f"Dane są za duże (limit {MAX_BYTES // 1000} kB).")
    return data


# ------------------------------------------------------ rozpis krok po kroku ----

def round_trace(block: bytes, key: bytes, rounds: int, decrypt: bool) -> dict:
    """Rozpisuje rundy DES dla jednego bloku (te same funkcje Grupy 1 co w E_k / D_k)."""
    hx = lambda bits: g2.bits_to_bytes(bits).hex()
    bits = g1.IP(g1.bytes_to_bits(block))
    left, right = bits[:32], bits[32:]
    subkeys = g1.generate_subkeys(g1.bytes_to_bits(key), rounds)
    if decrypt:
        subkeys.reverse()
    rows = [{"round": 0, "subkey": "", "left": hx(left), "right": hx(right)}]
    for i in range(rounds):
        left, right = g1.feistel_round(left, right, subkeys[i])
        rows.append({"round": i + 1, "subkey": hx(subkeys[i]), "left": hx(left), "right": hx(right)})
    output = g2.bits_to_bytes(g1.FP(right + left))
    check = (g1.D_k if decrypt else g1.E_k)(block, key, rounds)
    assert output == check, "rozpis rund różni się od E_k/D_k"
    return {"input": block.hex(), "output": output.hex(), "decrypt": decrypt, "rows": rows}


# nagłówki kolumn tabeli bloków: (tryb, akcja) -> 4 kolumny
COLUMNS = {
    ("CBC", "encrypt"): ["P_i", "C_(i-1)", "P_i xor C_(i-1)", "C_i = E(P_i xor C_(i-1))"],
    ("CBC", "decrypt"): ["C_i", "C_(i-1)", "D(C_i)", "P_i = D(C_i) xor C_(i-1)"],
    ("CFB", "encrypt"): ["P_i", "C_(i-1)", "E(C_(i-1))", "C_i = P_i xor E(C_(i-1))"],
    ("CFB", "decrypt"): ["C_i", "C_(i-1)", "E(C_(i-1))", "P_i = C_i xor E(C_(i-1))"],
}


def make_section(action: str, mode: str, blocks: list, key: bytes, iv: bytes, rounds: int,
                 real_output: bytes) -> dict:
    """Tabela łańcucha bloków dla pierwszych MAX_STEPS bloków + rozpis rund pierwszego bloku.
    blocks = bloki wejściowe (przy szyfrowaniu: dane z paddingiem, przy deszyfrowaniu: szyfrogram).
    real_output = wynik z Lab6_gr_2 (po paddingu) - rozpis musi się z nim zgadzać."""
    E = lambda b: g1.E_k(b, key, rounds)
    D = lambda b: g1.D_k(b, key, rounds)
    shown = blocks[:MAX_STEPS]
    previous = iv                                    # C_0 = IV
    rows, outs, first_call = [], [], None
    for i, block in enumerate(shown):
        if (mode, action) == ("CBC", "encrypt"):
            mid = g2.xor_bytes(block, previous); out = E(mid); nxt = out; call = (mid, False)
        elif (mode, action) == ("CBC", "decrypt"):
            mid = D(block); out = g2.xor_bytes(mid, previous); nxt = block; call = (block, True)
        elif (mode, action) == ("CFB", "encrypt"):
            mid = E(previous); out = g2.xor_bytes(block, mid); nxt = out; call = (previous, False)
        else:                                        # CFB, decrypt
            mid = E(previous); out = g2.xor_bytes(block, mid); nxt = block; call = (previous, False)
        rows.append({"i": i + 1, "in": block.hex(), "prev": previous.hex(), "mid": mid.hex(), "out": out.hex()})
        outs.append(out)
        previous = nxt
        first_call = first_call or call
    assert g2.join_blocks(outs) == real_output[:8 * len(outs)], "rozpis różni się od wyniku Lab6_gr_2"
    return {"title": "Szyfrowanie" if action == "encrypt" else "Deszyfrowanie",
            "columns": COLUMNS[(mode, action)], "rows": rows,
            "total_blocks": len(blocks), "shown_blocks": len(shown),
            "trace": round_trace(first_call[0], key, rounds, first_call[1]) if shown else None}


def file_part(data: bytes, limit: int = 1024) -> dict:
    """Opis danych do wyświetlenia: długość, początek w hex, całość w base64 (do pobrania)."""
    return {"len": len(data), "hex": data[:limit].hex(), "truncated": len(data) > limit,
            "b64": base64.b64encode(data).decode()}


# ------------------------------------------------------------ obsługa żądania ----

def process(req: dict) -> dict:
    """Wykonuje szyfrowanie / deszyfrowanie / test odwracalności i buduje odpowiedź."""
    action = req.get("action")
    mode = str(req.get("mode", "CBC")).upper()
    if action not in ("encrypt", "decrypt", "roundtrip") or mode not in g2.MODES:
        raise ValueError("Nieznana akcja lub tryb.")
    try:
        rounds = int(req.get("rounds"))
    except (TypeError, ValueError):
        raise ValueError("Liczba rund musi być liczbą 1-16.")
    key = parse_key(req.get("key", ""))
    data = get_input(req, action)
    encrypt, decrypt = g2.MODES[mode]
    resp = {"action": action, "mode": mode, "rounds": rounds, "key_hex": key.hex(), "sections": []}

    if action in ("encrypt", "roundtrip"):
        iv = parse_iv(req.get("iv", ""))
        t = time.perf_counter()
        ciphertext = encrypt(data, key, iv, rounds)              # Lab6_gr_2
        resp["time_encrypt_ms"] = round((time.perf_counter() - t) * 1000, 1)
        resp["iv_hex"] = iv.hex()
        resp["padding_bytes"] = 8 - len(data) % 8
        resp["input_len"] = len(data)
        resp["ciphertext"] = file_part(iv + ciphertext)           # format pliku: IV + szyfrogram
        resp["sections"].append(make_section("encrypt", mode, g2.split_blocks(g2.pad(data)),
                                             key, iv, rounds, ciphertext))
    if action == "roundtrip":
        t = time.perf_counter()
        plain = decrypt(ciphertext, key, iv, rounds)
        resp["time_decrypt_ms"] = round((time.perf_counter() - t) * 1000, 1)
        resp["roundtrip_ok"] = plain == data
        resp["sections"].append(make_section("decrypt", mode, g2.split_blocks(ciphertext),
                                             key, iv, rounds, g2.pad(plain)))
    if action == "decrypt":
        if len(data) < 16:
            raise ValueError("Dane za krótkie: oczekiwano IV (8 B) + szyfrogram (min. 8 B).")
        iv, ciphertext = data[:8], data[8:]                      # IV jest na początku danych
        t = time.perf_counter()
        plain = decrypt(ciphertext, key, iv, rounds)             # rzuca ValueError przy złym kluczu
        resp["time_decrypt_ms"] = round((time.perf_counter() - t) * 1000, 1)
        resp["iv_hex"] = iv.hex()
        resp["input_len"] = len(data)
        resp["sections"].append(make_section("decrypt", mode, g2.split_blocks(ciphertext),
                                             key, iv, rounds, g2.pad(plain)))
    if action in ("decrypt", "roundtrip"):
        resp["plaintext"] = file_part(plain)
        try:
            resp["plaintext"]["text"] = plain.decode("utf-8")    # tekst, jeśli to poprawny UTF-8
        except UnicodeDecodeError:
            resp["plaintext"]["text"] = None
    return resp


class Handler(BaseHTTPRequestHandler):
    def send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        """Wysyła stronę główną."""
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "strona.html"), "rb") as f:
                self.send(200, f.read(), "text/html; charset=utf-8")
        else:
            self.send(404, b"404", "text/plain")

    def do_POST(self):
        """/api/process: JSON z formularza -> JSON z wynikiem albo {"error": komunikat}."""
        if self.path != "/api/process":
            return self.send(404, b"404", "text/plain")
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 4 * MAX_BYTES:
                raise ValueError("Żądanie jest za duże.")
            result, code = process(json.loads(self.rfile.read(length))), 200
        except (ValueError, TypeError, KeyError) as e:           # błędy użytkownika / złe dane
            result, code = {"error": str(e)}, 400
        self.send(code, json.dumps(result).encode("utf-8"), "application/json; charset=utf-8")

    def log_message(self, *args):                                # bez logów w konsoli
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    server = ThreadingHTTPServer((HOST, port), Handler)
    url = f"http://{HOST}:{port}"
    print("Strona działa:", url, "(Ctrl+C kończy)")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nKoniec.")


if __name__ == "__main__":
    main()
