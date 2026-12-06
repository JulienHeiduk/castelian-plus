"""Banc d'essai : la tour k testée seule, les tours d'avant remplacées par des tours triviales.

Tour triviale : un sol tout autour (ligne 1) et la porte de sortie à l'angle 1, juste à droite du départ.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from cynes import NES, NES_INPUT_START, NES_INPUT_RIGHT, NES_INPUT_UP
from castelian_towers import build
from emu import pos, tower_index

import os
# ROM d'origine : variable d'environnement CASTELIAN_ROM, sinon rom/castelian.nes à la racine du dépôt
ROM = Path(os.environ.get("CASTELIAN_ROM", Path(__file__).resolve().parent.parent / "rom" / "castelian.nes"))
WORK = Path(os.environ.get("TMPDIR", "/tmp")) / "castelian_bench"


def trivial():
    g = [[0] * 16 for _ in range(256)]
    for a in range(16):
        g[1][a] = 0x81
    for d in range(1, 4):
        g[1 + d][1] = 0x83
    p = {"temps": 100, "sortie": (1, 2), "bonus": (8, 2), "limite": 9, "passage": (0, 2),
         "ascenseur": [], "liste91": [], "liste82": []}
    return g, p


def make_rom(k, g, p, base=None):
    rom = open(base or ROM, "rb").read()
    towers = {t: trivial() for t in range(k)}
    towers[k] = (g, p)
    return build(rom, towers)


def boot(rom_bytes, name=None):
    import os
    name = name or f"bench_{os.getpid()}.nes"
    WORK.mkdir(exist_ok=True)
    path = WORK / name
    path.write_bytes(rom_bytes)
    return NES(str(path))


def _press(nes, btn, n):
    for _ in range(n):
        nes.controller = btn
        nes.step(1)


def wait_start(nes, k, max_frames=6000):
    """Attend que la tour k commence (grenouille posée au départ)."""
    for _ in range(max_frames):
        nes.controller = 0
        nes.step(1)
        if tower_index(nes) == k and pos(nes) == (0, 2.0) and nes[0xBB] in (0x80, 0x90, 0xA0):
            _press(nes, 0, 20)
            return True
    raise RuntimeError(f"la tour {k + 1} n'a pas commencé")


def reach_tower(rom_bytes, k):
    nes = boot(rom_bytes)
    # écran titre -> partie
    for i in range(600):
        _press(nes, NES_INPUT_START if i % 20 < 2 else 0, 1)
        if nes[0xBB] in (0x80, 0x90, 0xA0) and pos(nes) == (0, 2.0) and i > 100:
            break
    for t in range(k):
        wait_start(nes, t)
        _press(nes, NES_INPUT_RIGHT, 20)
        _press(nes, NES_INPUT_UP, 10)
    wait_start(nes, k)
    return nes
