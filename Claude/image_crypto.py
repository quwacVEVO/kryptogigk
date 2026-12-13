# -*- coding: utf-8 -*-
"""
GRUPA 3 - Szyfrowanie obrazow i analiza.

    python image_crypto.py maketest test.bmp
    python image_crypto.py encrypt test.bmp enc.bmp --mode ecb --key random --iv random --rounds 16
    python image_crypto.py decrypt enc.bmp dec.bmp --mode ecb --key klucz.txt --iv <hex> --rounds 16
    python image_crypto.py analyze test.bmp --outdir results

BMP: naglowek (bfOffBits pierwszych bajtow) zostaje jawny, szyfrowane sa bajty pikseli.
PNG: piksele wczytywane przez Pillow (naglowek = wymiary i tryb pozostaja jawne),
     zapis bezstratny do PNG.
Dla ECB/CBC ostatnie <8 bajtow pikseli (jesli sa) zostaje niezaszyfrowane, zeby
rozmiar obrazu sie nie zmienil; CFB szyfruje wszystko (obcina strumien).
"""
import argparse
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

import modes
from modes import BLOCK, parse_key, random_key, random_iv, KeyFormatError, DesLabError
import des_core


# ---------------------------------------------------------------------------
# Piksele
# ---------------------------------------------------------------------------

def encrypt_pixels(pix, key, mode, iv, rounds):
    if mode == "cfb":
        return modes.cfb_encrypt(pix, key, iv, rounds)
    n = len(pix) - len(pix) % BLOCK
    return modes.encrypt(pix[:n], key, mode, iv, rounds) + pix[n:]


def decrypt_pixels(pix, key, mode, iv, rounds):
    if mode == "cfb":
        return modes.cfb_decrypt(pix, key, iv, rounds)
    n = len(pix) - len(pix) % BLOCK
    return modes.decrypt(pix[:n], key, mode, iv, rounds) + pix[n:]


# ---------------------------------------------------------------------------
# Wczytanie / zapis obrazu z rozdzieleniem naglowka i pikseli
# ---------------------------------------------------------------------------

def load_image(path):
    """Zwraca (fmt, header, pixels, meta)."""
    if not os.path.isfile(path):
        raise FileNotFoundError("brak pliku: %s" % path)
    with open(path, "rb") as f:
        raw = f.read()
    if raw[:2] == b"BM":
        off = int.from_bytes(raw[10:14], "little")
        if not 14 <= off <= len(raw):
            raise DesLabError("uszkodzony naglowek BMP")
        return "bmp", raw[:off], raw[off:], None
    if raw[:8] == b"\x89PNG\r\n\x1a\n":
        with Image.open(path) as img:
            if img.mode not in ("RGB", "RGBA", "L"):
                img = img.convert("RGB")
            return "png", b"", img.tobytes(), (img.mode, img.size)
    raise DesLabError("obslugiwane sa tylko pliki BMP i PNG")


def save_image(path, fmt, header, pixels, meta):
    if fmt == "bmp":
        with open(path, "wb") as f:
            f.write(header + pixels)
    else:
        mode, size = meta
        Image.frombytes(mode, size, pixels).save(path, format="PNG")


def process_image(in_path, out_path, key, mode, iv, rounds, decrypt=False):
    fmt, header, pix, meta = load_image(in_path)
    fn = decrypt_pixels if decrypt else encrypt_pixels
    out = fn(pix, key, mode, iv, rounds)
    save_image(out_path, fmt, header, out, meta)
    return out


# ---------------------------------------------------------------------------
# Obraz testowy (duze jednolite obszary -> dobrze widac slabosc ECB)
# ---------------------------------------------------------------------------

def make_test_image(path, size=(256, 256)):
    w, h = size
    img = Image.new("RGB", size, (245, 245, 245))
    d = ImageDraw.Draw(img)
    m, g = w // 12, w // 25   # margines i odstep proporcjonalne do rozmiaru
    mh, gh = h // 12, h // 25
    d.rectangle([m, mh, w // 2 - g, h // 2 - gh], fill=(30, 90, 200))
    d.ellipse([w // 2 + g, mh, w - m, h // 2 - gh], fill=(230, 180, 20))
    d.polygon([(w // 4, h // 2 + gh), (m, h - mh), (w // 2 - g, h - mh)], fill=(200, 40, 40))
    d.rectangle([w // 2 + g, h // 2 + gh, w - m, h - mh], fill=(40, 160, 70))
    if w >= 128:
        d.text((w * 3 // 4 - 10, h * 3 // 4 - 5), "DES", fill=(255, 255, 255))
    img.save(path)
    return path


# ---------------------------------------------------------------------------
# Analizy
# ---------------------------------------------------------------------------

def _to_array(fmt, header, pix, meta, ref_path):
    """Zamiana bajtow pikseli na tablice do wyswietlenia (podmiana pikseli w oryginale)."""
    if fmt == "bmp":
        import io
        return np.array(Image.open(io.BytesIO(header + pix)).convert("RGB"))
    mode, size = meta
    return np.array(Image.frombytes(mode, size, pix).convert("RGB"))


def entropy(data):
    counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
    p = counts[counts > 0] / len(data)
    return float(-(p * np.log2(p)).sum())


def chi2_uniform(data):
    counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
    exp = len(data) / 256.0
    return float(((counts - exp) ** 2 / exp).sum())


def flip_bit(data, byte_index, bit=7):
    b = bytearray(data)
    b[byte_index] ^= (1 << bit)
    return bytes(b)


def damaged_blocks(a, b):
    """Lista (nr_bloku, liczba_rozniacych_sie_bitow)."""
    res = []
    for i in range(0, min(len(a), len(b)), BLOCK):
        diff = sum(bin(x ^ y).count("1") for x, y in zip(a[i:i + BLOCK], b[i:i + BLOCK]))
        if diff:
            res.append((i // BLOCK, diff))
    return res


def avalanche(rounds, trials=300, seed=1):
    """Srednia liczba zmienionych bitow szyfrogramu (z 64) po zmianie 1 bitu tekstu."""
    rng = np.random.RandomState(seed)
    tot = 0
    for _ in range(trials):
        k = int.from_bytes(rng.bytes(8), "big")
        x = int.from_bytes(rng.bytes(8), "big")
        bit = int(rng.randint(0, 64))
        y1 = des_core.encrypt_int(x, k, rounds)
        y2 = des_core.encrypt_int(x ^ (1 << bit), k, rounds)
        tot += bin(y1 ^ y2).count("1")
    return tot / trials


def analyze(img_path, outdir, rounds=16, key=None, iv=None, repeats=3):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs(outdir, exist_ok=True)
    key = key or random_key()
    iv = iv or random_iv()
    fmt, header, pix, meta = load_image(img_path)
    ext = "." + fmt
    lines = ["# Wyniki analizy (Grupa 3)", "",
             "Obraz: `%s` (%s, %d bajtow pikseli = %d blokow 64-bit)" % (
                 os.path.basename(img_path), fmt.upper(), len(pix), len(pix) // BLOCK),
             "Klucz: `%s`, IV: `%s`, rundy: %d, powtorzen pomiaru: %d (bierzemy minimum)" % (
                 key.hex().upper(), iv.hex().upper(), rounds, repeats), ""]

    # 1) szyfrowanie / deszyfrowanie / czasy
    enc, timing = {}, []
    for m in modes.MODES:
        te, td = [], []
        for _ in range(repeats):
            t0 = time.perf_counter()
            c = encrypt_pixels(pix, key, m, iv, rounds)
            te.append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            p = decrypt_pixels(c, key, m, iv, rounds)
            td.append(time.perf_counter() - t0)
        ok = p == pix
        enc[m] = c
        save_image(os.path.join(outdir, "enc_%s%s" % (m, ext)), fmt, header, c, meta)
        save_image(os.path.join(outdir, "dec_%s%s" % (m, ext)), fmt, header, p, meta)
        kb = len(pix) / 1024.0
        timing.append((m.upper(), min(te), min(td), kb / min(te), kb / min(td), ok))

    lines += ["## Czas szyfrowania i deszyfrowania", "",
              "| Tryb | Szyfrowanie [s] | Deszyfrowanie [s] | Szyfr. [KB/s] | Deszyfr. [KB/s] | Odszyfrowany == oryginal |",
              "|---|---|---|---|---|---|"]
    for t in timing:
        lines.append("| %s | %.3f | %.3f | %.1f | %.1f | %s |" % t)
    with open(os.path.join(outdir, "timing.csv"), "w") as f:
        f.write("mode,enc_s,dec_s,enc_kBps,dec_kBps,roundtrip_ok\n")
        for t in timing:
            f.write("%s,%.4f,%.4f,%.1f,%.1f,%s\n" % t)

    # 2) porownanie obrazow + histogramy
    arrays = [("Oryginal", _to_array(fmt, header, pix, meta, img_path))]
    arrays += [(m.upper(), _to_array(fmt, header, enc[m], meta, img_path)) for m in modes.MODES]
    fig, ax = plt.subplots(2, 4, figsize=(16, 7.5))
    for j, (title, arr) in enumerate(arrays):
        ax[0, j].imshow(arr)
        ax[0, j].set_title(title)
        ax[0, j].axis("off")
        for c, col in enumerate(("r", "g", "b")):
            ax[1, j].hist(arr[:, :, c].ravel(), bins=256, range=(0, 256),
                          color=col, alpha=0.5, histtype="stepfilled")
        ax[1, j].set_title("Histogram pikseli - %s" % title)
        ax[1, j].set_xlim(0, 255)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "porownanie_trybow.png"), dpi=110)
    plt.close(fig)

    lines += ["", "## Statystyki bajtow pikseli", "",
              "| Obraz | Entropia [bit/bajt] (max 8) | Chi^2 wzgledem rozkladu jednostajnego (255 st. swobody, ~255 = losowe) |",
              "|---|---|---|"]
    lines.append("| Oryginal | %.3f | %.0f |" % (entropy(pix), chi2_uniform(pix)))
    for m in modes.MODES:
        lines.append("| %s | %.3f | %.0f |" % (m.upper(), entropy(enc[m]), chi2_uniform(enc[m])))

    # 3) propagacja bledu: 1 bit w srodku szyfrogramu
    nblocks = len(pix) // BLOCK
    target_block = int(nblocks * 0.3) + 7   # blok w srodku wiersza, w obrebie ksztaltu
    byte_idx = target_block * BLOCK + 3
    lines += ["", "## Propagacja bledu", "",
              "Zmieniono 1 bit w bajcie %d szyfrogramu (blok nr %d)." % (byte_idx, target_block), "",
              "| Tryb | Uszkodzone bloki (nr: liczba blednych bitow) | Liczba uszkodzonych blokow |",
              "|---|---|---|"]
    prop_imgs = []
    for m in modes.MODES:
        bad = flip_bit(enc[m], byte_idx)
        p = decrypt_pixels(bad, key, m, iv, rounds)
        dmg = damaged_blocks(pix, p)
        lines.append("| %s | %s | %d |" % (m.upper(), ", ".join("%d: %d" % d for d in dmg), len(dmg)))
        save_image(os.path.join(outdir, "propagacja_%s%s" % (m, ext)), fmt, header, p, meta)
        prop_imgs.append((m.upper(), _to_array(fmt, header, p, meta, img_path)))
    orig_arr = arrays[0][1]
    fig, ax = plt.subplots(1, 3, figsize=(15, 5))
    for j, (title, arr) in enumerate(prop_imgs):
        diff = np.any(arr != orig_arr, axis=2)
        ys, xs = np.nonzero(diff)
        show = arr.copy()
        show[diff] = [255, 0, 255]
        if len(ys):
            cy, cx = int(ys.mean()), int(xs.mean())
            y0, x0 = max(cy - 8, 0), max(cx - 24, 0)
            show = show[y0:y0 + 17, x0:x0 + 48]
        ax[j].imshow(show, interpolation="nearest")
        ax[j].set_title("%s: uszkodzone piksele (magenta), %d szt." % (title, int(diff.sum())))
        ax[j].axis("off")
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "propagacja_bledu.png"), dpi=110)
    plt.close(fig)

    # 4) wplyw liczby rund
    rlist = [2, 4, 8, 16]
    fig, ax = plt.subplots(3, 4, figsize=(16, 11))
    lines += ["", "## Wplyw liczby rund (2, 4, 8, 16)", "",
              "| Rundy | Efekt lawinowy (sr. zmienionych bitow z 64 przy zmianie 1 bitu) | Entropia ECB | Chi^2 ECB | Entropia CBC | Chi^2 CBC |",
              "|---|---|---|---|---|---|"]
    for j, r in enumerate(rlist):
        ce = encrypt_pixels(pix, key, "ecb", iv, r)
        cc = encrypt_pixels(pix, key, "cbc", iv, r)
        save_image(os.path.join(outdir, "rundy_%02d_ecb%s" % (r, ext)), fmt, header, ce, meta)
        ae = _to_array(fmt, header, ce, meta, img_path)
        ac = _to_array(fmt, header, cc, meta, img_path)
        ax[0, j].imshow(ae); ax[0, j].set_title("ECB, %d rund" % r); ax[0, j].axis("off")
        ax[1, j].imshow(ac); ax[1, j].set_title("CBC, %d rund" % r); ax[1, j].axis("off")
        ax[2, j].hist(np.frombuffer(ce, dtype=np.uint8), bins=256, range=(0, 256), color="gray")
        ax[2, j].set_title("Histogram ECB, %d rund" % r)
        lines.append("| %d | %.2f | %.3f | %.0f | %.3f | %.0f |" % (
            r, avalanche(r), entropy(ce), chi2_uniform(ce), entropy(cc), chi2_uniform(cc)))
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "wplyw_rund.png"), dpi=110)
    plt.close(fig)

    lines += ["", "Pliki: `porownanie_trybow.png`, `propagacja_bledu.png`, `wplyw_rund.png`, "
              "`enc_*`, `dec_*`, `propagacja_*`, `rundy_*`, `timing.csv`.", ""]
    with open(os.path.join(outdir, "WYNIKI.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _key_arg(v, outfile_hint):
    if v == "random":
        k = random_key()
        kf = outfile_hint + ".key.txt"
        with open(kf, "w") as f:
            f.write(k.hex().upper() + "\n")
        print("Wylosowany klucz: %s (zapisany w %s)" % (k.hex().upper(), kf))
        return k
    if os.path.isfile(v):
        return modes.read_key_file(v)
    return parse_key(v)


def _iv_arg(v, mode):
    if mode == "ecb":
        return b"\x00" * 8
    if v is None or v == "random":
        iv = random_iv()
        print("Wylosowany IV: %s" % iv.hex().upper())
        return iv
    return parse_key(v)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Szyfrowanie obrazow BMP/PNG szyfrem DES (ECB/CBC/CFB)")
    sub = ap.add_subparsers(dest="cmd")
    mk = sub.add_parser("maketest")
    mk.add_argument("outfile")
    for name in ("encrypt", "decrypt"):
        p = sub.add_parser(name)
        p.add_argument("infile")
        p.add_argument("outfile")
        p.add_argument("--mode", default="cbc", choices=modes.MODES)
        p.add_argument("--key", required=True, help="'random', plik z kluczem albo 16 cyfr hex")
        p.add_argument("--iv", help="'random' albo 16 cyfr hex (dla CBC/CFB)")
        p.add_argument("--rounds", type=int, default=16)
    an = sub.add_parser("analyze")
    an.add_argument("infile")
    an.add_argument("--outdir", default="results")
    an.add_argument("--rounds", type=int, default=16)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "maketest":
            make_test_image(args.outfile)
            print("Zapisano obraz testowy %s" % args.outfile)
        elif args.cmd in ("encrypt", "decrypt"):
            if args.cmd == "decrypt" and args.key == "random":
                raise KeyFormatError("do deszyfrowania podaj klucz uzyty przy szyfrowaniu")
            key = _key_arg(args.key, args.outfile)
            iv = _iv_arg(args.iv, args.mode)
            t0 = time.perf_counter()
            process_image(args.infile, args.outfile, key, args.mode, iv, args.rounds,
                          decrypt=(args.cmd == "decrypt"))
            print("OK: %s %s -> %s (%s, %d rund) w %.2f s" % (
                args.cmd, args.infile, args.outfile, args.mode.upper(), args.rounds,
                time.perf_counter() - t0))
        elif args.cmd == "analyze":
            print(analyze(args.infile, args.outdir, args.rounds))
        else:
            ap.print_help()
            return 2
    except (DesLabError, FileNotFoundError, ValueError, OSError) as e:
        print("BLAD: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
