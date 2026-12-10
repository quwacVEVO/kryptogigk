"""Testy strony WWW (serwer_www.py). Uruchomienie z folderu zad6:  python3 tests_www.py -v

Serwer startuje na wolnym porcie w osobnym wątku, a testy wysyłają do niego prawdziwe
żądania HTTP (tak jak robi to strona w przeglądarce).
"""
import base64
import json
import os
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import Lab6_gr_1 as g1
import Lab6_gr_2 as g2
import serwer_www as www

try:
    from Crypto.Cipher import DES
    from Crypto.Util.Padding import pad as lib_pad
    HAVE_LIB = True
except ImportError:
    HAVE_LIB = False

SAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
KEY_HEX = "133457799BBCDFF1"
KEY = bytes.fromhex(KEY_HEX)
IV_HEX = "0001020304050607"
IV = bytes.fromhex(IV_HEX)


class WwwTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), www.Handler)
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def post(self, payload, raw=None):
        """Wysyła POST /api/process; zwraca (kod HTTP, JSON odpowiedzi)."""
        body = raw if raw is not None else json.dumps(payload).encode()
        req = urllib.request.Request(self.url + "/api/process", data=body, method="POST")
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def req(self, **kw):
        """Domyślne ustawienia formularza, nadpisywane przez kw."""
        base = {"action": "encrypt", "mode": "CBC", "rounds": 16, "key": KEY_HEX, "iv": IV_HEX, "text": "Ala ma kota"}
        base.update(kw)
        return base

    # ------------------------------------------------------- strona i trasy ----

    def test_pages(self):
        with urllib.request.urlopen(self.url + "/") as r:
            html = r.read().decode("utf-8")
            self.assertEqual(r.status, 200)
        self.assertIn("Szyfrowanie DES", html)
        for path in ("/nie_ma", "/api/process"):                  # nieistniejąca trasa; GET na API
            with self.assertRaises(urllib.error.HTTPError) as cm:
                urllib.request.urlopen(self.url + path)
            self.assertEqual(cm.exception.code, 404)
        req = urllib.request.Request(self.url + "/zle", data=b"{}", method="POST")
        with self.assertRaises(urllib.error.HTTPError) as cm:
            urllib.request.urlopen(req)
        self.assertEqual(cm.exception.code, 404)

    # --------------------------------------------------- szyfrowanie tekstu ----

    def test_encrypt_matches_lab6_gr_2(self):
        for mode in g2.MODES:
            for rounds in (1, 2, 4, 8, 16):
                with self.subTest(mode=mode, rounds=rounds):
                    code, j = self.post(self.req(mode=mode, rounds=rounds, text="Zażółć gęślą jaźń"))
                    self.assertEqual(code, 200)
                    expected = IV + g2.MODES[mode][0]("Zażółć gęślą jaźń".encode("utf-8"), KEY, IV, rounds)
                    self.assertEqual(base64.b64decode(j["ciphertext"]["b64"]), expected)
                    self.assertEqual(j["iv_hex"], IV_HEX)

    @unittest.skipUnless(HAVE_LIB, "brak pycryptodome")
    def test_encrypt_matches_pycryptodome(self):
        data = "Ala ma kota, a kot ma Alę.".encode("utf-8")
        code, j = self.post(self.req(mode="CBC", text=data.decode()))
        self.assertEqual(base64.b64decode(j["ciphertext"]["b64"])[8:],
                         DES.new(KEY, DES.MODE_CBC, IV).encrypt(lib_pad(data, 8)))
        code, j = self.post(self.req(mode="CFB", text=data.decode()))
        self.assertEqual(base64.b64decode(j["ciphertext"]["b64"])[8:],
                         DES.new(KEY, DES.MODE_CFB, IV, segment_size=64).encrypt(lib_pad(data, 8)))

    def test_decrypt_hex_text(self):
        """Szyfrogram z odpowiedzi (hex) wklejony w pole tekstowe -> oryginalny tekst."""
        for mode in g2.MODES:
            _, enc = self.post(self.req(mode=mode, text="Zażółć gęślą"))
            _, dec = self.post(self.req(action="decrypt", mode=mode, iv="", text=enc["ciphertext"]["hex"]))
            with self.subTest(mode=mode):
                self.assertEqual(dec["plaintext"]["text"], "Zażółć gęślą")

    def test_hex_with_whitespace_accepted(self):
        _, enc = self.post(self.req(text="abc"))
        spaced = " \n".join(enc["ciphertext"]["hex"][i:i + 8] for i in range(0, len(enc["ciphertext"]["hex"]), 8))
        code, dec = self.post(self.req(action="decrypt", text=spaced))
        self.assertEqual((code, dec["plaintext"]["text"]), (200, "abc"))

    def test_empty_text_and_random_iv(self):
        code, a = self.post(self.req(text="", iv=""))
        _, b = self.post(self.req(text="", iv=""))
        self.assertEqual(code, 200)
        self.assertEqual(a["ciphertext"]["len"], 16)               # IV 8 B + 1 blok paddingu
        self.assertEqual(a["padding_bytes"], 8)
        self.assertNotEqual(a["iv_hex"], b["iv_hex"])              # IV losowy za każdym razem

    def test_key_as_text(self):
        _, j = self.post(self.req(key="password"))
        self.assertEqual(j["key_hex"], b"password".hex())

    # ------------------------------------------------------------- pliki ----

    def test_roundtrip_sample_files(self):
        """Pliki próbne z repozytorium przez 'szyfruj i deszyfruj' (obie tryby, 2 rundy)."""
        files = [os.path.join(SAMPLES, d, f) for d in ("text_samples", "bmp_samples")
                 for f in sorted(os.listdir(os.path.join(SAMPLES, d)))]
        self.assertEqual(len(files), 7)
        for path in files:
            raw = g2.read_file(path)
            for mode in g2.MODES:
                with self.subTest(file=os.path.basename(path), mode=mode):
                    code, j = self.post(self.req(action="roundtrip", mode=mode, rounds=2, text="",
                                                 file_b64=base64.b64encode(raw).decode()))
                    self.assertEqual(code, 200)
                    self.assertTrue(j["roundtrip_ok"])
                    self.assertEqual(base64.b64decode(j["plaintext"]["b64"]), raw)
                    self.assertEqual(j["ciphertext"]["len"], 8 + (len(raw) // 8 + 1) * 8)

    def test_decrypt_file_made_by_lab6_gr_2(self):
        """Plik zaszyfrowany funkcją z Lab6_gr_2 (IV + szyfrogram) da się odszyfrować na stronie."""
        raw = os.urandom(1000)
        blob = IV + g2.encrypt_cfb(raw, KEY, IV, 8)
        code, j = self.post(self.req(action="decrypt", mode="CFB", rounds=8, text="",
                                     file_b64=base64.b64encode(blob).decode()))
        self.assertEqual(code, 200)
        self.assertEqual(base64.b64decode(j["plaintext"]["b64"]), raw)
        self.assertIsNone(j["plaintext"]["text"])                  # losowe bajty to nie UTF-8

    def test_large_output_truncated_but_complete_download(self):
        raw = os.urandom(5000)
        _, j = self.post(self.req(rounds=2, text="", file_b64=base64.b64encode(raw).decode()))
        self.assertTrue(j["ciphertext"]["truncated"])
        self.assertEqual(len(j["ciphertext"]["hex"]), 2048)
        self.assertEqual(len(base64.b64decode(j["ciphertext"]["b64"])), j["ciphertext"]["len"])

    # -------------------------------------------------------- rozpis kroków ----

    def test_steps_table_and_trace(self):
        data = "x" * 500                                           # 63 bloków -> rozpisane tylko 40
        for mode in g2.MODES:
            for rounds in (2, 16):
                _, j = self.post(self.req(mode=mode, rounds=rounds, text=data))
                s = j["sections"][0]
                with self.subTest(mode=mode, rounds=rounds):
                    self.assertEqual((s["total_blocks"], s["shown_blocks"], len(s["rows"])), (63, 40, 40))
                    self.assertEqual(len(s["trace"]["rows"]), rounds + 1)       # IP + każda runda
                    ct = base64.b64decode(j["ciphertext"]["b64"])
                    first_out = s["rows"][0]["out"]
                    self.assertEqual(first_out, ct[8:16].hex())                 # tabela = prawdziwy szyfrogram
                    if mode == "CBC":   # wejście E_k = P1 xor IV, wynik = C1
                        self.assertEqual(s["trace"]["output"], ct[8:16].hex())
                    else:               # CFB: E_k(IV) = strumień klucza
                        self.assertEqual(s["trace"]["output"], g1.E_k(IV, KEY, rounds).hex())

    def test_roundtrip_has_two_sections(self):
        _, j = self.post(self.req(action="roundtrip"))
        self.assertEqual([s["title"] for s in j["sections"]], ["Szyfrowanie", "Deszyfrowanie"])
        self.assertTrue(j["roundtrip_ok"])
        self.assertTrue(j["sections"][1]["trace"]["decrypt"] == (j["mode"] == "CBC"))

    # ------------------------------------------------------------- błędy ----

    def test_errors_return_400_with_message(self):
        _, ok = self.post(self.req(text="tajne"))
        good_hex = ok["ciphertext"]["hex"]
        bad_requests = {
            "klucz za krótki": self.req(key="abc"),
            "klucz nie-hex 16 zn.": self.req(key="zzzzzzzzzzzzzzzz"),
            "iv za krótki": self.req(iv="0011"),
            "iv nie-hex": self.req(iv="zzzzzzzzzzzzzzzz"),
            "rounds 0": self.req(rounds=0),
            "rounds 17": self.req(rounds=17),
            "rounds tekst": self.req(rounds="abc"),
            "rounds brak": {k: v for k, v in self.req().items() if k != "rounds"},
            "zły tryb": self.req(mode="ECB"),
            "zła akcja": self.req(action="hack"),
            "decrypt: nie-hex": self.req(action="decrypt", text="to nie hex"),
            "decrypt: za krótkie": self.req(action="decrypt", text="0011223344"),
            "decrypt: ucięte": self.req(action="decrypt", text=good_hex[:-2]),
            "zły base64": self.req(file_b64="!!!nie base64!!!"),
            "za duży plik": self.req(file_b64=base64.b64encode(bytes(www.MAX_BYTES + 1)).decode()),
        }
        for name, payload in bad_requests.items():
            with self.subTest(case=name):
                code, j = self.post(payload)
                self.assertEqual(code, 400)
                self.assertTrue(j["error"])
        code, j = self.post(None, raw=b"to nie json")
        self.assertEqual(code, 400)

    def test_wrong_key_on_decrypt(self):
        """Zły klucz: prawie zawsze błąd paddingu (400), nigdy oryginał."""
        _, enc = self.post(self.req(text="Bardzo tajna wiadomość"))
        errors = 0
        for _ in range(40):
            code, j = self.post(self.req(action="decrypt", key=os.urandom(8).hex(), text=enc["ciphertext"]["hex"]))
            if code == 400:
                errors += 1
                self.assertIn("padding", j["error"].lower())
            else:
                self.assertNotEqual(j["plaintext"]["text"], "Bardzo tajna wiadomość")
        self.assertGreater(errors, 34)


if __name__ == "__main__":
    unittest.main()
