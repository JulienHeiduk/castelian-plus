#!/usr/bin/env python3
"""Captures d'écran pour la notice et la soluce : chaque tour jouée par le pilote sur le banc d'essai
(tours précédentes triviales), plus l'écran titre, la barre d'état et l'écran de fin."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent                                # racine du dépôt
sys.path.insert(0, str(ROOT / "src"))
from PIL import Image
from cynes import NES
import bench
from castelian_towers import from_text, build, load_dir, apply_title
from test_tours import play_tower, finished
from emu import tower_index

OUT = HERE / "build" / "shots"
OUT.mkdir(parents=True, exist_ok=True)


def save(frame, path, crop=None, scale=2):
    im = Image.fromarray(frame[:, :, :3])
    if crop:
        im = im.crop(crop)
    im.resize((im.width * scale, im.height * scale), Image.NEAREST).save(path)


def tower(k):
    g, p = from_text((ROOT / "towers" / f"tour{k + 1}.txt").read_text(encoding="utf-8"))
    nes = bench.reach_tower(bench.make_rom(k, g, p), k)
    start = nes.save()
    for attempt in range(8):
        if attempt:
            nes.load(start)
            for _ in range(11 * attempt):
                nes.controller = 0
                nes.step(1)
        log = []
        play_tower(nes, k, OUT, log)
        if finished(nes, k):
            print(f"tour {k + 1} : réussie (essai {attempt + 1})", flush=True)
            if k == 7:
                for i in range(1700):
                    nes.controller = 0
                    f = nes.step(1)
                save(f, HERE / "build" / "fin.png", crop=(0, 16, 256, 224))
            return True
        print(f"tour {k + 1} : essai {attempt + 1} raté", flush=True)
    return False


# capture retenue pour chaque tour (n° d'étape du parcours, voir build/shots)
CHOIX = {1: 2, 2: 2, 3: 4, 4: 2, 5: 4, 6: 4, 7: 6, 8: 6}


def title_and_hud():
    """Écran titre de la ROM Castelian+ reconstruite, et la barre d'état (vies, temps, score, tour)."""
    rom = bench.ROM.read_bytes()
    buf = bytearray(build(rom, load_dir(rom, ROOT / "towers")))
    apply_title(buf, "PLUS", 2, 25)
    nes = bench.boot(bytes(buf))
    for _ in range(1200):
        nes.controller = 0
        f = nes.step(1)
    save(f, HERE / "build" / "titre.png", crop=(0, 8, 256, 232))
    shot = Image.open(OUT / "t4_02.png")
    shot.crop((0, 168, 256, 208)).resize((768, 120), Image.NEAREST).save(HERE / "build" / "hud.png")


def pick():
    for k, i in CHOIX.items():
        Image.open(OUT / f"t{k}_{i:02d}.png").crop((0, 8, 256, 216)).resize((512, 416), Image.NEAREST) \
            .save(HERE / "build" / f"ecran{k}.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["choix"]:
        pick()
        title_and_hud()
    else:
        for k in [int(x) - 1 for x in args] or range(8):
            tower(k)
        pick()
        title_and_hud()
