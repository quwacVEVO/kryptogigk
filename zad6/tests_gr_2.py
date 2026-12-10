"""Testy Grupy 2 (na prawdziwym DES z Grupy 1). Uruchomienie z folderu zad6:

    python3 tests_gr_2.py -v

Szyfr blokowy to E_k / D_k z Lab6_gr_1.py. Biblioteka pycryptodome (jeśli jest zainstalowana)
służy tylko jako niezależny wzorzec: CBC/CFB z Lab6_gr_2.py przy 16 rundach muszą dać
dokładnie te same bajty co standardowy DES.
"""
import os
import random
import subprocess
import sys
import tempfile
import unittest

import Lab6_gr_1
import Lab6_gr_2 as g2

try:
    from Crypto.Cipher import DES
    from Crypto.Util.Padding import pad as lib_pad
    HAVE_LIB = True
except ImportError:
    HAVE_LIB = False

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(HERE, "..")                       # text_samples/ i bmp_samples/
KEY = bytes.fromhex("133457799BBCDFF1")
IV = bytes.fromhex("0001020304050607")
SHORT = [0, 1, 7, 8, 9, 15, 16, 17, 1000]                # różne długości plików
LONG = 100_000
ROUNDS = list(range(1, 17))                              # cały dozwolony zakres


# ------------------------------------------------ funkcje pomocnicze ----

class TestHelpers(unittest.TestCase):
    def test_bits_roundtrip_and_order(self):
        self.assertEqual(g2.bytes_to_bits(b"\x80\x01"), [1] + [0] * 14 + [1])
        self.assertEqual(g2.bytes_to_bits(b""), [])
        for _ in range(100):
            data = os.urandom(random.randint(0, 20))
            self.assertEqual(g2.bits_to_bytes(g2.bytes_to_bits(data)), data)

    def test_bits_agree_with_group1(self):
        """Nasze konwersje bitów są zgodne z tymi z Grupy 1 (ta sama kolejność Big-Endian)."""
        data = os.urandom(8)
        self.assertEqual(g2.bytes_to_bits(data), Lab6_gr_1.bytes_to_bits(data))

    def test_bits_to_bytes_bad_length(self):
        with self.assertRaises(ValueError):
            g2.bits_to_bytes([1, 0, 1])

    def test_pad_unpad_all_lengths(self):
        for n in range(0, 40):
            data = os.urandom(n)
            padded = g2.pad(data)
            self.assertEqual(len(padded) % 8, 0)
            self.assertGreater(len(padded), n)            # zawsze coś dodane (PKCS#7)
            self.assertEqual(g2.unpad(padded), data)
        self.assertEqual(g2.pad(b"abcdefgh"), b"abcdefgh" + b"\x08" * 8)
        self.assertEqual(g2.pad(b"abc"), b"abc" + b"\x05" * 5)

    def test_unpad_rejects_bad_padding(self):
        bad = [b"", b"1234567", b"1234567\x00", b"1234567\x09", b"12345\x01\x02\x03",
               b"1234\x04\x04\x04\x05"]
        for data in bad:
            with self.assertRaises(ValueError, msg=repr(data)):
                g2.unpad(data)

    def test_split_join(self):
        data = os.urandom(32)
        blocks = g2.split_blocks(data)
        self.assertEqual(len(blocks), 4)
        self.assertTrue(all(len(b) == 8 for b in blocks))
        self.assertEqual(g2.join_blocks(blocks), data)
        self.assertEqual(g2.split_blocks(b""), [])
        with self.assertRaises(ValueError):
            g2.split_blocks(b"123")

    def test_xor_bytes(self):
        self.assertEqual(g2.xor_bytes(b"\xff" * 8, b"\x0f" * 8), b"\xf0" * 8)
        a = os.urandom(8)
        self.assertEqual(g2.xor_bytes(a, a), bytes(8))
        with self.assertRaises(ValueError):
            g2.xor_bytes(b"1", b"12")


# ------------------------------------------------------ tryby CBC / CFB ----

class TestModes(unittest.TestCase):
    def test_roundtrip_all_rounds(self):
        """Krótkie dane, wszystkie liczby rund 1..16, oba tryby."""
        for mode, (enc, dec) in g2.MODES.items():
            for n in SHORT:
                for rounds in ROUNDS:
                    with self.subTest(mode=mode, length=n, rounds=rounds):
                        data = os.urandom(n)
                        ct = enc(data, KEY, IV, rounds)
                        self.assertEqual(len(ct), (n // 8 + 1) * 8)
                        self.assertEqual(dec(ct, KEY, IV, rounds), data)

    def test_roundtrip_long(self):
        """Długie dane (100 000 B) dla 2 i 16 rund."""
        for mode, (enc, dec) in g2.MODES.items():
            for rounds in (2, 16):
                with self.subTest(mode=mode, rounds=rounds):
                    data = os.urandom(LONG)
                    self.assertEqual(dec(enc(data, KEY, IV, rounds), KEY, IV, rounds), data)

    def test_random_keys_and_ivs(self):
        for mode, (enc, dec) in g2.MODES.items():
            for _ in range(200):
                key, iv = os.urandom(8), os.urandom(8)
                rounds = random.choice(ROUNDS)
                data = os.urandom(random.randint(0, 100))
                with self.subTest(mode=mode):
                    self.assertEqual(dec(enc(data, key, iv, rounds), key, iv, rounds), data)

    @unittest.skipUnless(HAVE_LIB, "brak pycryptodome")
    def test_against_pycryptodome(self):
        """16 rund: CBC i CFB (pełny blok 64 b) bajt w bajt jak w standardowej bibliotece DES."""
        for n in SHORT + [LONG]:
            data = os.urandom(n)
            padded = lib_pad(data, 8)
            with self.subTest(length=n):
                self.assertEqual(g2.encrypt_cbc(data, KEY, IV, 16),
                                 DES.new(KEY, DES.MODE_CBC, IV).encrypt(padded))
                self.assertEqual(g2.encrypt_cfb(data, KEY, IV, 16),
                                 DES.new(KEY, DES.MODE_CFB, IV, segment_size=64).encrypt(padded))
        # i w drugą stronę: bibliotekowy szyfrogram deszyfrujemy naszym kodem
        data = os.urandom(123)
        self.assertEqual(g2.decrypt_cbc(DES.new(KEY, DES.MODE_CBC, IV).encrypt(lib_pad(data, 8)), KEY, IV, 16), data)
        self.assertEqual(g2.decrypt_cfb(DES.new(KEY, DES.MODE_CFB, IV, segment_size=64).encrypt(lib_pad(data, 8)),
                                        KEY, IV, 16), data)

    def test_cbc_first_block_by_hand(self):
        """C1 = E(P1 xor IV)."""
        data = b"ABCDEFGH"
        self.assertEqual(g2.encrypt_cbc(data, KEY, IV)[:8], Lab6_gr_1.E_k(g2.xor_bytes(data, IV), KEY))

    def test_cfb_first_block_by_hand(self):
        """C1 = P1 xor E(IV)."""
        data = b"ABCDEFGH"
        self.assertEqual(g2.encrypt_cfb(data, KEY, IV)[:8], g2.xor_bytes(data, Lab6_gr_1.E_k(IV, KEY)))

    def test_identical_blocks_differ(self):
        """W przeciwieństwie do ECB: te same bloki jawne dają różne bloki szyfrogramu."""
        data = b"AAAAAAAA" * 8
        for mode, (enc, _) in g2.MODES.items():
            for rounds in (2, 16):
                blocks = g2.split_blocks(enc(data, KEY, IV, rounds))
                with self.subTest(mode=mode, rounds=rounds):
                    self.assertEqual(len(set(blocks)), len(blocks))

    def test_iv_and_rounds_change_ciphertext(self):
        for mode, (enc, _) in g2.MODES.items():
            with self.subTest(mode=mode):
                base = enc(b"tajne dane!", KEY, IV, 2)
                self.assertNotEqual(base, enc(b"tajne dane!", KEY, bytes(8), 2))
                self.assertNotEqual(base, enc(b"tajne dane!", KEY, IV, 4))

    def test_rounds_validation(self):
        """rounds spoza 1..16 (lub nie-liczba) -> ValueError, także przy deszyfrowaniu."""
        for enc, dec in g2.MODES.values():
            for bad in (0, -1, 17, 100, 2.5, "2", None):
                with self.assertRaises(ValueError, msg=repr(bad)):
                    enc(b"abc", KEY, IV, bad)
                with self.assertRaises(ValueError, msg=repr(bad)):
                    dec(bytes(8), KEY, IV, bad)

    def test_bad_key_or_iv_length(self):
        for enc, dec in g2.MODES.values():
            for bad in (b"", b"1234567", b"123456789"):
                with self.assertRaises(ValueError):
                    enc(b"abc", bad, IV)
                with self.assertRaises(ValueError):
                    enc(b"abc", KEY, bad)
                with self.assertRaises(ValueError):
                    dec(bytes(8), bad, IV)
                with self.assertRaises(ValueError):
                    dec(bytes(8), KEY, bad)

    def test_bad_ciphertext_length(self):
        for _, dec in g2.MODES.values():
            for bad in (b"", b"1234567", b"123456789"):
                with self.assertRaises(ValueError):
                    dec(bad, KEY, IV)

    def test_wrong_rounds_on_decrypt_does_not_give_plaintext(self):
        for mode, (enc, dec) in g2.MODES.items():
            data = b"Ala ma kota, a kot ma Ale."
            ct = enc(data, KEY, IV, 4)
            try:
                result = dec(ct, KEY, IV, 8)
            except ValueError:
                continue
            with self.subTest(mode=mode):
                self.assertNotEqual(result, data)


class TestErrorDetection(unittest.TestCase):
    def test_wrong_key_detected(self):
        """Zły klucz: nigdy nie zwraca oryginału, prawie zawsze wykrywa to błędem paddingu.
        (Padding to tylko 'sprawdzian' - ok. 1/256 złych kluczy może przypadkiem przejść.)"""
        for mode, (enc, dec) in g2.MODES.items():
            for rounds in (2, 16):
                detected, trials = 0, 300
                for _ in range(trials):
                    data = os.urandom(random.randint(0, 40))
                    ct = enc(data, KEY, IV, rounds)
                    try:
                        self.assertNotEqual(dec(ct, os.urandom(8), IV, rounds), data)
                    except ValueError:
                        detected += 1
                with self.subTest(mode=mode, rounds=rounds):
                    self.assertGreater(detected, 0.9 * trials)

    def test_corrupted_padding_detected(self):
        """Zmiana ostatniego bloku szyfrogramu psuje padding -> ValueError (nie zawieszenie)."""
        for mode, (enc, dec) in g2.MODES.items():
            caught = 0
            for _ in range(100):
                ct = bytearray(enc(os.urandom(20), KEY, IV, 16))
                ct[-1] ^= 0xFF
                try:
                    dec(bytes(ct), KEY, IV, 16)
                except ValueError:
                    caught += 1
            with self.subTest(mode=mode):
                self.assertGreater(caught, 90)

    def test_error_propagation(self):
        """Zmiana 1 bitu szyfrogramu w bloku nr 2 (16 rund):
        CBC: blok 2 zniszczony, blok 3 ma jeden zmieniony bit, reszta OK.
        CFB: blok 2 ma jeden zmieniony bit, blok 3 zniszczony, reszta OK."""
        E, D = Lab6_gr_1.E_k, Lab6_gr_1.D_k
        data = bytes(range(48))                      # 6 bloków + blok paddingu
        original = g2.split_blocks(g2.pad(data))
        for mode in ("CBC", "CFB"):
            ct = bytearray(g2.MODES[mode][0](data, KEY, IV, 16))
            ct[8] ^= 0x01                            # 1 bit w bloku nr 2 (indeks 1)
            # deszyfrujemy ręcznie bez unpad, żeby zobaczyć wszystkie bloki
            prev, plain = IV, []
            for b in g2.split_blocks(bytes(ct)):
                plain.append(g2.xor_bytes(D(b, KEY, 16), prev) if mode == "CBC"
                             else g2.xor_bytes(b, E(prev, KEY, 16)))
                prev = b
            diff = [bin(int.from_bytes(a, "big") ^ int.from_bytes(b, "big")).count("1")
                    for a, b in zip(plain, original)]
            with self.subTest(mode=mode):
                self.assertEqual(diff[0], 0)
                self.assertEqual(sum(diff[3:]), 0)   # dalsze bloki nietknięte
                if mode == "CBC":
                    self.assertGreater(diff[1], 10)  # blok 2 zniszczony
                    self.assertEqual(diff[2], 1)     # blok 3: dokładnie 1 bit
                else:
                    self.assertEqual(diff[1], 1)     # blok 2: dokładnie 1 bit
                    self.assertGreater(diff[2], 10)  # blok 3 zniszczony


# ------------------------------------------------------------- pliki ----

class TestFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.dir, name)

    def test_file_roundtrip_various_sizes(self):
        for mode in g2.MODES:
            for n in SHORT + [LONG]:
                with self.subTest(mode=mode, length=n):
                    data = os.urandom(n)
                    g2.write_file(self.path("in"), data)
                    g2.encrypt_file(self.path("in"), self.path("enc"), KEY, IV, mode, 2)
                    enc = g2.read_file(self.path("enc"))
                    self.assertEqual(enc[:8], IV)                      # format: IV + szyfrogram
                    self.assertEqual(len(enc), 8 + (n // 8 + 1) * 8)
                    g2.decrypt_file(self.path("enc"), self.path("out"), KEY, IV, mode, 2)
                    self.assertEqual(g2.read_file(self.path("out")), data)

    def test_sample_files(self):
        """Pliki próbne z repozytorium (tekst 0 B-5 kB, BMP 49 kB i 786 kB), 2 i 16 rund.
        Dla 16 rund szyfrogram porównywany z biblioteką DES."""
        samples = sorted(os.path.join(SAMPLES, d, f) for d in ("text_samples", "bmp_samples")
                         for f in os.listdir(os.path.join(SAMPLES, d)))
        self.assertGreaterEqual(len(samples), 7)
        for sample in samples:
            original = g2.read_file(sample)
            for mode in g2.MODES:
                for rounds in (2, 16):
                    with self.subTest(file=os.path.basename(sample), mode=mode, rounds=rounds):
                        g2.encrypt_file(sample, self.path("enc"), KEY, IV, mode, rounds)
                        g2.decrypt_file(self.path("enc"), self.path("out"), KEY, None, mode, rounds)
                        self.assertEqual(g2.read_file(self.path("out")), original)
                        if rounds == 16 and HAVE_LIB:
                            lib = (DES.new(KEY, DES.MODE_CBC, IV) if mode == "CBC"
                                   else DES.new(KEY, DES.MODE_CFB, IV, segment_size=64))
                            self.assertEqual(g2.read_file(self.path("enc")), IV + lib.encrypt(lib_pad(original, 8)))

    def test_text_utf8_file(self):
        text = "Zażółć gęślą jaźń - szyfrowanie DES\n" * 5
        g2.write_file(self.path("in"), text.encode("utf-8"))
        g2.encrypt_file(self.path("in"), self.path("enc"), KEY, IV, "CBC")
        g2.decrypt_file(self.path("enc"), self.path("out"), KEY, None, "CBC")
        self.assertEqual(g2.read_file(self.path("out")).decode("utf-8"), text)

    def test_mode_name_case_insensitive_and_unknown(self):
        g2.write_file(self.path("in"), b"abc")
        g2.encrypt_file(self.path("in"), self.path("enc"), KEY, IV, "cbc")
        with self.assertRaises(ValueError):
            g2.encrypt_file(self.path("in"), self.path("enc"), KEY, IV, "XYZ")

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            g2.read_file(self.path("nie_ma"))
        with self.assertRaises(FileNotFoundError):
            g2.encrypt_file(self.path("nie_ma"), self.path("o"), KEY, IV, "CBC")
        with self.assertRaises(FileNotFoundError):
            g2.decrypt_file(self.path("nie_ma"), self.path("o"), KEY, IV, "CBC")
        with self.assertRaises(FileNotFoundError):
            g2.read_key(self.path("nie_ma"))

    def test_read_key_formats(self):
        g2.write_file(self.path("k_raw"), KEY)
        g2.write_file(self.path("k_hex"), KEY.hex().encode() + b"\n")
        g2.write_file(self.path("k_text"), b"password")
        self.assertEqual(g2.read_key(self.path("k_raw")), KEY)
        self.assertEqual(g2.read_key(self.path("k_hex")), KEY)
        self.assertEqual(g2.read_key(self.path("k_text")), b"password")
        bad = {"empty": b"", "short": b"abc", "long": b"x" * 9, "nonhex16": b"zzzzzzzzzzzzzzzz",
               "binary_long": bytes(range(200, 220))}
        for name, content in bad.items():
            g2.write_file(self.path(name), content)
            with self.subTest(case=name), self.assertRaises(ValueError):
                g2.read_key(self.path(name))

    def test_decrypt_wrong_key_writes_nothing(self):
        g2.write_file(self.path("in"), b"bardzo tajny plik" * 3)
        for mode in g2.MODES:
            g2.encrypt_file(self.path("in"), self.path("enc"), KEY, IV, mode)
            fails = 0
            for _ in range(50):
                if os.path.exists(self.path("out")):
                    os.remove(self.path("out"))
                try:
                    g2.decrypt_file(self.path("enc"), self.path("out"), os.urandom(8), None, mode)
                except ValueError:
                    fails += 1
                    self.assertFalse(os.path.exists(self.path("out")))   # przy błędzie brak pliku
            with self.subTest(mode=mode):
                self.assertGreater(fails, 40)

    def test_decrypt_damaged_files(self):
        g2.write_file(self.path("in"), b"x" * 30)
        g2.encrypt_file(self.path("in"), self.path("enc"), KEY, IV, "CBC")
        enc = g2.read_file(self.path("enc"))
        cases = {"pusty": b"", "tylko_iv": enc[:8], "ucięty": enc[:-3]}
        for name, content in cases.items():
            g2.write_file(self.path("bad"), content)
            with self.subTest(case=name), self.assertRaises(ValueError):
                g2.decrypt_file(self.path("bad"), self.path("out"), KEY, None, "CBC")
        with self.assertRaises(ValueError):                              # niezgodny IV
            g2.decrypt_file(self.path("enc"), self.path("out"), KEY, bytes(8), "CBC")

    def test_cli(self):
        """Interfejs konsolowy: poprawny przebieg oraz błędy bez tracebacka."""
        script = os.path.join(HERE, "Lab6_gr_2.py")

        def run(*args):
            return subprocess.run([sys.executable, script, *args], capture_output=True, text=True,
                                  timeout=60, cwd=HERE)
        g2.write_file(self.path("in"), b"dane do CLI")
        g2.write_file(self.path("key"), KEY.hex().encode())
        for mode in g2.MODES:
            r = run("encrypt", mode, self.path("in"), self.path("enc"), self.path("key"), "--rounds", "4")
            self.assertEqual(r.returncode, 0, r.stderr)
            r = run("decrypt", mode, self.path("enc"), self.path("out"), self.path("key"), "--rounds", "4")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(g2.read_file(self.path("out")), b"dane do CLI")
        errors = [("encrypt", "CBC", self.path("brak"), self.path("o"), self.path("key")),   # brak pliku
                  ("encrypt", "CBC", self.path("in"), self.path("o"), self.path("brak")),    # brak klucza
                  ("encrypt", "CBC", self.path("in"), self.path("o"), self.path("in")),      # zły format klucza
                  ("encrypt", "CBC", self.path("in"), self.path("o"), self.path("key"), "--rounds", "17")]
        for args in errors:
            r = run(*args)
            with self.subTest(args=args[2:]):
                self.assertEqual(r.returncode, 1)
                self.assertIn("BŁĄD", r.stdout)
                self.assertNotIn("Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
