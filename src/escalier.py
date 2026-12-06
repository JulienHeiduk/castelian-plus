#!/usr/bin/env python3
"""L'Escalier gardé : tour 2 de Castelian+ (v2, sans plateformes qui s'effondrent).

Une spirale qui tourne toujours vers la droite : sur chaque étage, un chemin solide de 9 cases
gardé par des ennemis, puis un escalier de 6 marches (sans ennemi) vers l'étage suivant.

Ennemis retenus : uniquement des boules qui roulent, aucun ennemi qui saute.
  10 / 60  boule qui fait l'aller-retour sur son étage : mortelle, insensible au tir -> la sauter
Écartés :
  30 / 20  ennemis qui sautent ou rebondissent (choix de conception)
  70       boule rapide
  50 / 40  monte-et-descend : entre deux étages, il bouche presque tout le passage
"""
from __future__ import annotations

ANGLES = 16
S, DOOR = 0x81, 0x83
ROLL, ROLL2, FAST, BOB, VERT = 0x10, 0x60, 0x70, 0x30, 0x50
STAIR = 6
GAP = STAIR + 1
PATH_LEN = 9

# Pour chaque étage : ennemis (index de case sur le chemin, code) ; B/E = porte bonus / sortie
FLOORS = [
    {"enemies": []},                                   # 0 : rez-de-chaussée, départ
    {"enemies": [(5, ROLL)]},                          # 1 : une boule à sauter
    {"enemies": [(2, ROLL), (6, ROLL2)], "bonus": 7},  # 2 : deux boules, porte bonus
    {"enemies": [(3, ROLL2)]},                         # 3 : une boule
    {"enemies": [(2, ROLL), (6, ROLL2)]},              # 4 : deux boules
    {"enemies": [(2, ROLL), (6, ROLL2)]},              # 5 : deux boules
    {"enemies": [(4, ROLL)], "exit": 7, "len": 8},     # 6 : une boule devant la sortie
]
BONUS_TO_FLOOR = 4
TIME = 150


def layout():
    rows, arr = [], [0]
    for k, fl in enumerate(FLOORS):
        rows.append(1 + GAP * k)
        base = (arr[k] + fl.get("len", PATH_LEN) - 1) % ANGLES
        arr.append((base + GAP) % ANGLES)
    return rows, arr


def build_grid():
    g = [[0] * ANGLES for _ in range(256)]
    rows, arr = layout()
    bonus = exit_ = None
    for k, fl in enumerate(FLOORS):
        r, n = rows[k], fl.get("len", PATH_LEN)
        if k == 0:
            for a in range(ANGLES):
                g[r][a] = S
        for i in range(n):
            g[r][(arr[k] + i) % ANGLES] = S
        for i, code in fl["enemies"]:
            g[r + 1][(arr[k] + i) % ANGLES] = code
        for key in ("bonus", "exit"):
            if key in fl:
                a = (arr[k] + fl[key]) % ANGLES
                for d in range(1, 4):
                    g[r + d][a] = DOOR
                if key == "bonus":
                    bonus = (a, r + 1)
                else:
                    exit_ = (a, r + 1)
        if k < len(FLOORS) - 1:
            base = (arr[k] + n - 1) % ANGLES
            for j in range(1, STAIR + 1):
                g[r + j][(base + j) % ANGLES] = S
    pa, pr = arr[BONUS_TO_FLOOR], rows[BONUS_TO_FLOOR] + 1
    for d in range(3):
        g[pr + d][pa] = DOOR
    params = {"temps": TIME, "sortie": exit_, "bonus": bonus, "limite": exit_[1] + 7,
              "passage": (pa, pr), "ascenseur": [], "liste91": [], "liste82": []}
    return g, params


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour2.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(to_text(g, prm, 1).replace("# Castelian - tour 2", "# L'Escalier garde - tour 2", 1),
                   encoding="utf-8")
    print(out, "sortie", prm["sortie"], "bonus", prm["bonus"], "passage", prm["passage"])
