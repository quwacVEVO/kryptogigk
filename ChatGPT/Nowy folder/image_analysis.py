"""Lossless image encryption container, visual outputs, and experiment/report generation."""
from __future__ import annotations
import csv
import json
import time
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from modes_files import crypt_bytes, random_iv

MAGIC = b"FIMG1"


def _save_container(path: Path, payload: dict, ciphertext: bytes) -> None:
    meta = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    path.write_bytes(MAGIC + len(meta).to_bytes(4, "big") + meta + ciphertext)


def _load_container(path: Path) -> tuple[dict, bytes]:
    raw = path.read_bytes()
    if len(raw) < 9 or not raw.startswith(MAGIC):
        raise ValueError("Nieznany lub uszkodzony format zaszyfrowanego obrazu.")
    meta_len = int.from_bytes(raw[5:9], "big")
    if 9 + meta_len > len(raw):
        raise ValueError("Uszkodzony nagłówek kontenera obrazu.")
    try:
        meta = json.loads(raw[9:9 + meta_len].decode("utf-8"))
        required = {"format", "mode", "size", "raw_length", "rounds", "cipher_mode", "iv"}
        if not isinstance(meta, dict) or not required.issubset(meta):
            raise ValueError("Brak wymaganych pól w metadanych obrazu.")
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Uszkodzone metadane JSON kontenera obrazu: {exc}") from exc
    return meta, raw[9 + meta_len:]


def _bytes_to_image(data: bytes, ref_im: Image.Image) -> Image.Image:
    expected = len(ref_im.tobytes())
    buf = data[:expected].ljust(expected, b"\0")
    out_im = Image.frombytes(ref_im.mode, ref_im.size, buf)
    if ref_im.mode == "P":
        palette = ref_im.getpalette()
        if palette:
            out_im.putpalette(palette)
    return out_im


def verify_images(original_path: str, decrypted_path: str) -> bool:
    """Check whether two images match pixel-for-pixel (and palette for mode P)."""
    with Image.open(original_path) as im1, Image.open(decrypted_path) as im2:
        im1.load()
        im2.load()
        same_palette = True
        if im1.mode == "P" or im2.mode == "P":
            same_palette = im1.getpalette() == im2.getpalette()
        return (
            im1.mode == im2.mode
            and im1.size == im2.size
            and im1.tobytes() == im2.tobytes()
            and same_palette
        )


def encrypt_image(
    input_path: str,
    output_path: str,
    key: bytes,
    mode: str = "CBC",
    rounds: int = 16,
    iv: bytes | None = None,
) -> dict:
    with Image.open(input_path) as im:
        if im.format not in {"BMP", "PNG"}:
            raise ValueError("Obsługiwane formaty wejściowe: BMP i PNG.")
        im.load()
        raw = im.tobytes()
        iv_used = None if mode.upper() == "ECB" else (iv or random_iv())
        cipher = crypt_bytes(raw, key, mode, iv_used, rounds, decrypt=False, padding=True)
        meta = {
            "format": im.format,
            "mode": im.mode,
            "size": list(im.size),
            "raw_length": len(raw),
            "rounds": rounds,
            "cipher_mode": mode.upper(),
            "iv": iv_used.hex() if iv_used else None,
            "palette": im.getpalette() if im.mode == "P" else None,
        }
        _save_container(Path(output_path), meta, cipher)

        # Save visual preview of encrypted pixels as PNG (for inspection).
        preview_ext = ".bmp" if im.format == "BMP" else ".png"
        try:
            _bytes_to_image(cipher, im).save(f"{output_path}.preview{preview_ext}")
        except (ValueError, OSError):
            pass
        return meta


def decrypt_image(
    input_path: str,
    output_path: str,
    key: bytes,
    verify_against: str | None = None,
) -> bool:
    meta, cipher = _load_container(Path(input_path))
    iv = bytes.fromhex(meta["iv"]) if meta["iv"] else None
    plain = crypt_bytes(cipher, key, meta["cipher_mode"], iv, meta["rounds"], decrypt=True, padding=True)
    if len(plain) != meta["raw_length"]:
        raise ValueError("Długość odzyskanych pikseli jest niezgodna z metadanymi.")
    im = Image.frombytes(meta["mode"], tuple(meta["size"]), plain)
    if meta["mode"] == "P" and meta.get("palette"):
        im.putpalette(meta["palette"])
    im.save(output_path, format=meta["format"])
    if verify_against is not None:
        return verify_images(verify_against, output_path)
    return True


def entropy(data: bytes) -> float:
    if not data:
        return 0.0
    counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
    p = counts[counts > 0] / len(data)
    return float(-(p * np.log2(p)).sum())


def _histogram(data: bytes, mode: str, path: Path, title: str) -> None:
    arr = np.frombuffer(data, dtype=np.uint8)
    plt.figure(figsize=(9, 4))
    if mode in {"RGB", "RGBA"} and len(arr) >= 3:
        channels = 3 if mode == "RGB" else 4
        trimmed = arr[: (len(arr) // channels) * channels].reshape(-1, channels)
        x = np.arange(256)
        for idx, (color, label) in enumerate((("red", "R"), ("green", "G"), ("blue", "B"))):
            counts = np.bincount(trimmed[:, idx], minlength=256)
            plt.plot(x, counts, color=color, alpha=0.85, linewidth=1.2, label=label)
        plt.legend()
    else:
        plt.hist(arr, bins=256, range=(0, 256), color="steelblue", alpha=0.85)
    plt.title(title)
    plt.xlabel("Wartość bajtu / kanału")
    plt.ylabel("Liczba wystąpień")
    plt.xlim(0, 255)
    plt.tight_layout()
    plt.savefig(path, dpi=140)
    plt.close()


def _make_sample(path: Path) -> None:
    w, h = 512, 320
    a = np.zeros((h, w, 3), dtype=np.uint8)
    a[:, : w // 3] = [220, 40, 40]
    a[:, w // 3 : 2 * w // 3] = [30, 180, 70]
    a[:, 2 * w // 3 :] = [40, 70, 220]
    a[:, ::8] = [255, 255, 255]
    a[::8, :] = [20, 20, 20]
    Image.fromarray(a, "RGB").save(path)


def analyze_image(
    input_path: str | None,
    results_dir: str = "results",
    key: bytes | None = None,
) -> list[dict]:
    out = Path(results_dir)
    out.mkdir(parents=True, exist_ok=True)
    source = Path(input_path) if input_path else out / "sample.png"
    if not input_path:
        _make_sample(source)

    with Image.open(source) as im:
        im.load()
        raw = im.tobytes()
        key = key or bytes.fromhex("133457799BBCDFF1")
        bands = len(im.getbands())
        rows: list[dict] = []
        mode_images: dict[str, Image.Image] = {}
        error_visuals: dict[str, tuple[Image.Image, np.ndarray]] = {}

        _histogram(raw, im.mode, out / "hist_original.png", "Histogram obrazu oryginalnego")

        # Flip 1 bit safely inside the image pixel region (away from the padding block when possible).
        num_img_blocks = len(raw) // 8
        flip_idx = (num_img_blocks // 2) * 8 if num_img_blocks >= 2 else 0

        for mode in ("ECB", "CBC", "CFB"):
            iv = None if mode == "ECB" else random_iv()
            t0 = time.perf_counter()
            cipher = crypt_bytes(raw, key, mode, iv, 16, decrypt=False, padding=True)
            enc_t = time.perf_counter() - t0

            t0 = time.perf_counter()
            recovered = crypt_bytes(cipher, key, mode, iv, 16, decrypt=True, padding=True)
            dec_t = time.perf_counter() - t0

            (out / f"{mode.lower()}_cipher.bin").write_bytes(cipher)
            enc_im = _bytes_to_image(cipher, im)
            enc_im.save(out / f"{mode.lower()}_encrypted.png")
            mode_images[mode] = enc_im

            _histogram(
                cipher[: len(raw)],
                im.mode,
                out / f"hist_{mode.lower()}.png",
                f"Histogram szyfrogramu {mode}",
            )

            # 1-bit error propagation (decrypt without unpadding so tiny images do not fail).
            damaged_cipher = bytearray(cipher)
            damaged_cipher[flip_idx] ^= 1
            broken_full = crypt_bytes(
                bytes(damaged_cipher), key, mode, iv, 16, decrypt=True, padding=False
            )
            broken = broken_full[: len(raw)]

            raw_arr = np.frombuffer(raw, dtype=np.uint8)
            brk_arr = np.frombuffer(broken, dtype=np.uint8)
            diff_bytes = raw_arr != brk_arr
            if len(raw) % bands == 0:
                diff_pixels_mask = np.any(diff_bytes.reshape(-1, bands), axis=1)
                damaged_pixels = int(np.count_nonzero(diff_pixels_mask))
                diff_map = diff_pixels_mask.reshape(im.size[1], im.size[0]).astype(np.uint8) * 255
            else:
                damaged_pixels = int(diff_bytes.sum())
                diff_map = np.zeros((im.size[1], im.size[0]), dtype=np.uint8)

            damaged_blocks = sum(
                raw[i : i + 8] != broken[i : i + 8] for i in range(0, len(raw), 8)
            )

            broken_im = _bytes_to_image(broken, im)
            broken_im.save(out / f"error_{mode.lower()}.png")
            error_visuals[mode] = (broken_im, diff_map)

            if recovered == raw:
                _bytes_to_image(recovered, im).save(out / f"{mode.lower()}_roundtrip.png")

            rows.append(
                {
                    "mode": mode,
                    "rounds": 16,
                    "encrypt_s": enc_t,
                    "decrypt_s": dec_t,
                    "KB_per_s": (len(raw) / 1024 / enc_t if enc_t else 0.0),
                    "entropy": entropy(cipher[: len(raw)]),
                    "roundtrip_ok": recovered == raw,
                    "damaged_blocks": damaged_blocks,
                    "damaged_pixels": damaged_pixels,
                }
            )

        # Combined visual comparison: Original vs ECB vs CBC vs CFB.
        fig, axes = plt.subplots(1, 4, figsize=(16, 4))
        for ax, (title, img_obj) in zip(
            axes,
            [
                ("Oryginał", im),
                ("ECB", mode_images["ECB"]),
                ("CBC", mode_images["CBC"]),
                ("CFB", mode_images["CFB"]),
            ],
        ):
            ax.imshow(np.asarray(img_obj.convert("RGB")))
            ax.set_title(title)
            ax.axis("off")
        fig.tight_layout()
        fig.savefig(out / "modes_comparison.png", dpi=140)
        plt.close(fig)

        # Visual summary of 1-bit error propagation (decrypted image + difference map).
        fig, axes = plt.subplots(3, 2, figsize=(10, 10))
        for row_idx, mode in enumerate(("ECB", "CBC", "CFB")):
            broken_im, diff_map = error_visuals[mode]
            axes[row_idx, 0].imshow(np.asarray(broken_im.convert("RGB")))
            axes[row_idx, 0].set_title(f"{mode} – obraz po zmianie 1 bitu")
            axes[row_idx, 0].axis("off")
            axes[row_idx, 1].imshow(diff_map, cmap="hot", vmin=0, vmax=255)
            axes[row_idx, 1].set_title(
                f"{mode} – mapa różnic ({rows[row_idx]['damaged_blocks']} bloków, "
                f"{rows[row_idx]['damaged_pixels']} px)"
            )
            axes[row_idx, 1].axis("off")
        fig.tight_layout()
        fig.savefig(out / "error_propagation.png", dpi=140)
        plt.close(fig)

        # Round-count experiment (2, 4, 8, 16) for ECB and CBC: images + histograms.
        round_rows: list[dict] = []
        fig_hist, axes_hist = plt.subplots(2, 4, figsize=(14, 6))
        fig_img, axes_img = plt.subplots(2, 4, figsize=(14, 6))
        for r_i, r in enumerate((2, 4, 8, 16)):
            for m_i, mode in enumerate(("ECB", "CBC")):
                iv = None if mode == "ECB" else random_iv()
                c = crypt_bytes(raw, key, mode, iv, r, decrypt=False, padding=True)
                (out / f"{mode.lower()}_{r}rounds.bin").write_bytes(c)
                r_im = _bytes_to_image(c, im)
                r_im.save(out / f"{mode.lower()}_{r}rounds.png")

                axes_img[m_i, r_i].imshow(np.asarray(r_im.convert("RGB")))
                axes_img[m_i, r_i].set_title(f"{mode}, {r} rund")
                axes_img[m_i, r_i].axis("off")

                axes_hist[m_i, r_i].hist(
                    np.frombuffer(c[: len(raw)], dtype=np.uint8), bins=64, range=(0, 256)
                )
                axes_hist[m_i, r_i].set_title(f"{mode}, {r} rund")
                round_rows.append({"mode": mode, "rounds": r, "entropy": entropy(c[: len(raw)])})

        fig_img.tight_layout()
        fig_img.savefig(out / "rounds_images.png", dpi=140)
        plt.close(fig_img)

        fig_hist.tight_layout()
        fig_hist.savefig(out / "rounds_histograms.png", dpi=140)
        plt.close(fig_hist)

        with (out / "timings.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

        with (out / "rounds.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(round_rows[0]))
            writer.writeheader()
            writer.writerows(round_rows)

        md = [
            "# Raport analizy DES",
            "",
            f"Obraz: `{source}` (`{im.size[0]}x{im.size[1]}`, tryb `{im.mode}`)",
            "",
            f"Entropia danych wejściowych: **{entropy(raw):.4f} bit/bajt**",
            "",
            "| Tryb | Szyfrowanie [s] | Deszyfrowanie [s] | KB/s | Entropia szyfrogramu | Uszkodzone bloki | Uszkodzone piksele |",
            "|---|---:|---:|---:|---:|---:|---:|",
        ]
        for x in rows:
            md.append(
                f"| {x['mode']} | {x['encrypt_s']:.6f} | {x['decrypt_s']:.6f} | "
                f"{x['KB_per_s']:.2f} | {x['entropy']:.4f} | {x['damaged_blocks']} | {x['damaged_pixels']} |"
            )
        md += ["", "## Wpływ liczby rund", "", "| Tryb | Rundy | Entropia |", "|---|---:|---:|"]
        for x in round_rows:
            md.append(f"| {x['mode']} | {x['rounds']} | {x['entropy']:.4f} |")

        report = "\n".join(md)
        (out / "report_tables.md").write_text(report, encoding="utf-8")
        print(report)
        return rows
