"""Pilote automatique pour les tours de Castelian+.

Avance vers la droite, monte les escaliers en marchant, saute (A + Droite) au-dessus des 91,
et réagit aux ennemis en lisant leur position en RAM (emplacements $0125/$012B/$0131) :
  - boule qui arrive devant (ou rattrape par derrière) -> saut ;
  - ennemi immobile qui rebondit sur place -> tir (A seul) jusqu'à disparition ;
  - ennemi qui monte et descend sur place -> attendre qu'il soit en haut, puis passer.
"""
import sys
sys.path.insert(0, '.')
from emu import pos
from cynes import NES_INPUT_UP, NES_INPUT_A, NES_INPUT_B, NES_INPUT_RIGHT

C = 0x91


class Pilot:
    def __init__(self, nes, grid):
        self.nes, self.g, self.frames, self.shots, self.log = nes, grid, 0, [], []
        self.hist = {}            # emplacement -> positions récentes
        self.events = []
        self.hoppers = False      # True : drapeau 1 = rebondisseur à abattre de loin (tour 4)
        self.jump_gaps = False    # True : sauter chaque vide d'une case (tour 5)
        self.jump_walls = False   # True : sauter sur les piliers de 2 de haut (tour 6)

    def step(self, btn=0):
        self.nes.controller = btn
        f = self.nes.step(1)
        self.frames += 1
        self.last = f
        self._track()
        return f

    def state(self):
        n = self.nes
        return n[0xB0] >> 3, n[0xB0] & 7, ((n[0xB3] << 8) | n[0xB2]) / 4

    def _track(self):
        n = self.nes
        for i in range(6):
            a = n[0x125 + i] / 8
            r = ((n[0x131 + i] << 8) | n[0x12B + i]) / 4
            h = self.hist.setdefault(i, [])
            h.append((a, r))
            del h[:-24]

    def enemies(self):
        """[(dx, dy, vx, vy_range)] relatifs à la grenouille, hors grenouille et emplacements vides."""
        n = self.nes
        fa = n[0xB0] / 8
        fr = ((n[0xB3] << 8) | n[0xB2]) / 4
        out = []
        for i, h in self.hist.items():
            a, r = h[-1]
            if r < 0.5:
                continue
            dx = ((a - fa + 8) % 16) - 8
            if abs(dx) < 0.35 and abs(r - fr) < 0.6:      # la grenouille elle-même
                continue
            a0 = h[0][0]
            vx = (((a - a0 + 8) % 16) - 8) / max(1, len(h) - 1)
            rs = [p[1] for p in h]
            if len(h) >= 24 and len(set(h)) == 1:          # emplacement figé : ennemi détruit
                continue
            vy = r - h[-2][1] if len(h) > 1 else 0
            out.append((dx, r - fr, vx, max(rs) - min(rs), vy, n[0x155 + i]))
        return out

    def course(self, target, max_frames=7000):
        ta, tr = target
        prev_r, ground, cooldown = None, 0, 0
        for _ in range(max_frames):
            a, sub, r = self.state()
            if a == ta and round(r) == tr and sub in (3, 4, 5):
                break
            ground = ground + 1 if (r == prev_r and r == int(r)) else 0
            prev_r = r
            cooldown = max(0, cooldown - 1)
            btn = NES_INPUT_RIGHT
            # 1) ennemis ; drapeau $0155 : 2/9 = boule, 8 = monte-et-descend, 1 = rebondisseur
            ens = self.enemies()
            def kind_of(e):
                dx, dy, vx, vyr, vy, fl = e
                if fl in (2, 9) or (fl == 1 and abs(vx) > 0.01):
                    return "boule"
                if fl == 8:
                    return "vertical"
                return "cible"                       # rebondisseur ou volant : on tire
            air_ahead = any(0.2 < e[0] < 2.6 and 0.9 <= e[1] < 3.5 and kind_of(e) == "cible" for e in ens)
            action = None
            if self.hoppers:
                # tour 4 : rebondisseurs (drapeau 1) -> s'arrêter à portée (~4 angles) et tirer
                hops = [e for e in ens if e[5] == 1 and 0.2 < e[0] < 4.4 and abs(e[1]) < 0.6]
                if hops:
                    action = ("tir", min(h[0] for h in hops))
            for e in ([] if action else sorted(ens, key=lambda e: abs(e[0]))):
                dx, dy, vx, vyr, vy, fl = e
                k = kind_of(e)
                if k == "boule" and abs(dy) < 1.2 and -1.5 < dx < -0.3 and vx > 0.06:
                    action = ("saut", dx) if not air_ahead else ("attente", dx)
                    break
                # en montant un escalier : boule sur l'étage du dessus, juste devant -> attendre qu'elle s'éloigne
                if k == "boule" and 0.5 <= dy < 2.6 and -0.5 < dx < 3.2:
                    if not (vx > 0.03 and dx > 1.2):
                        action = ("attente", dx)
                        break
                    continue
                if not (0.3 < dx < 1.9 and -1.0 < dy < 3.0):
                    continue
                if k == "boule":
                    if abs(dy) >= 1.2:
                        continue
                    if 0.85 < dx < 1.6 and not air_ahead:
                        action = ("saut", dx)
                    elif dx <= 0.85 and vx < -0.01:      # elle arrive de face et tout près : sauter
                        action = ("saut", dx)
                    else:
                        action = ("attente", dx)
                    break
                if k == "vertical":
                    action = ("passe", dx) if (dy > 1.5 and vy > 0) or dy > 4.5 else ("attente", dx)
                    break
                action = ("tir", dx)
                break
            # au pied d'un escalier (case suivante = marche), sauter ferait rater la marche : attendre
            fl_row = int(r) - 1
            nxt = (a + 1) % 16
            at_stair = 0 <= fl_row < 255 and self.g[fl_row][nxt] == 0 and self.g[fl_row + 1][nxt] & 0x80
            if action and action[0] == "saut" and at_stair:
                action = ("attente", action[1])
            if action and ground >= 2:
                kind, dx = action
                if kind == "saut":
                    self.events.append((self.frames, "saut", round(dx, 2)))
                    for _ in range(4):
                        self.step(NES_INPUT_RIGHT | NES_INPUT_A)
                    continue
                if kind == "attente":
                    btn = 0
                elif kind == "tir":
                    btn = NES_INPUT_A if cooldown == 0 else 0
                    if cooldown == 0:
                        cooldown = 10
                        self.events.append((self.frames, "tir", round(dx, 2)))
            # 2) plateformes 91
            floor = int(r) - 1
            ahead = self.g[floor][(a + 1) % 16] if 0 <= floor < 256 else 0
            gap_ahead = (self.jump_gaps and ahead == 0 and 0 <= floor < 255
                         and self.g[floor + 1][(a + 1) % 16] == 0)
            solid = lambda v: v == 0xFF or (v & 0x83) == 0x81          # sol ou bloc (pas une porte)
            wall_ahead = (self.jump_walls and 0 <= floor < 253 and solid(self.g[floor + 1][(a + 1) % 16])
                          and solid(self.g[floor + 2][(a + 1) % 16]))
            if btn == NES_INPUT_RIGHT and ground >= 2 and ((ahead == C and sub >= 5) or (gap_ahead and sub >= 6)
                                                           or (wall_ahead and sub >= 2)):
                self.events.append((self.frames, "saut", 0))
                for _ in range(4):
                    self.step(NES_INPUT_RIGHT | NES_INPUT_A)
                continue
            self.step(btn)
        self.step(0)
        return self.state()

    def action(self, kind):
        if kind == "sortie":
            for _ in range(8):
                self.step(NES_INPUT_UP)
        elif kind == "porte":
            for _ in range(8):
                self.step(NES_INPUT_UP)
            for _ in range(150):
                self.step(0)
        elif kind == "ascenseur":
            # Haut jusqu'à ce que la grenouille ne monte plus
            best, still = self.state()[2], 0
            r0 = best
            for _ in range(900):
                self.step(NES_INPUT_UP)
                r = self.state()[2]
                if r > best:
                    best, still = r, 0
                else:
                    still += 1
                if still > 30 and best > r0:
                    break
            for _ in range(10):
                self.step(0)
        elif kind == "passage":
            for _ in range(10):
                self.step(NES_INPUT_UP | NES_INPUT_B)
            for _ in range(150):
                self.step(0)

    def run(self, plan):
        for item in plan:
            before = self.state()
            if item[0] == "course":
                self.course(item[1])
            else:
                self.action(item[0])
            after = self.state()
            self.log.append(f"{item[0]:8s} {str(item[1:]):12s} {before[0]:2d},{before[2]:5.1f} -> "
                            f"{after[0]:2d},{after[2]:5.1f}  t={self.frames}")
            self.shots.append(self.last.copy())


def wait_tower(nes, page, max_frames=4000):
    """Attend le début de la tour dont la page de base est `page` ($BB)."""
    for i in range(max_frames):
        nes.step(1)
        if nes[0xBB] == page and pos(nes) == (0, 2.0):
            for _ in range(20):
                nes.step(1)
            return i
    raise RuntimeError("la tour n'a pas commencé")
