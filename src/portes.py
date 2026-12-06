#!/usr/bin/env python3
"""Le Labyrinthe des portes : tour 3 de Castelian+.

Chaque étage a deux salles de 4 cases, l'une devant (G), l'autre derrière (D, à +8 angles),
séparées par des vides de 4 cases qu'on ne peut pas sauter. On passe :
  - d'une salle à l'autre du même étage par une PORTE (Haut) : on ressort à +8 angles,
    même hauteur (mesuré : la tour tourne pendant ~120 frames) ;
  - à l'étage du dessus par un ESCALIER de 6 marches qui part du bout droit d'une salle et
    arrive au début de l'autre salle de l'étage suivant (on le redescend en marchant à gauche).
Chaque étage est décalé de 2 angles : c'est ce qui aligne les escaliers et garde 4 cases de
hauteur libre au-dessus de chaque sol et de chaque marche (mesuré : avec 4 la grenouille bloque, 5 passe).
Tomber dans un vide fait retomber dans la salle de l'étage du dessous (jamais dans l'eau).

Le puzzle : dans chaque salle on voit une porte et/ou un escalier ; un seul mène plus haut,
l'autre finit en impasse et il faut redescendre.
"""
from __future__ import annotations

import sys
from collections import deque

ANGLES = 16
S, DOOR = 0x81, 0x83
GAP_ROWS = 7
W, GAP = 4, 4
SHIFT = 2                       # décalage d'un étage à l'autre
CLEAR = 4                       # cases libres nécessaires au-dessus d'un sol / d'une marche (mesuré)
S1 = 9                          # début de la salle G de l'étage 1
TIME = 120

# Pour chaque étage : porte (index de case dans la salle, ou None), escalier depuis G, depuis D
FLOORS = {
    1: {"porte": 2, "esc_G": True, "esc_D": True},      # G1 : porte -> D1 (bon) ou escalier -> D2 (impasse)
    2: {"porte": None, "esc_G": True, "esc_D": False},  # G2 : escalier -> D3 ; D2 : impasse
    3: {"porte": 1, "esc_G": True, "esc_D": True},      # D3 : porte -> G3 (bon) ou escalier -> G4 (impasse)
    4: {"porte": None, "esc_G": False, "esc_D": True},  # D4 : escalier -> G5 ; G4 : impasse
    5: {"porte": 1, "esc_G": False, "esc_D": False},    # G5 : porte -> D5 : sortie
}
TOP = 5
EXIT = ("D", 3)                 # sortie : salle D du dernier étage, case 3
BONUS = (2, "D", 1)             # porte bonus : impasse D2, case 1 (Haut+B)
PASSAGE_TO = (4, "D", 0)        # passage secret -> début de D4


def row_of(f):
    return 1 + GAP_ROWS * f


def start(f):
    return (S1 + SHIFT * (f - 1)) % 16


def rooms(f):
    s = start(f)
    return {"G": [(s + i) % 16 for i in range(W)], "D": [(s + 8 + i) % 16 for i in range(W)]}


def stairs_from(f, side):
    """Marches et case d'arrivée d'un escalier partant du bout droit de la salle `side`."""
    e = rooms(f)[side][-1]
    return [((e + j) % 16, row_of(f) + j) for j in range(1, 7)], ((e + 7) % 16, row_of(f + 1))


def build():
    occ = {}
    def put(a, r, role):
        assert (a, r) not in occ, f"conflit en {(a, r)} : {occ[(a, r)]} / {role}"
        occ[(a, r)] = role
    for a in range(16):
        put(a, 1, "sol")
    e0 = (S1 - 7) % 16                                  # escalier du rez-de-chaussée vers G1
    for j in range(1, 7):
        put((e0 + j) % 16, 1 + j, "marche")
    for f in range(1, TOP + 1):
        for side, cells in rooms(f).items():
            for a in cells:
                put(a, row_of(f), "sol")
    for f, spec in FLOORS.items():
        if spec["porte"] is not None:
            for side in "GD":
                a = rooms(f)[side][spec["porte"]]
                for d in (1, 2, 3):
                    put(a, row_of(f) + d, "porte")
        for side in "GD":
            if spec[f"esc_{side}"]:
                steps, arr = stairs_from(f, side)
                assert occ.get(arr) == "sol", (f, side, arr)
                for (a, r) in steps:
                    put(a, r, "marche")
    ex = rooms(TOP)[EXIT[0]][EXIT[1]]
    for d in (1, 2, 3):
        put(ex, row_of(TOP) + d, "sortie")
    bf, bs, bi = BONUS
    ba = rooms(bf)[bs][bi]
    for d in (1, 2, 3):
        put(ba, row_of(bf) + d, "bonus")
    # hauteur libre : 3 cases au-dessus de chaque sol et marche (sauf sous l'escalier du rez-de-chaussée)
    f0_under = {((e0 + j) % 16, 1) for j in range(1, 7)}
    for (a, r), role in occ.items():
        if role in ("sol", "marche") and (a, r) not in f0_under:
            for d in range(1, CLEAR + 1):
                assert occ.get((a, r + d)) not in ("sol", "marche"), f"plafond trop bas au-dessus de {(a, r)}"
    return occ


def graph():
    """Graphe des salles : (étage, côté). Portes, escaliers (montée/descente), chutes."""
    E = {}
    def add(u, v, k):
        E.setdefault(u, []).append((v, k))
    add((0, "R"), (1, "G"), ("monte", 0, (S1 - 7) % 16))
    add((1, "G"), (0, "R"), ("descend",))
    for f, spec in FLOORS.items():
        if spec["porte"] is not None:
            a = rooms(f)["G"][spec["porte"]]
            add((f, "G"), (f, "D"), ("porte", f, a)); add((f, "D"), (f, "G"), ("porte", f, (a + 8) % 16))
        for side, other in (("G", "D"), ("D", "G")):
            if spec[f"esc_{side}"]:
                e = rooms(f)[side][-1]
                add((f, side), (f + 1, other), ("monte", f, e)); add((f + 1, other), (f, side), ("descend",))
            # chutes : par les vides, on retombe dans une salle de l'étage du dessous
            add((f, side), (f - 1, "R") if f == 1 else (f - 1, other), ("chute",))
    return E


def solve():
    E = graph()
    s, goal = (0, "R"), (TOP, EXIT[0])
    prev = {s: None}
    q = deque([s])
    while q:
        u = q.popleft()
        for v, k in E.get(u, []):
            if v not in prev:
                prev[v] = (u, k)
                q.append(v)
    path, u = [], goal
    while prev[u]:
        u, k = prev[u]
        path.append(k)
    return path[::-1], set(prev)


def build_grid():
    occ = build()
    g = [[0] * ANGLES for _ in range(256)]
    for (a, r), role in occ.items():
        g[r][a] = DOOR if role in ("porte", "sortie", "bonus") else S
    ex = rooms(TOP)[EXIT[0]][EXIT[1]]
    bf, bs, bi = BONUS
    pf, ps, pi = PASSAGE_TO
    params = {"temps": TIME, "sortie": (ex, row_of(TOP) + 1), "limite": row_of(TOP) + 8,
              "bonus": (rooms(bf)[bs][bi], row_of(bf) + 1), "passage": (rooms(pf)[ps][pi], row_of(pf) + 1),
              "ascenseur": [], "liste91": [], "liste82": []}
    return g, params


def route():
    """Parcours du pilote : (action, cible) le long du plus court chemin."""
    path, _ = solve()
    out = []
    for k in path:
        if k[0] == "monte":
            _, f, e = k
            out += [("salle", e), ("course", ((e + 7) % 16, row_of(f + 1) + 1))]
        elif k[0] == "porte":
            out += [("salle", k[2]), ("porte",)]
    out += [("salle", rooms(TOP)[EXIT[0]][EXIT[1]]), ("sortie",)]
    return out


if __name__ == "__main__":
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    path, reach = solve()
    print("chemin :", path)
    print("salles atteignables :", sorted(reach))
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour3.txt"
    out.write_text(to_text(g, prm, 2).replace("# Castelian - tour 3", "# Le Labyrinthe des portes - tour 3", 1),
                   encoding="utf-8")
    print(out, "sortie", prm["sortie"], "bonus", prm["bonus"], "passage", prm["passage"])
