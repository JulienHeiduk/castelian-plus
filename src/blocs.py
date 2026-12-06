#!/usr/bin/env python3
"""Les Blocs : tour 6 de Castelian+. Des chemins plats barrés de piliers à enjamber, aucun ennemi.

Même spirale que la Horde (étages de 12 cases, escaliers de 6 marches), mais chaque étage est coupé
par des piliers de deux cases de haut : un bloc FF surmonté d'une plateforme 81, comme dans le jeu d'origine.

Mesures (tour 6, émulation) :
  - un pilier de 2 de haut arrête la grenouille ; on saute (A + Droite) en arrivant contre lui
    (de la moitié de la case d'avant jusqu'au pied du mur), on atterrit dessus et on redescend de l'autre côté ;
  - si on continue à pousser contre le mur, la grenouille rebondit et le saut rate ; lâcher la manette,
    puis sauter depuis l'arrêt fonctionne ;
  - un pilier de 3 de haut ne se franchit pas ;
  - un bloc FF sans plateforme au-dessus bloque la grenouille (à ne jamais utiliser seul).
Les volants du jeu sont coupés (@volants non).
"""
from __future__ import annotations

ANGLES = 16
S, DOOR, BLOCK = 0x81, 0x83, 0xFF
STAIR = 6
GAP = STAIR + 1
PATH_LEN = 12
CLEAR = 4

# Pour chaque étage : piliers (index de case sur le chemin ; un tuple = pilier large) ; B/E = bonus / sortie
FLOORS = [
    {"piliers": [5]},                                   # 0 : rez-de-chaussée, un pour s'échauffer
    {"piliers": [4, 8]},                                # 1
    {"piliers": [(5, 6)], "bonus": 10},                 # 2 : un pilier large, porte bonus au bout
    {"piliers": [3, 5, 9]},                             # 3 : deux piliers à une case l'un de l'autre
    {"piliers": [4, 7, 10]},                            # 4 : arrivée du passage secret
    {"piliers": [(4, 5), 8, 10]},                       # 5
    {"piliers": [3, 6], "exit": 10},                    # 6 : sortie
]
BONUS_TO_FLOOR = 4
TIME = 160


def layout():
    rows, arr = [], [0]
    for k, fl in enumerate(FLOORS):
        rows.append(1 + GAP * k)
        base = (arr[k] + PATH_LEN - 1) % ANGLES
        arr.append((base + GAP) % ANGLES)
    return rows, arr


def pillar_cells(fl):
    out = []
    for p in fl["piliers"]:
        out += list(p) if isinstance(p, tuple) else [p]
    return out


def build_grid():
    g = [[0] * ANGLES for _ in range(256)]
    rows, arr = layout()
    bonus = exit_ = None
    solid = {}                     # case -> rôle

    def put(a, r, v, role):
        assert (a, r) not in solid or r == 1, f"conflit en {(a, r)} : {solid[(a, r)]} / {role}"
        solid[(a, r)] = role
        g[r][a] = v
    for a in range(ANGLES):
        put(a, 1, S, "sol")
    for k, fl in enumerate(FLOORS):
        r = rows[k]
        for i in range(PATH_LEN):
            put((arr[k] + i) % ANGLES, r, S, f"étage {k}")
        for i in pillar_cells(fl):
            assert 2 <= i <= PATH_LEN - 2, f"étage {k} : pilier trop près d'un escalier ({i})"
            a = (arr[k] + i) % ANGLES
            put(a, r + 1, BLOCK, f"pilier {k}")
            put(a, r + 2, S, f"pilier {k}")
        for key in ("bonus", "exit"):
            if key in fl:
                a = (arr[k] + fl[key]) % ANGLES
                assert fl[key] not in pillar_cells(fl)
                for d in range(1, 4):
                    assert g[r + d][a] == 0, (k, key)
                    g[r + d][a] = DOOR
                if key == "bonus":
                    bonus = (a, r + 1)
                else:
                    exit_ = (a, r + 1)
        if k < len(FLOORS) - 1:
            base = (arr[k] + PATH_LEN - 1) % ANGLES
            for j in range(1, STAIR + 1):
                put((base + j) % ANGLES, r + j, S, f"escalier {k}")
    # hauteur libre : 4 cases au-dessus de toute surface où l'on marche (le dessus des piliers compris)
    for (a, r), who in solid.items():
        if r == 1 or (a, r + 1) in solid:
            continue
        for d in range(1, CLEAR + 1):
            assert (a, r + d) not in solid, f"plafond trop bas au-dessus de {(a, r)} ({who}) : {solid[(a, r + d)]}"
    # saut sur un pilier : 5 lignes libres au-dessus du sol avant le pilier (mesuré en tour 5)
    for k, fl in enumerate(FLOORS):
        r = rows[k]
        for i in pillar_cells(fl):
            a = (arr[k] + i - 1) % ANGLES
            for d in range(1, 6):
                assert (a, r + d) not in solid or solid[(a, r + d)].startswith("pilier"), \
                    f"saut gêné avant le pilier {i} de l'étage {k}"
    pa, pr = (arr[BONUS_TO_FLOOR] + 1) % ANGLES, rows[BONUS_TO_FLOOR] + 1
    params = {"temps": TIME, "sortie": exit_, "bonus": bonus, "limite": exit_[1] + 7,
              "passage": (pa, pr), "volants": False, "ascenseur": [], "liste91": [], "liste82": []}
    return g, params


def route():
    """La case d'arrivée de chaque étage, puis la sortie."""
    rows, arr = layout()
    out = []
    for k, fl in enumerate(FLOORS):
        if "exit" in fl:
            out += [("course", ((arr[k] + fl["exit"]) % ANGLES, rows[k] + 1)), ("sortie",)]
        else:
            out.append(("course", (arr[k + 1], rows[k + 1] + 1)))
    return out


def count():
    return sum(len(fl["piliers"]) for fl in FLOORS)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour6.txt"
    out.write_text(to_text(g, prm, 5).replace("# Castelian - tour 6", "# Les Blocs - tour 6", 1),
                   encoding="utf-8")
    print(out, "piliers", count(), "sortie", prm["sortie"], "bonus", prm["bonus"], "passage", prm["passage"])
