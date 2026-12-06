#!/usr/bin/env python3
"""La Cage d'ascenseurs (v2) : générateur de la tour, à la place de la tour 1 de Castelian.

Structure : 5 paliers tous les 8 lignes, deux salles par palier
  salle A (devant)   = angles 13,14,15,0,1,2
  salle B (derrière) = angles 5..10
séparées par des vides (angles 3-4 et 11-12). Les portes relient A et B (angle +8).
À chaque palier : un vrai ascenseur et un leurre. Trois leurres mènent à une corniche
qui s'effondre (91) ; le quatrième cache la porte bonus. La sortie est derrière la tour.
Contrainte moteur : 8 ascenseurs au maximum pour cette tour (espace libre de la bank 5).
"""
from __future__ import annotations

ANGLES = 16
ROOM_A = [13, 14, 15, 0, 1, 2]
ROOM_B = [5, 6, 7, 8, 9, 10]
P = [1, 9, 17, 25, 33]                   # lignes des sols des paliers

PLAT, CRUMBLE, LIFT, DOOR, BLOCK = 0x81, 0x91, 0x80, 0x83, 0xFF
FLYER, ROLLER = 0x40, 0x10

ROOMS = {0: "A", 1: "AB", 2: "AB", 3: "AB", 4: "B"}
UP_LIFTS = [(0, 14), (1, 6), (2, 2), (3, 10)]          # (palier, angle)
DOORS = [(1, 1), (2, 0), (3, 15)]                       # (palier, angle côté A) : A <-> A+8
# leurres : (palier, angle, hauteur, angle de la corniche, code de la corniche)
DECOYS = [(0, 2, 4, 3, CRUMBLE), (1, 10, 4, 11, PLAT), (2, 14, 4, 13, CRUMBLE), (3, 13, 4, 12, CRUMBLE)]
BONUS_LEDGE = (1, 11)                                   # corniche du leurre (1, 10)
EXIT_ANGLE = 6                                          # dernier palier, salle B
ENEMIES = [(3, 12, FLYER), (12, 20, FLYER), (4, 28, FLYER), (11, 6, FLYER)]
TIME = 90
PASSAGE = (9, 26)                                       # arrivée du passage secret (porte bonus)


def build_grid():
    g = [[0] * ANGLES for _ in range(256)]
    lifts, crumbles = [], []
    for i, rooms in ROOMS.items():
        for room in rooms:
            for a in (ROOM_A if room == "A" else ROOM_B):
                g[P[i]][a] = PLAT
    for i, a in UP_LIFTS:
        assert g[P[i]][a] == PLAT, (i, a)
        for r in range(P[i] + 1, P[i + 1] + 1):
            g[r][a] = LIFT
        lifts.append((a, P[i] + 1))
    for i, a in DOORS:
        for r in range(P[i] + 1, P[i] + 4):
            g[r][a] = g[r][(a + 8) % 16] = DOOR
    for i, a, h, ledge, code in DECOYS:
        assert g[P[i]][a] == PLAT, (i, a)
        top = P[i] + h
        for r in range(P[i] + 1, top + 1):
            g[r][a] = LIFT
        lifts.append((a, P[i] + 1))
        g[top][ledge] = code
        if code == CRUMBLE:
            crumbles.append((ledge, top))
    bi, ba = BONUS_LEDGE
    dec = next(d for d in DECOYS if d[0] == bi and d[3] == ba)
    bonus_row = P[bi] + dec[2] + 1
    for r in range(bonus_row, bonus_row + 3):
        g[r][ba] = DOOR
    exit_row = P[4] + 1
    for r in range(exit_row, exit_row + 3):
        g[r][EXIT_ANGLE] = DOOR
    for a in ROOM_B:                                    # toit décoratif
        g[P[4] + 6][a] = PLAT
    for a in (5, 7, 9):
        g[P[4] + 7][a] = BLOCK
    pa, pr = PASSAGE                                    # porte d'arrivée du passage secret
    for r in range(pr, pr + 3):
        g[r][pa] = DOOR
    for a, r, code in ENEMIES:
        g[r][a] = code
    params = {"temps": TIME, "sortie": (EXIT_ANGLE, exit_row), "bonus": (ba, bonus_row),
              "limite": exit_row + 7, "passage": PASSAGE, "ascenseur": lifts, "liste91": crumbles, "liste82": []}
    return g, params


# Parcours prévu, utilisé pour la validation en émulation
ROUTE = [
    ("marche", 14), ("ascenseur",),      # P0 -> P1, arrivée A@14
    ("marche", 1), ("porte",),           # P1 : A@1 -> B@9
    ("marche", 6), ("ascenseur",),       # P1 -> P2, arrivée B@6
    ("marche", 8), ("porte",),           # P2 : B@8 -> A@0
    ("marche", 2), ("ascenseur",),       # P2 -> P3, arrivée A@2
    ("marche", 15), ("porte",),          # P3 : A@15 -> B@7
    ("marche", 10), ("ascenseur",),      # P3 -> P4, arrivée B@10
    ("marche", 6), ("sortie",),          # P4 : porte de sortie B@6
]

if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour1.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    txt = to_text(g, prm, 0).replace("# Castelian - tour 1", "# La Cage d'ascenseurs - tour 1", 1)
    out.write_text(txt, encoding="utf-8")
    print(out, {k: v for k, v in prm.items() if k not in ("ascenseur", "liste91", "liste82")},
          f"{len(prm['ascenseur'])} ascenseurs")
