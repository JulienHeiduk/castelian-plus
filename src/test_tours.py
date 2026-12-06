#!/usr/bin/env python3
"""Tests de jouabilité : chaque tour de Castelian+ jouée de bout en bout par le pilote automatique.

Usage :  python test_tours.py [n° de tour ...]          (toutes par défaut)
Chaque tour est jouée sur le banc d'essai (bench.py) : les tours d'avant sont remplacées par des tours
triviales, pour arriver vite à celle qu'on teste. Le pilote rejoue une tour avec un léger décalage si
un ennemi volant l'a fait tomber (ils apparaissent au hasard dans les tours 1 à 4).
ROM d'origine : rom/castelian.nes, ou la variable d'environnement CASTELIAN_ROM.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from cynes import NES, NES_INPUT_START, NES_INPUT_RIGHT, NES_INPUT_LEFT, NES_INPUT_A
from PIL import Image
from autopilot import Pilot
from castelian_towers import from_text
from emu import pos, tower_index
import bench
import cage, escalier, portes, horde, saut, blocs, puits, finale

TOWERS = Path(__file__).resolve().parent.parent / "towers"


def walk_to(pl, target, max_frames=900):
    """Marche vers un angle par le plus court chemin (gauche ou droite) et s'arrête au centre de la case.
    Tire (A seul) sur un volant juste devant ; attend qu'un ennemi qui monte et descend soit en haut."""
    cooldown = 0
    for _ in range(max_frames):
        a, sub, _ = pl.state()
        if a == target and sub in (3, 4, 5):
            break
        right = (sub < 3) if a == target else ((target - a) % 16) < 8   # sur la case : se recentrer
        btn = NES_INPUT_RIGHT if right else NES_INPUT_LEFT
        cooldown = max(0, cooldown - 1)
        for dx, dy, vx, vyr, vy, fl in pl.enemies():
            ahead = dx if right else -dx
            if fl == 8 and 0.2 < ahead < 1.8 and not ((dy > 1.5 and vy > 0) or dy > 4.5):
                btn = 0                                   # monte-et-descend : attendre qu'il soit en haut
                break
            if fl in (0, 1) and 0.2 < ahead < 2.2 and -1.0 < dy < 2.5:
                btn = NES_INPUT_A if cooldown == 0 else 0  # volant : tirer
                cooldown = 0 if btn == 0 and cooldown else 10
                break
        pl.step(btn)
    pl.step(0)


def plan(k):
    """Étapes du parcours de la tour k (0..7)."""
    if k == 0:
        out = []
        for act in cage.ROUTE:
            out.append(("marche", act[1]) if act[0] == "marche" else (act[0],))
        return out
    if k == 1:
        rows, arr = escalier.layout()
        g, p = escalier.build_grid()
        out = [("course", (arr[i], rows[i] + 1)) for i in range(1, len(rows))]
        return out + [("course", tuple(p["sortie"])), ("sortie",)]
    if k == 2:
        return [("marche", s[1]) if s[0] == "salle" else s for s in portes.route()]
    if k == 4:                          # le Grand Saut : une étape par section (début de section)
        g, p = saut.build_grid()
        starts, seen = [], set()
        for name, cells, kind, dr in saut.pieces()[1:]:
            if name not in seen:
                seen.add(name)
                starts.append(("course", (cells[0][0], cells[0][1] + 1)))
        return starts[:-1] + [("course", tuple(p["sortie"])), ("sortie",)]
    return {3: horde, 5: blocs, 6: puits, 7: finale}[k].route()


def play_tower(nes, k, shots_dir, log):
    g, _ = from_text((TOWERS / f"tour{k + 1}.txt").read_text(encoding="utf-8"))
    pl = Pilot(nes, g)
    pl.hoppers = k in (3, 7)
    pl.jump_gaps = k in (4, 7)
    pl.jump_walls = k in (5, 6, 7)
    shots = [nes.step(1).copy()]
    for i, item in enumerate(plan(k)):
        before = pl.state()
        if item[0] == "marche":
            walk_to(pl, item[1])
        elif item[0] == "course":
            pl.course(item[1])
        else:
            pl.action(item[0])
        after = pl.state()
        log.append(f"tour {k + 1} {item[0]:9s} {str(item[1:]):14s} ({before[0]:2d},{before[2]:5.1f}) -> "
                   f"({after[0]:2d},{after[2]:5.1f})  t={pl.frames}")
        shots.append(pl.last.copy())
    if shots_dir:
        for i, f in enumerate(shots):
            Image.fromarray(f[:, :, :3]).save(shots_dir / f"t{k + 1}_{i:02d}.png")
    return pl.frames


def finished(nes, k):
    """La tour k est-elle finie ? (on attend le début de la suivante, ou l'écran de fin)"""
    probe = nes.save()
    for _ in range(3000):
        nes.controller = 0
        nes.step(1)
        if tower_index(nes) != k:
            nes.load(probe)
            return True
    nes.load(probe)
    return False


def test(k, shots_dir=None, tries=8):
    g, p = from_text((TOWERS / f"tour{k + 1}.txt").read_text(encoding="utf-8"))
    nes = bench.reach_tower(bench.make_rom(k, g, p), k)
    start = nes.save()
    for attempt in range(tries):
        if attempt:
            nes.load(start)
            for _ in range(11 * attempt):
                nes.controller = 0
                nes.step(1)
        log = []
        frames = play_tower(nes, k, shots_dir, log)
        if finished(nes, k):
            return True, attempt + 1, frames, nes
    return False, tries, frames, nes


if __name__ == "__main__":
    towers = [int(x) - 1 for x in sys.argv[1:]] or range(8)
    ok = True
    for k in towers:
        good, attempt, frames, _ = test(k)
        ok &= good
        print(f"tour {k + 1} : {'OK' if good else 'ÉCHEC'}  (essai {attempt}, {frames / 50:.0f} s de jeu)", flush=True)
    sys.exit(0 if ok else 1)
