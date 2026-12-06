#!/usr/bin/env python3
"""Inspection d'une ROM NES (iNES / NES 2.0) avant un romhack.

Usage :
    python nes_inspect.py jeu.nes                # rapport texte
    python nes_inspect.py jeu.nes --split out/   # + découpe PRG/CHR par banks
    python nes_inspect.py jeu.nes --split out/ --chr-png   # + aperçu CHR (Pillow)
    python nes_inspect.py jeu.nes --json         # rapport JSON

Ne modifie jamais le fichier d'origine.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import zlib
from pathlib import Path

PRG_UNIT = 16 * 1024
CHR_UNIT = 8 * 1024

# Mappers courants : nom, taille d'une bank PRG commutable, remarque.
MAPPERS = {
    0: ("NROM", None, "Pas de bank switching : cas idéal pour Ghidra."),
    1: ("MMC1 (SxROM)", 16 * 1024, "Banks PRG 16 Ko, dernière bank souvent fixe en $C000."),
    2: ("UxROM", 16 * 1024, "Bank 16 Ko commutable en $8000, dernière bank fixe en $C000."),
    3: ("CNROM", None, "PRG fixe, seule la CHR est commutée."),
    4: ("MMC3 (TxROM)", 8 * 1024, "Banks PRG 8 Ko, les deux dernières sont fixes."),
    5: ("MMC5 (ExROM)", 8 * 1024, "Mapper complexe."),
    7: ("AxROM", 32 * 1024, "Bank 32 Ko entière commutée en $8000."),
    9: ("MMC2 (PxROM)", 8 * 1024, ""),
    10: ("MMC4 (FxROM)", 16 * 1024, ""),
    11: ("Color Dreams", 32 * 1024, ""),
    19: ("Namco 163", 8 * 1024, ""),
    23: ("VRC2/VRC4", 8 * 1024, ""),
    66: ("GxROM", 32 * 1024, ""),
    69: ("Sunsoft FME-7", 8 * 1024, ""),
    71: ("Camerica/Codemasters", 16 * 1024, "Semblable à UxROM."),
}


def u16(lo: int, hi: int) -> int:
    return lo | (hi << 8)


def parse_header(h: bytes) -> dict:
    if len(h) < 16 or h[:4] != b"NES\x1a":
        raise ValueError("Signature iNES absente : ce n'est pas un fichier .nes valide.")
    f6, f7 = h[6], h[7]
    nes2 = (f7 & 0x0C) == 0x08
    mapper = (f6 >> 4) | (f7 & 0xF0)
    prg_units, chr_units = h[4], h[5]
    submapper = None
    if nes2:
        mapper |= (h[8] & 0x0F) << 8
        submapper = h[8] >> 4
        prg_units |= (h[9] & 0x0F) << 8
        chr_units |= (h[9] & 0xF0) << 4
    info = {
        "format": "NES 2.0" if nes2 else "iNES",
        "mapper": mapper,
        "submapper": submapper,
        "prg_size": prg_units * PRG_UNIT,
        "chr_size": chr_units * CHR_UNIT,
        "chr_ram": chr_units == 0,
        "mirroring": "4 écrans" if f6 & 0x08 else ("vertical" if f6 & 0x01 else "horizontal"),
        "battery_save": bool(f6 & 0x02),
        "trainer": bool(f6 & 0x04),
    }
    if not nes2 and any(h[12:16]):
        info["warning"] = "Octets 12-15 non nuls : header iNES 'sale', le mapper peut être faux."
    return info


def analyze(path: Path) -> tuple[dict, bytes, bytes]:
    data = path.read_bytes()
    hdr = parse_header(data[:16])
    off = 16 + (512 if hdr["trainer"] else 0)
    prg = data[off : off + hdr["prg_size"]]
    chr_ = data[off + hdr["prg_size"] : off + hdr["prg_size"] + hdr["chr_size"]]
    expected = off + hdr["prg_size"] + hdr["chr_size"]
    if len(prg) != hdr["prg_size"] or len(chr_) != hdr["chr_size"]:
        raise ValueError(f"Fichier tronqué : {len(data)} octets, {expected} attendus.")

    name, bank, note = MAPPERS.get(hdr["mapper"], ("inconnu", None, "Voir nesdev.org/wiki/Mapper"))
    # Les vecteurs sont dans les 6 derniers octets de la PRG (dernière bank, fixe pour la plupart des mappers).
    v = prg[-6:]
    vectors = {"NMI": u16(v[0], v[1]), "RESET": u16(v[2], v[3]), "IRQ": u16(v[4], v[5])}

    report = {
        "file": str(path),
        "size": len(data),
        "trailing_bytes": len(data) - expected,
        # Empreintes calculées sans le header, comme les bases de données ROM (No-Intro).
        "crc32_prg_chr": f"{zlib.crc32(prg + chr_):08X}",
        "sha1_prg_chr": hashlib.sha1(prg + chr_).hexdigest(),
        **hdr,
        "mapper_name": name,
        "mapper_note": note,
        "prg_bank_size": bank,
        "vectors": {k: f"${a:04X}" for k, a in vectors.items()},
    }
    return report, prg, chr_


def ghidra_hint(r: dict) -> str:
    prg = r["prg_size"]
    if r["mapper"] == 0:
        base = 0x8000 if prg == 32 * 1024 else 0xC000
        return (f"NROM : charge prg.bin en raw 6502 à ${base:04X}"
                f"{' (16 Ko miroir en $8000 et $C000)' if prg == 16 * 1024 else ''}, "
                f"entry {r['vectors']['RESET']}.")
    bank = r["prg_bank_size"]
    if bank:
        n = prg // bank
        return (f"{r['mapper_name']} : {n} banks de {bank // 1024} Ko. Analyse d'abord la dernière "
                f"(code de démarrage, vecteurs), mappée en ${0x10000 - bank:04X}. Ou mieux : ouvre le "
                ".nes directement avec l'extension GhidraNes, qui gère les banks.")
    return "Mapper inhabituel : utilise GhidraNes et vérifie le mapper sur le wiki NESdev."


def split(r: dict, prg: bytes, chr_: bytes, out: Path, chr_png: bool) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    written = []
    (out / "prg.bin").write_bytes(prg); written.append("prg.bin")
    bank = r["prg_bank_size"] or len(prg)
    for i in range(0, len(prg), bank):
        p = out / f"prg_bank{i // bank:02d}.bin"
        p.write_bytes(prg[i : i + bank]); written.append(p.name)
    if chr_:
        (out / "chr.bin").write_bytes(chr_); written.append("chr.bin")
        if chr_png:
            written.append(render_chr(chr_, out / "chr_preview.png"))
    return written


def render_chr(chr_: bytes, dest: Path) -> str:
    """Planche de toutes les tuiles 8x8 en 4 niveaux de gris (16 tuiles par ligne)."""
    try:
        from PIL import Image
    except ImportError:
        return "chr_preview.png ignoré (pip install pillow)"
    tiles = len(chr_) // 16
    cols, rows = 16, (tiles + 15) // 16
    img = Image.new("L", (cols * 8, rows * 8))
    px = img.load()
    shades = (0, 85, 170, 255)
    for t in range(tiles):
        tile = chr_[t * 16 : t * 16 + 16]
        ox, oy = (t % cols) * 8, (t // cols) * 8
        for y in range(8):
            lo, hi = tile[y], tile[y + 8]
            for x in range(8):
                bit = 7 - x
                px[ox + x, oy + y] = shades[((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)]
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(dest)
    return dest.name


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rom", type=Path)
    ap.add_argument("--split", type=Path, metavar="DOSSIER", help="découper PRG/CHR dans ce dossier")
    ap.add_argument("--chr-png", action="store_true", help="générer un aperçu des tuiles CHR")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    try:
        r, prg, chr_ = analyze(a.rom)
    except (OSError, ValueError) as e:
        print(f"Erreur : {e}", file=sys.stderr)
        return 1
    r["ghidra_hint"] = ghidra_hint(r)
    if a.split:
        r["written"] = split(r, prg, chr_, a.split, a.chr_png)

    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
        return 0
    k = lambda n: f"{n // 1024} Ko"
    print(f"Fichier      : {r['file']} ({r['size']} octets)")
    print(f"Format       : {r['format']}")
    sub = f", sous-mapper {r['submapper']}" if r["submapper"] else ""
    print(f"Mapper       : {r['mapper']} - {r['mapper_name']}{sub}")
    if r["mapper_note"]:
        print(f"               {r['mapper_note']}")
    print(f"PRG-ROM      : {k(r['prg_size'])}")
    print(f"CHR          : {'CHR-RAM (tuiles copiées par le code)' if r['chr_ram'] else k(r['chr_size'])}")
    print(f"Mirroring    : {r['mirroring']}")
    print(f"Sauvegarde   : {'oui (pile)' if r['battery_save'] else 'non'}")
    print(f"Vecteurs     : RESET {r['vectors']['RESET']}  NMI {r['vectors']['NMI']}  IRQ {r['vectors']['IRQ']}")
    print(f"CRC32        : {r['crc32_prg_chr']}  (sans header)")
    print(f"SHA-1        : {r['sha1_prg_chr']}")
    for key in ("warning",):
        if key in r:
            print(f"Attention    : {r[key]}")
    if r["trailing_bytes"]:
        print(f"Attention    : {r['trailing_bytes']} octets en trop en fin de fichier.")
    print(f"\nGhidra       : {r['ghidra_hint']}")
    if a.split:
        print(f"Écrit dans {a.split}/ : {', '.join(r['written'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
