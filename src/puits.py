#!/usr/bin/env python3
"""Le Puits : tour 7 de Castelian+. On monte presque uniquement en ascenseur.

La tour est un puits d'anneaux complets (un sol tout autour, toutes les 8 lignes) : on ne peut jamais
tomber. Sur chaque anneau il y a deux ascenseurs :
  - le bon, qui traverse le plafond et dépose sur l'anneau du dessus, souvent loin de l'arrivée ;
  - un leurre, qui ne monte que de 3 lignes et ne mène nulle part (Bas pour redescendre) ;
    l'un d'eux cache la porte bonus.
Quelques anneaux ajoutent un obstacle déjà connu : piliers à sauter (tour 6) ou boule qui roule (tour 2).

Mesures (tour 7, émulation) :
  - l'ascenseur monte d'environ une ligne toutes les 11 frames ; relâché en route, il finit sa course ;
  - une fois en haut, il y reste : impossible de le rappeler d'en bas (sa colonne bloque même le passage) ;
    d'où les anneaux complets, pour qu'une chute ne bloque jamais la partie ;
  - en haut d'un ascenseur, Bas le fait redescendre ;
  - des plateformes sur les angles voisins ne gênent pas la montée.
Les volants du jeu sont coupés (@volants non).
"""
from __future__ import annotations

ANGLES = 16
S, LIFT, DOOR, BLOCK, ROLL = 0x81, 0x80, 0x83, 0xFF, 0x10
STEP = 8                                  # lignes entre deux anneaux
CLEAR = 4
TOP = 7                                   # anneaux 0 (sol) à 7 (sortie)

# Pour chaque anneau 0..6 : angle du bon ascenseur, décalage du leurre par rapport à l'arrivée,
# obstacles sur le chemin de droite (index = décalage depuis l'arrivée).
RINGS = [
    {"lift": 8,  "leurre": +4, "piliers": [], "boule": None},          # 0 : départ (angle 0)
    {"lift": 2,  "leurre": -4, "piliers": [], "boule": None},          # 1
    {"lift": 11, "leurre": +3, "piliers": [5, 7], "boule": None},      # 2 : deux piliers
    {"lift": 5,  "leurre": -3, "piliers": [], "boule": 4},             # 3 : une boule ; leurre -> porte bonus
    {"lift": 14, "leurre": +5, "piliers": [3], "boule": None},         # 4
    {"lift": 7,  "leurre": -5, "piliers": [], "boule": 5},             # 5 : une boule
    {"lift": 1,  "leurre": +4, "piliers": [6, 8], "boule": None},      # 6 : deux piliers
]
BONUS_RING = 3
PASSAGE_RING = 6                          # le passage secret dépose sur l'anneau 6, juste après l'arrivée
EXIT_OFFSET = 5                           # sortie : anneau 7, 5 angles à droite de l'arrivée
TIME = 180


def row(k):
    return 1 + STEP * k


def arrivals():
    """Angle d'arrivée sur chaque anneau (0 = départ)."""
    out = [0]
    for spec in RINGS:
        out.append(spec["lift"])
    return out


def build_grid():
    g = [[0] * ANGLES for _ in range(256)]
    occ = {}

    def put(a, r, v, role):
        a %= ANGLES
        assert (a, r) not in occ or occ[(a, r)] == "anneau" and v == LIFT, f"conflit {(a, r)} : {occ.get((a, r))} / {role}"
        occ[(a, r)] = role
        g[r][a] = v
    arr = arrivals()
    for k in range(TOP + 1):
        for a in range(ANGLES):
            put(a, row(k), S, "anneau")
    lifts = []
    bonus = None
    for k, spec in enumerate(RINGS):
        r, a0, la = row(k), arr[k], spec["lift"]
        dist = (la - a0) % ANGLES
        assert 6 <= dist <= 10, f"anneau {k} : bon ascenseur à {dist} angles"
        # bon ascenseur : colonne de r+1 jusqu'à l'anneau du dessus (la case de l'anneau devient trajet)
        for rr in range(r + 1, row(k + 1) + 1):
            put(la, rr, LIFT, f"ascenseur {k}")
        lifts.append((la, r + 1))
        # leurre : 3 lignes
        d = (a0 + spec["leurre"]) % ANGLES
        assert d not in (a0, la) and min((d - la) % 16, (la - d) % 16) >= 2, f"anneau {k} : leurre mal placé"
        for rr in range(r + 1, r + 4):
            put(d, rr, LIFT, f"leurre {k}")
        lifts.append((d, r + 1))
        if k == BONUS_RING:
            # porte bonus juste au-dessus du haut du leurre : on l'atteint debout sur l'ascenseur
            for dd in range(4, 7):
                put(d, r + dd, DOOR, "bonus")
            bonus = (d, r + 4)
        for i in spec["piliers"]:
            a = (a0 + i) % ANGLES
            assert min((a - x) % 16 for x in (la, d, (la - 1) % 16, (d - 1) % 16)) != 0 and \
                min((x - a) % 16 for x in (la, d)) >= 2, f"anneau {k} : pilier {i} trop près d'un ascenseur"
            put(a, r + 1, BLOCK, f"pilier {k}")
            put(a, r + 2, S, f"pilier {k}")
        if spec["boule"] is not None:
            put(a0 + spec["boule"], r + 1, ROLL, f"boule {k}")
    ex = (arr[TOP] + EXIT_OFFSET) % ANGLES
    for dd in range(1, 4):
        put(ex, row(TOP) + dd, DOOR, "sortie")
    # hauteur libre : 4 lignes sans case solide au-dessus de chaque surface (sol, pilier, haut d'ascenseur)
    solid = lambda v: v in (S, BLOCK)
    tops = {(a, r) for (a, r), role in occ.items() if g[r][a] == LIFT and g[r + 1][a] != LIFT}
    for (a, r), role in occ.items():
        if (solid(g[r][a]) and not solid(g[r + 1][a])) or (a, r) in tops:
            for dd in range(1, CLEAR + 1):
                assert not solid(g[r + dd][a]), f"plafond bas au-dessus de {(a, r)} ({role})"
    assert len(lifts) <= 14, "14 ascenseurs au plus dans la tour 7"
    pr = row(PASSAGE_RING)
    params = {"temps": TIME, "sortie": (ex, row(TOP) + 1), "bonus": bonus, "limite": row(TOP) + 8,
              "passage": ((arr[PASSAGE_RING] + 1) % ANGLES, pr + 1), "volants": False,
              "ascenseur": lifts, "liste91": [], "liste82": []}
    return g, params


def route():
    """Pour le pilote : marcher jusqu'au bon ascenseur, monter, ... puis la sortie."""
    arr = arrivals()
    out = []
    for k, spec in enumerate(RINGS):
        out += [("course", (spec["lift"], row(k) + 2)), ("ascenseur",)]
    ex = (arr[TOP] + EXIT_OFFSET) % ANGLES
    out += [("course", (ex, row(TOP) + 1)), ("sortie",)]
    return out


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent))
    from castelian_towers import to_text
    g, prm = build_grid()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "towers" / "tour7.txt"
    out.write_text(to_text(g, prm, 6).replace("# Castelian - tour 7", "# Le Puits - tour 7", 1), encoding="utf-8")
    print(out, len(prm["ascenseur"]), "ascenseurs, sortie", prm["sortie"], "bonus", prm["bonus"],
          "passage", prm["passage"])
