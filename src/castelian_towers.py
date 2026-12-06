#!/usr/bin/env python3
"""Castelian (NES, Europe) : extraction, vérification et réinjection des 8 tours.

Format (voir NOTES.md) :
  - tour n : bank PRG = TOWER_BANK[n], pages $PP..$PP+15 (PP = TOWER_PAGE[n])
  - 16 colonnes = 16 angles autour de la tour ; une page (256 octets) par angle
  - octet bas de l'adresse = ligne (0 en bas) ; 1 octet par case

Usage :
  python castelian_towers.py extract   ROM.nes tours/        # tourN.txt + tourN.png
  python castelian_towers.py check     ROM.nes tours/        # vérifie sans écrire
  python castelian_towers.py build     ROM.nes tours/ out.nes [--ips out.ips] [--titre PLUS]
  python castelian_towers.py roundtrip ROM.nes               # extract -> build == ROM ?

Paramètres en tête de chaque tourN.txt (modifiables) :
  @temps 100          temps limite (000-999)
  @sortie 4 43        porte de sortie : angle, ligne de la case basse de la porte
  @bonus 9 20         porte bonus (B devant la porte) : angle, ligne
  @limite 50          limite haute ($DF) ; dans le jeu d'origine = ligne de sortie + 6 à 7
  @passage 13 35      destination du passage secret : devant la porte bonus, Haut+B = +1000 points
                      et téléportation à (angle, ligne) ; dans l'original, une porte isolée
  @ascenseur 6 2      un ascenseur : angle, ligne du pied de sa colonne 80 (une ligne par ascenseur)
  @liste91 3 1        case gérée par la liste 1 : toutes les 91 doivent y être (+ C0 éventuels)
  @liste82 12 15      case gérée par la liste 2 : toutes les 82 doivent y être (+ C0 éventuels)
Les listes sont réécrites à leur place d'origine (même capacité) ; une liste d'ascenseurs plus
longue est déplacée dans l'espace libre de la bank 5 ($BFF0, 8 ascenseurs, une seule tour).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HEADER = 16
BANK = 0x4000
ANGLES, ROWS = 16, 256
TOWER_BANK = [0, 0, 0, 1, 1, 1, 2, 2]               # bank 5, table $A2A3
TOWER_PAGE = [0x80, 0x90, 0xA0] * 2 + [0x80, 0x90]  # bank 5, table $A2AB

# Tables de paramètres (bank 5), indexées par n° de tour 0..7
B5 = HEADER + 5 * BANK - 0x8000
T_TIME = 0xA282   # 3 octets par tour : chiffres centaines, dizaines, unités
T_LIMIT = 0xA2DB  # -> $DF
T_EXIT_A, T_EXIT_R = 0xA2E3, 0xA2EB    # -> $019E (angle, OR page) / $019D (ligne)
T_BONUS_A, T_BONUS_R = 0xA2F3, 0xA2FB  # -> $01F9 / $01F8
# Listes par tour : (table des pointeurs lo/hi, table des tailles n-1) ; entrées = (ligne, angle)
LISTS = {
    "ascenseur": (0xA323, 0xA31B),   # -> $7A,X / $6B,X  (15 max en RAM)
    "liste91": (0xA3CD, 0xA3C5),     # -> $8D,X / $99,X
    "liste82": (0xA459, 0xA451),     # -> $C9,X / $C2,X ; taille $FF = liste vide
}
FREE_LIFTS = (0xBFF0, 8)             # 16 octets libres en fin de bank 5
# Destination du passage secret (porte bonus + Haut+B) : bank fixe, indexée par tour
FIX = HEADER + 7 * BANK - 0xC000
T_WARP_ANG, T_WARP_LO, T_WARP_HI = 0xECF2, 0xECFA, 0xED02   # angle*8+4, (ligne*4) lo / hi

# Codes : 2 bits bas = type (0 trajet d'ascenseur, 1 sol, 3 porte), bit 7 = bloc
LEGEND = {
    0x00: "vide",
    0x81: "plateforme",
    0x91: "plateforme qui s'effondre sous les pieds (à sauter) ; @liste91 conseillée",
    0xB1: "plateforme glissante (entraîne vers la droite)",
    0x80: "trajet d'ascenseur (invisible) ; l'ascenseur doit être déclaré par @ascenseur au pied",
    0x83: "porte : Haut = traverser la tour (ressort à l'angle +8)",
    0xE3: "porte, dessin de fenêtre",
    0xFF: "bloc solide (marche courte, bloque le passage)",
    0x82: "invisible, non solide ; objet de la liste 2 (@liste82), rôle exact inconnu",
    0xC0: "invisible, non solide ; peut figurer dans @liste91 ou @liste82, rôle inconnu",
    0x10: "ennemi : boule roulante", 0x20: "ennemi", 0x30: "ennemi", 0x40: "ennemi volant (vertical)",
    0x50: "ennemi", 0x60: "ennemi", 0x70: "ennemi",
}


def offset(tower: int, angle: int, row: int) -> int:
    return HEADER + TOWER_BANK[tower] * BANK + (TOWER_PAGE[tower] - 0x80 + angle) * 256 + row


def is_door(v: int) -> bool:
    return bool(v & 0x80) and v != 0xFF and v & 3 == 3


def is_floor(v: int) -> bool:
    return v == 0xFF or (bool(v & 0x80) and v & 3 == 1)


# ---------- lecture / écriture ----------

def read_tower(rom: bytes, t: int) -> list[list[int]]:
    return [[rom[offset(t, a, r)] for a in range(ANGLES)] for r in range(ROWS)]


def list_info(rom: bytes, t: int, name: str) -> tuple[int, int]:
    """(adresse CPU de la liste, nombre d'entrées)"""
    ptr_t, n_t = LISTS[name]
    n = rom[B5 + n_t + t]
    addr = rom[B5 + ptr_t + 2 * t] | rom[B5 + ptr_t + 2 * t + 1] << 8
    return addr, (0 if n == 0xFF else n + 1)


def read_list(rom: bytes, t: int, name: str) -> list[tuple[int, int]]:
    addr, n = list_info(rom, t, name)
    return [(rom[B5 + addr + 2 * i + 1], rom[B5 + addr + 2 * i]) for i in range(n)]  # (angle, ligne)


def read_params(rom: bytes, t: int) -> dict:
    p = lambda table, i=0: rom[B5 + table + i]
    d = [p(T_TIME, 3 * t + k) for k in range(3)]
    prm = {
        "temps": d[0] * 100 + d[1] * 10 + d[2],
        "sortie": (p(T_EXIT_A, t), p(T_EXIT_R, t)),
        "bonus": (p(T_BONUS_A, t), p(T_BONUS_R, t)),
        "limite": p(T_LIMIT, t),
    }
    h = rom[FIX + T_WARP_LO + t] | rom[FIX + T_WARP_HI + t] << 8
    prm["passage"] = (rom[FIX + T_WARP_ANG + t] >> 3, h >> 2)
    prm["_passage_raw"] = (rom[FIX + T_WARP_ANG + t], h)
    for name in LISTS:
        lst = read_list(rom, t, name)
        prm[name] = [] if lst == [(4, 120)] else lst       # entrée fictive écrite pour une liste vide
    prm["volants"] = read_flyers(rom, t)
    return prm


def write_params(out: bytearray, t: int, prm: dict, orig: bytes) -> None:
    s = f"{prm['temps']:03d}"
    for k in range(3):
        out[B5 + T_TIME + 3 * t + k] = int(s[k])
    out[B5 + T_EXIT_A + t], out[B5 + T_EXIT_R + t] = prm["sortie"]
    out[B5 + T_BONUS_A + t], out[B5 + T_BONUS_R + t] = prm["bonus"]
    out[B5 + T_LIMIT + t] = prm["limite"]
    wa, wr = prm["passage"]
    if (wa, wr) != (orig[FIX + T_WARP_ANG + t] >> 3, (orig[FIX + T_WARP_LO + t] | orig[FIX + T_WARP_HI + t] << 8) >> 2):
        out[FIX + T_WARP_ANG + t] = wa * 8 + 4
        out[FIX + T_WARP_LO + t], out[FIX + T_WARP_HI + t] = (wr * 4) & 0xFF, (wr * 4) >> 8
    for name, (ptr_t, n_t) in LISTS.items():
        new = prm[name]
        if new == read_list(orig, t, name):
            continue                                   # inchangée : ne rien toucher
        addr, cap = list_info(orig, t, name)
        if len(new) > cap:
            if name != "ascenseur" or len(new) > FREE_LIFTS[1]:
                raise ValueError(f"tour {t + 1} : {len(new)} entrées @{name}, capacité {cap}"
                                 + (f" (ou {FREE_LIFTS[1]} en déplaçant la liste)" if name == "ascenseur" else ""))
            if out[B5 + FREE_LIFTS[0]] != 0xFF:
                raise ValueError("l'espace libre $BFF0 est déjà utilisé par une autre tour")
            addr = FREE_LIFTS[0]
            out[B5 + ptr_t + 2 * t], out[B5 + ptr_t + 2 * t + 1] = addr & 0xFF, addr >> 8
        if not new:
            # Jamais de liste vide : la boucle de la liste 1 lit toujours une entrée, et une
            # liste 2 de taille $FF (prévue par le code) laisse l'écran noir en pratique.
            new = [(4, 120)]                           # case vide, hors de toute tour testée
        out[B5 + n_t + t] = len(new) - 1
        for i, (a, r) in enumerate(new):
            out[B5 + addr + 2 * i], out[B5 + addr + 2 * i + 1] = r, a


def used_height(grid) -> int:
    rows = [r for r in range(ROWS) if any(grid[r])]
    return (max(rows) + 1) if rows else 0


# ---------- format texte ----------

def to_text(grid, prm: dict, t: int) -> str:
    h = used_height(grid)
    out = [f"# Castelian - tour {t + 1} (bank {TOWER_BANK[t]}, ${TOWER_PAGE[t]:02X}00)",
           f"@temps {prm['temps']}",
           f"@sortie {prm['sortie'][0]} {prm['sortie'][1]}",
           f"@bonus {prm['bonus'][0]} {prm['bonus'][1]}",
           f"@limite {prm['limite']}",
           f"@passage {prm['passage'][0]} {prm['passage'][1]}"]
    if not prm.get("volants", True):
        out.append("@volants non")
    for name in LISTS:
        out += [f"@{name} {a} {r}" for a, r in prm.get(name, [])]
    out += [
           "# Grille : 16 colonnes = angles 0..15 ; haut du fichier = haut de la tour ; '..' = vide",
           "# Le joueur démarre à l'angle 0, ligne 2 (debout sur la ligne 1).",
           "# Codes :"]
    out += [f"#   {k:02X} = {v}" for k, v in LEGEND.items() if k]
    out.append("#     " + " ".join(f"{a:>2}" for a in range(ANGLES)))
    for r in range(h - 1, -1, -1):
        out.append(f"{r:3d}: " + " ".join(".." if v == 0 else f"{v:02X}" for v in grid[r]))
    return "\n".join(out) + "\n"


def from_text(text: str) -> tuple[list[list[int]], dict]:
    grid = [[0] * ANGLES for _ in range(ROWS)]
    prm: dict = {name: [] for name in LISTS}   # le fichier fait foi : liste absente = vide
    for n, ln in enumerate(text.splitlines(), 1):
        s = ln.strip()
        if not s or s.startswith("#"):
            continue
        if s.startswith("@"):
            key, *vals = s[1:].split()
            if key == "volants":
                if vals not in (["oui"], ["non"]):
                    raise ValueError(f"ligne {n} : @volants oui|non")
                prm["volants"] = vals[0] == "oui"
                continue
            vals = [int(v) for v in vals]
            if key in ("sortie", "bonus", "passage"):
                prm[key] = (vals[0], vals[1])
            elif key in LISTS:
                prm.setdefault(key, []).append((vals[0], vals[1]))
            elif key in ("temps", "limite"):
                prm[key] = vals[0]
            else:
                raise ValueError(f"ligne {n} : paramètre inconnu @{key}")
            continue
        r, cells = s.split(":", 1)
        vals = cells.split()
        if len(vals) != ANGLES:
            raise ValueError(f"ligne {n} : {len(vals)} cases au lieu de {ANGLES}")
        r = int(r)
        if not 0 <= r < ROWS:
            raise ValueError(f"ligne {n} : numéro de ligne {r} hors de 0..255")
        grid[r] = [0 if v == ".." else int(v, 16) for v in vals]
    return grid, prm


# ---------- vérifications de jouabilité (règles observées dans le jeu d'origine) ----------

def check(grid, prm: dict, t: int) -> list[str]:
    msgs = []
    a, r = prm["sortie"]
    if not (0 <= a < 16 and 0 < r < 255):
        msgs.append(f"ERREUR sortie ({a},{r}) hors grille")
    else:
        if not is_door(grid[r][a]):
            msgs.append(f"ERREUR la sortie ({a},{r}) n'est pas une porte (code {grid[r][a]:02X})")
        if not (is_floor(grid[r - 1][a]) or grid[r - 1][a] == 0x80):
            msgs.append(f"ATTENTION rien sous la porte de sortie ({a},{r - 1})")
        if not 5 <= prm["limite"] - r <= 8:
            msgs.append(f"ATTENTION @limite {prm['limite']} : le jeu d'origine utilise sortie+6/7 = {r + 7}")
    pa, pr = prm.get("passage", (0, 0))
    if not (is_floor(grid[pr - 1][pa]) or grid[pr - 1][pa] == 0x80):
        msgs.append(f"info rien sous la destination du passage secret ({pa},{pr - 1}) : le joueur tombera")
    ba, br = prm["bonus"]
    if not is_door(grid[br][ba]):
        msgs.append(f"ATTENTION la porte bonus ({ba},{br}) n'est pas une porte")
    if not 0 <= prm["temps"] <= 999:
        msgs.append("ERREUR @temps doit être entre 0 et 999")
    if not any(is_floor(v) for v in grid[1]) or not is_floor(grid[1][0]):
        msgs.append("ERREUR pas de sol à l'angle 0, ligne 1 (point de départ)")
    for rr in range(ROWS):
        for aa in range(ANGLES):
            v = grid[rr][aa]
            if is_door(v) and (aa, rr) not in (prm["sortie"],) and not is_door(grid[rr][(aa + 8) % 16]):
                if not (rr > 0 and is_door(grid[rr - 1][aa])):  # signaler une fois par porte
                    msgs.append(f"info porte ({aa},{rr}) sans jumelle à l'angle {(aa + 8) % 16}")
            if v and v not in LEGEND:
                msgs.append(f"ATTENTION code {v:02X} inconnu en ({aa},{rr})")
    lifts = prm.get("ascenseur", [])
    if len(lifts) > 15:
        msgs.append(f"ERREUR {len(lifts)} ascenseurs : 15 au maximum")
    for la, lr in lifts:
        if not (grid[lr][la] == 0x80 and grid[lr - 1][la] != 0x80):
            msgs.append(f"ERREUR @ascenseur {la} {lr} n'est pas le pied d'une colonne 80")
    for aa in range(ANGLES):
        for rr in range(1, ROWS):
            if grid[rr][aa] == 0x80 and grid[rr - 1][aa] != 0x80 and (aa, rr) not in lifts:
                msgs.append(f"info colonne 80 en ({aa},{rr}) sans ascenseur déclaré (trajet inerte)")
    l91, l82 = set(prm.get("liste91", [])), set(prm.get("liste82", []))
    for rr in range(ROWS):
        for aa in range(ANGLES):
            if grid[rr][aa] == 0x91 and (aa, rr) not in l91:
                # testé : une 91 hors liste s'effondre et réapparaît après une vie perdue comme les
                # autres ; la liste (12 max, capacité ROM par tour) sert sans doute à l'affichage.
                msgs.append(f"info 91 en ({aa},{rr}) hors @liste91 (fonctionne, affichage non vérifié)")
            if grid[rr][aa] == 0x82 and (aa, rr) not in l82:
                msgs.append(f"ERREUR 82 en ({aa},{rr}) absente de @liste82")
    if used_height(grid) > 250:
        msgs.append("ATTENTION tour très haute : non testé au-delà de 124 lignes")
    return msgs


# ---------- rendu ----------

def render(grid, path: Path, prm: dict | None = None, scale: int = 10) -> None:
    from PIL import Image, ImageDraw
    h = max(used_height(grid), 1)
    col = {0x00: (18, 18, 28), 0x81: (230, 120, 230), 0x91: (255, 170, 60), 0xB1: (120, 220, 255),
           0x80: (150, 90, 200), 0x83: (90, 200, 255), 0xE3: (60, 140, 255), 0xFF: (240, 240, 240),
           0x82: (90, 90, 90), 0xC0: (120, 120, 120)}
    img = Image.new("RGB", (ANGLES * scale, h * scale))
    d = ImageDraw.Draw(img)
    for r in range(h):
        for a in range(ANGLES):
            v = grid[r][a]
            c = col.get(v, (120, 255, 120) if v and not v & 0x80 else (255, 0, 0))
            y = (h - 1 - r) * scale
            d.rectangle([a * scale, y, a * scale + scale - 2, y + scale - 2], fill=c)
    if prm:
        for (a, r), c in ((prm["sortie"], (255, 230, 0)), (prm["bonus"], (0, 255, 160))):
            if r < h:
                y = (h - 1 - r) * scale
                d.rectangle([a * scale - 1, y - 2 * scale - 1, a * scale + scale - 1, y + scale - 1], outline=c, width=2)
    img.save(path)


# ---------- ennemis volants propres à chaque tour ----------
# Le jeu lance un volant (état 7 en $0150,X) quand le compte à rebours $0164 passe sous 0 ; $FF = jamais.
# Code d'origine en $D5B0 : LDA $0164 / CMP #$FF / BEQ $D60B (pas de volant).
# Patch : JSR $C6E1 / BEQ $D60B / NOP NOP ; la routine renvoie Z=1 si la tour courante n'a pas de volants.
FLY_SITE, FLY_ORIG = 0xD5B0, bytes.fromhex("AD6401C9FFF054")
FLY_PATCH = bytes.fromhex("20E1C6F056EAEA")
FLY_FREE = 0xC6E1                      # 31 octets libres en bank fixe
FLY_TABLE = FLY_FREE + 17
FLY_CODE = bytes([0xA4, 0x14,                 # LDY $14        (joueur courant)
                  0xB9, 0x0A, 0x00,           # LDA $000A,Y    (n° de tour, comme en $D5A2)
                  0xA8,                       # TAY
                  0xB9, FLY_TABLE & 0xFF, FLY_TABLE >> 8,  # LDA table,Y  (0 = pas de volants)
                  0xF0, 0x05,                 # BEQ fin        (Z=1)
                  0xAD, 0x64, 0x01,           # LDA $0164
                  0xC9, 0xFF,                 # CMP #$FF       (comme le code d'origine)
                  0x60])                      # fin : RTS


def read_flyers(rom: bytes, t: int) -> bool:
    if rom[FIX + FLY_SITE: FIX + FLY_SITE + 7] != FLY_PATCH:
        return True
    return rom[FIX + FLY_TABLE + t] != 0


# ---------- construction ----------

def build(rom: bytes, towers: dict[int, tuple[list[list[int]], dict]]) -> bytes:
    out = bytearray(rom)
    for t, (grid, prm) in towers.items():
        for r in range(ROWS):
            for a in range(ANGLES):
                out[offset(t, a, r)] = grid[r][a]
        write_params(out, t, {**read_params(rom, t), **prm}, rom)
    flyers = [towers[t][1].get("volants", True) if t in towers else read_flyers(rom, t) for t in range(8)]
    if not all(flyers):
        site = out[FIX + FLY_SITE: FIX + FLY_SITE + 7]
        if site not in (FLY_ORIG, FLY_PATCH):
            raise ValueError("code des volants inattendu en $D5B0")
        free = out[FIX + FLY_FREE: FIX + FLY_FREE + 25]
        if site == FLY_ORIG and free != b"\xff" * 25:
            raise ValueError("l'espace libre $C6E1 est déjà utilisé")
        out[FIX + FLY_SITE: FIX + FLY_SITE + 7] = FLY_PATCH
        out[FIX + FLY_FREE: FIX + FLY_FREE + 17] = FLY_CODE
        out[FIX + FLY_TABLE: FIX + FLY_TABLE + 8] = bytes(1 if f else 0 for f in flyers)
    return bytes(out)


def ips(orig: bytes, new: bytes) -> bytes:
    out = bytearray(b"PATCH")
    i = 0
    while i < len(new):
        if orig[i] == new[i]:
            i += 1
            continue
        if i == 0x454F46:  # offset 'EOF' interdit : reculer d'un octet
            i -= 1
        j = i
        while j < len(new) and orig[j] != new[j] and j - i < 0xFFFF:
            j += 1
        out += i.to_bytes(3, "big") + (j - i).to_bytes(2, "big") + new[i:j]
        i = j
    return bytes(out + b"EOF")


# ---------- écran titre ----------
# La 3e ligne de texte de l'écran titre (vide à l'origine) est affichée par le code en $F8FD :
#   LDA #hi / STA $2006 ; LDA #lo / STA $2006 ; LDA #>texte / STA $19 ; LDA #<texte / STA $18 ; JSR $FC33
# On la redirige vers un texte placé dans l'espace libre de la bank fixe ($FFC4-$FFF9, 54 octets).
TITLE_FREE = 0xFFC4
TITLE_PATCH = {"ppu_hi": 0xF8FE, "ppu_lo": 0xF903, "txt_hi": 0xF908, "txt_lo": 0xF90C}
TITLE_ORIG = {"ppu_hi": 0x23, "ppu_lo": 0x66, "txt_hi": 0xFC, "txt_lo": 0x0C}


TITLE_NT = [(0, 12, 0x8000), (12, 24, 0x8DC0)]   # image du titre (bank 5) : lignes [a,b) depuis l'adresse


def font_tile(c: str) -> int:
    """Tuile de la police du jeu (routine $FC33) : A-Z -> $C4.., 0-9 -> $DF.., espace -> $FF."""
    if c == " ":
        return 0xFF
    if c.isdigit():
        return 0xDF + ord(c) - ord("0")
    return 0xC4 + ord(c) - ord("A")


def apply_title(out: bytearray, text: str, row: int, col: int) -> None:
    """Ajoute un texte sur l'écran titre (A-Z, 0-9, espace).
    Lignes 0-23 : écrit directement dans l'image du titre (bank 5). Lignes 24-29 : réutilise la
    3e ligne de crédits (vide à l'origine), avec le texte dans l'espace libre de la bank fixe."""
    text = text.upper()
    if not all(c.isascii() and (c.isalnum() or c == " ") for c in text):
        raise ValueError("la police du titre n'a que A-Z, 0-9 et l'espace")
    if not (0 <= row < 30 and 0 <= col and col + len(text) <= 32):
        raise ValueError("le texte sort de l'écran (32 colonnes x 30 lignes)")
    if row < 24:
        a0, a1, addr = next(t for t in TITLE_NT if t[0] <= row < t[1])
        o = B5 + addr + (row - a0) * 32 + col
        out[o:o + len(text)] = bytes(font_tile(c) for c in text)
        return
    if len(text) + 1 > 0xFFFA - TITLE_FREE:
        raise ValueError("texte trop long (53 caractères max)")
    for k, v in TITLE_ORIG.items():
        if out[FIX + TITLE_PATCH[k]] != v:
            raise ValueError("une seule ligne de texte possible en bas de l'écran titre")
    ppu = 0x2000 + row * 32 + col
    out[FIX + TITLE_PATCH["ppu_hi"]], out[FIX + TITLE_PATCH["ppu_lo"]] = ppu >> 8, ppu & 0xFF
    out[FIX + TITLE_PATCH["txt_hi"]], out[FIX + TITLE_PATCH["txt_lo"]] = TITLE_FREE >> 8, TITLE_FREE & 0xFF
    data = text.encode("ascii") + b"\0"
    out[FIX + TITLE_FREE: FIX + TITLE_FREE + len(data)] = data


def load_dir(rom: bytes, d: Path) -> dict:
    towers = {}
    for t in range(8):
        f = d / f"tour{t + 1}.txt"
        if f.exists():
            grid, prm = from_text(f.read_text())
            towers[t] = (grid, {**read_params(rom, t), **prm})
    return towers


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract"); e.add_argument("rom", type=Path); e.add_argument("dir", type=Path)
    c = sub.add_parser("check"); c.add_argument("rom", type=Path); c.add_argument("dir", type=Path)
    b = sub.add_parser("build"); b.add_argument("rom", type=Path); b.add_argument("dir", type=Path)
    b.add_argument("out", type=Path); b.add_argument("--ips", type=Path)
    b.add_argument("--force", action="store_true", help="construire malgré les erreurs")
    b.add_argument("--titre", help="texte ajouté à l'écran titre (A-Z, 0-9, espace), ex. PLUS")
    b.add_argument("--titre-pos", nargs=2, type=int, default=[2, 25], metavar=("LIGNE", "COLONNE"),
                   help="position du texte (défaut : ligne 2, colonne 25, au-dessus de la fin du logo)")
    rt = sub.add_parser("roundtrip"); rt.add_argument("rom", type=Path)
    a = ap.parse_args()
    rom = a.rom.read_bytes()
    if rom[:4] != b"NES\x1a" or len(rom) != HEADER + 8 * BANK:
        print("ROM inattendue (Castelian Europe, 128 Ko de PRG attendus).", file=sys.stderr)
        return 1

    if a.cmd == "extract":
        a.dir.mkdir(parents=True, exist_ok=True)
        for t in range(8):
            g, p = read_tower(rom, t), read_params(rom, t)
            (a.dir / f"tour{t + 1}.txt").write_text(to_text(g, p, t), encoding="utf-8")
            render(g, a.dir / f"tour{t + 1}.png", p)
            print(f"tour {t + 1} : hauteur {used_height(g)}, temps {p['temps']}, sortie {p['sortie']}")
        return 0

    towers = {t: (read_tower(rom, t), read_params(rom, t)) for t in range(8)}
    if a.cmd == "roundtrip":
        back = {t: from_text(to_text(g, p, t)) for t, (g, p) in towers.items()}
        ok = build(rom, back) == rom
        print("aller-retour identique : OK" if ok else "ÉCHEC : la reconstruction diffère")
        return 0 if ok else 1

    towers.update(load_dir(rom, a.dir))
    errors = 0
    for t, (g, p) in sorted(towers.items()):
        msgs = check(g, p, t)
        errors += sum(m.startswith("ERREUR") for m in msgs)
        for m in msgs:
            if not m.startswith("info"):
                print(f"tour {t + 1} : {m}")
    if a.cmd == "check":
        print("aucune erreur" if not errors else f"{errors} erreur(s)")
        return 1 if errors else 0
    if errors and not a.force:
        print("Construction annulée (utiliser --force pour passer outre).", file=sys.stderr)
        return 1
    new = build(rom, towers)
    if a.titre:
        buf = bytearray(new)
        apply_title(buf, a.titre, *a.titre_pos)
        new = bytes(buf)
    a.out.write_bytes(new)
    print(f"{a.out} écrit ({sum(x != y for x, y in zip(rom, new))} octets modifiés)")
    if a.ips:
        a.ips.write_bytes(ips(rom, new))
        print(f"{a.ips} écrit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
