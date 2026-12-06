#!/usr/bin/env python3
"""Le Grand Saut : tour 5 de Castelian+. Aucun ennemi, rien que des plateformes.

Une hélice de plateformes séparées par des vides d'une case : presque tout se passe en sautant
(A + Droite). Quelques courts escaliers redonnent de la hauteur entre deux séries de sauts.
Le jeu ne lance pas ses volants dans cette tour (@volants non).

Mesures (tour 5, émulation) :
  - un saut franchit un vide d'une case et retombe ~1,5 angle plus loin ; deux cases : impossible ;
  - on peut atterrir à la même hauteur, une ligne plus haut, ou plus bas ; deux lignes plus haut : non ;
  - il faut décoller tard, sur la deuxième moitié de la dernière case (sous-position 5 à 7 sur 8) ;
  - sommet du saut +2,25 lignes : il faut 5 lignes libres au-dessus du décollage (plafond à +5 : échec) ;
  - un saut manqué fait retomber sur le tour d'hélice du dessous.
"""
from __future__ import annotations

ANGLES = 16
S, DOOR = 0x81, 0x83
CLEAR = 4          # cases libres au-dessus d'un sol pour marcher
JUMP_CLEAR = 5     # cases libres au-dessus du décollage pour sauter

# Pièces successives :
#   (n, dr)       plateforme de n cases, après un vide d'une case, dr lignes plus haut que la précédente
#   ("esc", k)    k marches (+1 ligne par case) collées à la pièce précédente : on les monte en marchant
SECTIONS = [
    ("Les marches", [(3, 0)] + [(2, +1), (1, +1)] * 3),
    ("Les pierres", [(1, +1)] * 6),
    ("Le palier", [(4, +1), ("esc", 2)]),
    ("Les ricochets", [(1, +1), (1, 0), (1, +1), (1, +1), (1, +1), (1, 0), (1, +1), ("esc", 2)]),
    ("Le faux pas", [(2, +1), (1, +1), (1, -1), (1, +1), (1, +1), ("esc", 2)]),
    ("Le palier haut", [(4, +1), ("esc", 2)]),
    ("La flèche", [(1, +1)] * 8),
    ("Le sommet", [(4, +1)]),
]
BONUS_ON = "Le palier haut"          # porte bonus au milieu de ce palier
PASSAGE_TO = ("La flèche", 3)        # le passage secret dépose sur la 4e pierre de la flèche
TIME = 150


def pieces():
    """[(section, [(angle, ligne), ...], 'saut'|'marche'|'départ', dr)] dans l'ordre du parcours."""
    out = []
    a, r = 3, 2                       # premier palier : une marche au-dessus du sol (ligne 1)
    for name, items in SECTIONS:
        for it in items:
            if not out:
                cells = [((a + i) % ANGLES, r) for i in range(it[0])]
                out.append((name, cells, "départ", 0))
            elif it[0] == "esc":
                cells = [((a + i) % ANGLES, r + i) for i in range(1, it[1] + 1)]
                out.append((name, cells, "marche", 1))
            else:
                n, dr = it
                cells = [((a + 1 + i) % ANGLES, r + dr) for i in range(1, n + 1)]
                out.append((name, cells, "saut", dr))
            a, r = cells[-1]
    return out


def solid_cells(pcs):
    solid = {(a, 1): "sol" for a in range(ANGLES)}
    for name, cells, kind, dr in pcs:
        for c in cells:
            assert c not in solid or c[1] == 1, f"conflit {c} ({name})"
            solid[c] = name
    return solid


def problems(solid, pcs):
    errs = []
    for (a, r), who in solid.items():
        if r == 1:
            continue
        for d in range(1, CLEAR + 1):
            if (a, r + d) in solid:
                errs.append(f"plafond bas au-dessus de {(a, r)} ({who}) : {solid[(a, r + d)]} à +{d}")
    for prev, cur in zip(pcs, pcs[1:]):
        if cur[2] != "saut":
            continue
        (la, lr), (ta, tr) = prev[1][-1], cur[1][0]
        gap = (la + 1) % ANGLES
        top = max(lr + JUMP_CLEAR, tr + CLEAR)
        for c, lo in ((la, lr + 1), (gap, min(lr, tr) - 1), (ta, tr + 1)):
            for rr in range(max(lo, 2), top + 1):
                if (c, rr) in solid:
                    errs.append(f"saut gêné en {(c, rr)} avant {cur[0]} ({solid[(c, rr)]})")
    return errs


def build_grid(strict=True):
    g = [[0] * ANGLES for _ in range(256)]
    pcs = pieces()
    solid = solid_cells(pcs)
    errs = problems(solid, pcs)
    if strict and errs:
        raise AssertionError("\n".join(errs))
    for (a, r) in solid:
        g[r][a] = S

    def door(cells, role):
        a, r = cells[len(cells) // 2]
        for d in range(1, 4):
            assert (a, r + d) not in solid and g[r + d][a] == 0, f"porte {role} en conflit en {(a, r + d)}"
            g[r + d][a] = DOOR
        return a, r + 1
    exit_ = door(pcs[-1][1], "sortie")
    bonus = door(next(c for nm, c, k, _ in pcs if nm == BONUS_ON and k == "saut"), "bonus")
    pa, pr = [c for nm, c, k, _ in pcs if nm == PASSAGE_TO[0]][PASSAGE_TO[1]][0]
    params = {"temps": TIME, "sortie": exit_, "bonus": bonus, "limite": exit_[1] + 7,
              "passage": (pa, pr + 1), "volants": False,
              "ascenseur": [], "liste91": [], "liste82": []}
    return g, params


def route():
    g, p = build_grid()
    return [("course", p["sortie"]), ("sortie",)]


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    pcs = pieces()
    jumps = sum(1 for p in pcs if p[2] == "saut")
    print(len(pcs), "pièces,", jumps, "sauts, sommet ligne", pcs[-1][1][0][1])
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour5.txt"
    out.write_text(to_text(g, prm, 4).replace("# Castelian - tour 5", "# Le Grand Saut - tour 5", 1),
                   encoding="utf-8")
    print(out, "sortie", prm["sortie"], "bonus", prm["bonus"], "passage", prm["passage"])
