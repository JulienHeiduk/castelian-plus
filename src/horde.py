#!/usr/bin/env python3
"""La Horde : tour 4 de Castelian+.

Une spirale qui tourne vers la droite, comme l'Escalier gardé, mais avec des étages plus longs
(12 cases) couverts de rebondisseurs (code 30), le seul ennemi qu'on peut abattre.

Comportement mesuré dans la tour 4 :
  - le rebondisseur sautille sur place tant que la grenouille est loin ou à une autre hauteur ;
  - quand la grenouille arrive à ~4 angles sur son étage, il se met à bondir vers elle
    (il l'atteint en ~2 s) ;
  - trois tirs (A, grenouille tournée vers lui) le détruisent : +100 points.
Il faut donc s'arrêter, tirer trois fois, avancer jusqu'au suivant.
Les rebondisseurs sont espacés d'au moins 3 cases pour qu'un seul se réveille à la fois.
"""
from __future__ import annotations

ANGLES = 16
S, DOOR, HOP = 0x81, 0x83, 0x30
STAIR = 6
GAP = STAIR + 1
PATH_LEN = 12
CLEAR = 4

# Pour chaque étage : index des rebondisseurs sur le chemin ; B/E = porte bonus / sortie
FLOORS = [
    {"hops": [6]},                                  # 0 : rez-de-chaussée, un pour s'échauffer
    {"hops": [4, 8, 11]},                           # 1
    {"hops": [4, 8], "bonus": 10},                  # 2 : porte bonus au bout
    {"hops": [4, 7, 11]},                           # 3
    {"hops": [4, 8, 11]},                           # 4 : arrivée du passage secret
    {"hops": [4, 7, 10]},                           # 5
    {"hops": [4, 8], "exit": 11},                   # 6 : sortie
]
BONUS_TO_FLOOR = 4
TIME = 160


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
    solid = set()
    for k, fl in enumerate(FLOORS):
        r, n = rows[k], fl.get("len", PATH_LEN)
        if k == 0:
            for a in range(ANGLES):
                g[r][a] = S
                solid.add((a, r))
        for i in range(n):
            g[r][(arr[k] + i) % ANGLES] = S
            solid.add(((arr[k] + i) % ANGLES, r))
        for i in fl["hops"]:
            g[r + 1][(arr[k] + i) % ANGLES] = HOP
        for key in ("bonus", "exit"):
            if key in fl:
                a = (arr[k] + fl[key]) % ANGLES
                for d in range(1, 4):
                    assert g[r + d][a] == 0, (k, key)
                    g[r + d][a] = DOOR
                if key == "bonus":
                    bonus = (a, r + 1)
                else:
                    exit_ = (a, r + 1)
        if k < len(FLOORS) - 1:
            base = (arr[k] + n - 1) % ANGLES
            for j in range(1, STAIR + 1):
                g[r + j][(base + j) % ANGLES] = S
                solid.add(((base + j) % ANGLES, r + j))
    # hauteur libre au-dessus de chaque sol et de chaque marche
    for (a, r) in solid:
        if r == rows[0]:            # rez-de-chaussée : l'escalier de départ passe au-dessus (comme la tour 2)
            continue
        for d in range(1, CLEAR + 1):
            assert (a, r + d) not in solid, f"plafond trop bas au-dessus de {(a, r)}"
    pa, pr = (arr[BONUS_TO_FLOOR] + 1) % ANGLES, rows[BONUS_TO_FLOOR] + 1
    params = {"temps": TIME, "sortie": exit_, "bonus": bonus, "limite": exit_[1] + 7,
              "passage": (pa, pr), "ascenseur": [], "liste91": [], "liste82": []}
    return g, params


def route():
    """Parcours du pilote : la case d'arrivée de chaque étage, puis la sortie."""
    rows, arr = layout()
    out = []
    for k, fl in enumerate(FLOORS):
        if "exit" in fl:
            out.append(("course", ((arr[k] + fl["exit"]) % ANGLES, rows[k] + 1)))
            out.append(("sortie",))
        else:
            out.append(("course", (arr[k + 1], rows[k + 1] + 1)))
    return out


def count():
    return sum(len(fl["hops"]) for fl in FLOORS)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour4.txt"
    out.write_text(to_text(g, prm, 3).replace("# Castelian - tour 4", "# La Horde - tour 4", 1),
                   encoding="utf-8")
    print(out, "rebondisseurs", count(), "sortie", prm["sortie"], "bonus", prm["bonus"],
          "passage", prm["passage"])
