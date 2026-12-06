#!/usr/bin/env python3
"""Le Grand Final : tour 8 de Castelian+. Un étage par mécanique des tours précédentes.

  En bas   Les ascenseurs   deux anneaux complets reliés par ascenseur (+ un leurre par anneau),
                            comme le Puits : une chute ne peut jamais bloquer la partie.
  Étage 1  Les boules       deux boules qui roulent, à sauter (tour 2)
  Étage 2  La horde         trois rebondisseurs à abattre, trois tirs chacun (tour 4)
  Étage 3  Les vides        un chemin troué, sauter chaque vide d'une case (tour 5)
  Étage 4  Les piliers      piliers de 2 de haut à franchir, dont un large (tour 6)
  Étage 5  La porte         le chemin s'arrête : la porte mène de l'autre côté, où repart l'escalier (tour 3)
  Étage 6  Le sommet        un vide, un pilier, un rebondisseur, puis la sortie

Au-dessus des anneaux, la montée suit la spirale de la Horde : étages de 12 cases tous les 7 lignes,
reliés par des escaliers de 6 marches. Tomber d'un étage fait retomber sur un étage plus bas ou sur
le dernier anneau, d'où l'escalier repart : jamais sous un ascenseur déjà pris.
Les volants du jeu sont coupés (@volants non).
"""
from __future__ import annotations

ANGLES = 16
S, LIFT, DOOR, BLOCK = 0x81, 0x80, 0x83, 0xFF
ROLL, ROLL2, HOP = 0x10, 0x60, 0x30
CLEAR, JUMP_CLEAR = 4, 5
RINGS = [1, 9, 17]                      # anneaux complets
LIFTS = [(8, 4), (2, 12)]               # par anneau 0, 1 : (angle du bon ascenseur, angle du leurre)
BONUS_RING = 1                          # la porte bonus est au-dessus du leurre de l'anneau 1
STAIR0 = 6                              # escalier de l'anneau 2 : marches aux angles 7..12
PATH, STAIR, GAP = 12, 6, 7

# étages de la spirale : éléments par index de case sur le chemin
FLOORS = [
    {"nom": "Les boules", "ennemis": [(6, ROLL), (10, ROLL2)]},
    {"nom": "La horde", "ennemis": [(4, HOP), (8, HOP), (11, HOP)]},
    {"nom": "Les vides", "vides": [3, 6, 9]},
    {"nom": "Les piliers", "piliers": [3, 6, 9, 10]},
    {"nom": "La porte", "salle1": range(0, 5), "salle2": range(8, 12), "porte": 2},
    {"nom": "Le sommet", "vides": [3], "piliers": [5], "ennemis": [(9, HOP)], "sortie": 11, "dernier": True},
]
PASSAGE_FLOOR = 3                       # le passage secret dépose au début des piliers
TIME = 200


def floor_rows():
    rows, arr = [], []
    a, r = (STAIR0 + STAIR + 1) % ANGLES, RINGS[-1] + GAP
    for fl in FLOORS:
        rows.append(r)
        arr.append(a)
        a, r = (a + PATH - 1 + GAP) % ANGLES, r + GAP
    return rows, arr


def build_grid():
    g = [[0] * ANGLES for _ in range(256)]
    occ = {}

    def put(a, r, v, role):
        a %= ANGLES
        if (a, r) in occ and not (occ[(a, r)].startswith("anneau") and v == LIFT):
            raise AssertionError(f"conflit {(a, r)} : {occ[(a, r)]} / {role}")
        occ[(a, r)] = role
        g[r][a] = v
    # anneaux et ascenseurs
    for i, r in enumerate(RINGS):
        for a in range(ANGLES):
            put(a, r, S, f"anneau {i}")
    lifts, bonus = [], None
    for i, (la, da) in enumerate(LIFTS):
        r = RINGS[i]
        for rr in range(r + 1, RINGS[i + 1] + 1):
            put(la, rr, LIFT, f"ascenseur {i}")
        lifts.append((la, r + 1))
        for rr in range(r + 1, r + 4):
            put(da, rr, LIFT, f"leurre {i}")
        lifts.append((da, r + 1))
        if i == BONUS_RING:
            for dd in range(4, 7):
                put(da, r + dd, DOOR, "bonus")
            bonus = (da, r + 4)
    # escalier de l'anneau 2 vers l'étage 1
    under_stairs = set()
    for j in range(1, STAIR + 1):
        put(STAIR0 + j, RINGS[-1] + j, S, "escalier 0")
        under_stairs.add(((STAIR0 + j) % ANGLES, RINGS[-1]))
    rows, arr = floor_rows()
    jumps, exit_ = [], None
    for k, fl in enumerate(FLOORS):
        r, a0 = rows[k], arr[k]
        name = fl["nom"]
        if "salle1" in fl:
            cells = list(fl["salle1"]) + list(fl["salle2"])
        else:
            cells = [i for i in range(PATH) if i not in fl.get("vides", [])]
        for i in cells:
            put(a0 + i, r, S, name)
        for i in fl.get("vides", []):
            jumps.append(((a0 + i - 1) % ANGLES, r))
        for i in fl.get("piliers", []):
            put(a0 + i, r + 1, BLOCK, f"pilier {name}")
            put(a0 + i, r + 2, S, f"pilier {name}")
            if i - 1 not in fl.get("piliers", []):
                jumps.append(((a0 + i - 1) % ANGLES, r))
        for i, code in fl.get("ennemis", []):
            put(a0 + i, r + 1, code, f"ennemi {name}")
        if "porte" in fl:
            p = fl["porte"]
            assert p in fl["salle1"] and p + 8 in fl["salle2"]
            for d in range(1, 4):
                put(a0 + p, r + d, DOOR, "porte")
                put(a0 + p + 8, r + d, DOOR, "porte")
        if "sortie" in fl:
            for d in range(1, 4):
                put(a0 + fl["sortie"], r + d, DOOR, "sortie")
            exit_ = ((a0 + fl["sortie"]) % ANGLES, r + 1)
        if not fl.get("dernier"):
            for j in range(1, STAIR + 1):
                put(a0 + PATH - 1 + j, r + j, S, f"escalier {name}")
    # hauteur libre : 4 lignes sans case solide au-dessus de chaque surface où l'on marche
    solid = lambda v: v in (S, BLOCK)
    for (a, r), role in occ.items():
        if solid(g[r][a]) and not solid(g[r + 1][a]) and (a, r) not in under_stairs and r > 1:
            for dd in range(1, CLEAR + 1):
                assert not solid(g[r + dd][a]), f"plafond bas au-dessus de {(a, r)} ({role}) : {occ.get((a, r + dd))}"
    # sauts (vides, piliers) : 5 lignes libres au-dessus du décollage et de la case suivante
    for a, r in jumps:
        for c in (a, (a + 1) % ANGLES):
            for dd in range(3 if c != a else 1, JUMP_CLEAR + 1):
                assert not solid(g[r + dd][c]) or occ[(c, r + dd)].startswith("pilier"), \
                    f"saut gêné au-dessus de {(c, r + dd)} : {occ.get((c, r + dd))}"
    assert len(lifts) <= 9, "9 ascenseurs au plus dans la tour 8"
    params = {"temps": TIME, "sortie": exit_, "bonus": bonus, "limite": exit_[1] + 7,
              "passage": ((arr[PASSAGE_FLOOR] + 1) % ANGLES, rows[PASSAGE_FLOOR] + 1), "volants": False,
              "ascenseur": lifts, "liste91": [], "liste82": []}
    return g, params


def route():
    """Plan du pilote : ascenseurs, puis l'arrivée de chaque étage ; la porte de l'étage 5."""
    out = [("course", (LIFTS[0][0], RINGS[0] + 2)), ("ascenseur",),
           ("course", (LIFTS[1][0], RINGS[1] + 2)), ("ascenseur",)]
    rows, arr = floor_rows()
    out.append(("course", (arr[0], rows[0] + 1)))
    for k, fl in enumerate(FLOORS):
        r, a0 = rows[k], arr[k]
        if "porte" in fl:
            out += [("course", ((a0 + fl["porte"]) % ANGLES, r + 1)), ("porte",)]
        if "sortie" in fl:
            out += [("course", ((a0 + fl["sortie"]) % ANGLES, r + 1)), ("sortie",)]
        else:
            out.append(("course", (arr[k + 1], rows[k + 1] + 1)))
    return out


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour8.txt"
    out.write_text(to_text(g, prm, 7).replace("# Castelian - tour 8", "# Le Grand Final - tour 8", 1),
                   encoding="utf-8")
    print(out, "sortie", prm["sortie"], "bonus", prm["bonus"], "passage", prm["passage"],
          len(prm["ascenseur"]), "ascenseurs")
