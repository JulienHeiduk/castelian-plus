#!/usr/bin/env python3
"""Plans annotés des 8 tours pour la soluce : la tour déroulée (16 colonnes = un tour complet),
avec le départ, la sortie, la porte bonus, l'arrivée du passage secret et les étapes numérotées."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent.parent     # racine du dépôt
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon
from castelian_towers import from_text
from soluce_data import TOWERS

INK = "#1d1b2e"
COL = {
    "sol": "#b46bd0", "marche": "#b46bd0", "effondre": "#f0a640", "glisse": "#6cc7e6",
    "trajet": "#e6dcf2", "porte": "#4a63c8", "bloc": "#5b5a66",
}


def classify(v):
    if v == 0:
        return None
    if v & 0x80 == 0:
        return "ennemi"
    if v == 0xFF:
        return "bloc"
    if v == 0x80:
        return "trajet"
    if v in (0x83, 0xE3):
        return "porte"
    if v == 0x91:
        return "effondre"
    if v == 0xB1:
        return "glisse"
    if v & 3 == 1:
        return "sol"
    return None


def draw(k, out, scale=0.32):
    g, p = from_text((ROOT / "towers" / f"tour{k + 1}.txt").read_text(encoding="utf-8"))
    top = max(r for r in range(256) for a in range(16) if g[r][a]) + 3
    w, h = 16, top
    fig = plt.figure(figsize=(w * scale + 0.9, h * scale + 0.6), dpi=200)
    ax = fig.add_axes([0.6 / (w * scale + 0.9), 0.35 / (h * scale + 0.6),
                       (w * scale) / (w * scale + 0.9), (h * scale) / (h * scale + 0.6)])
    ax.set_xlim(0, 16)
    ax.set_ylim(0, h)
    ax.set_facecolor("#fbf8f1")
    for r in range(h):
        for a in range(16):
            kind = classify(g[r][a])
            if kind is None:
                continue
            v = g[r][a]
            if kind == "ennemi":
                code = v & 0x70
                if code == 0x30:
                    ax.add_patch(Circle((a + .5, r + .5), .36, color="#3f9e4d"))
                elif code in (0x40, 0x50):
                    ax.add_patch(Polygon([(a + .15, r + .2), (a + .85, r + .2), (a + .5, r + .85)], color="#d9a400"))
                else:
                    ax.add_patch(Circle((a + .5, r + .5), .36, color="#c8323c"))
                continue
            if kind == "trajet":
                ax.add_patch(Rectangle((a + .3, r), .4, 1, color=COL[kind], lw=0))
                continue
            ax.add_patch(Rectangle((a + .04, r + .04), .92, .92, color=COL[kind], lw=0))
    # ascenseurs : la cabine au pied de la colonne
    for a, r in p.get("ascenseur", []):
        if r < 120:
            ax.add_patch(Rectangle((a + .08, r + .3), .84, .4, color="#7a3fa0", lw=0))

    def badge(a, r, txt, color, dy=0.0):
        ax.add_patch(Rectangle((a + .05, r + dy + .05), .9, .9, facecolor=color, edgecolor=INK, lw=.8, zorder=5))
        ax.text(a + .5, r + dy + .5, txt, ha="center", va="center", fontsize=10, color="white",
                weight="bold", zorder=6)
    badge(0, 2, "D", "#2b7a3d")
    ex, er = p["sortie"]
    badge(ex, er + 1, "S", "#d4402b")
    if p.get("bonus"):
        ba, br = p["bonus"]
        badge(ba, br + 1, "B", "#0f8f8f")
    pa, pr = p["passage"]
    if (pa, pr) != (0, 2):
        ax.add_patch(Circle((pa + .5, pr + .5), .42, facecolor="none", edgecolor="#0f8f8f", lw=1.4,
                            ls=(0, (2, 1.2)), zorder=5))
        ax.text(pa + .5, pr + 1.3, "P", ha="center", va="center", fontsize=9.5, color="#0f8f8f", weight="bold")
    for i, ((a, r), _) in enumerate(TOWERS[k]["etapes"], 1):
        if (a, r) == (ex, er):
            continue
        ax.add_patch(Circle((a + .5, r + .5), .5, facecolor="#ffffff", edgecolor=INK, lw=1.3, zorder=7))
        ax.text(a + .5, r + .47, str(i), ha="center", va="center", fontsize=10, color=INK, weight="bold", zorder=8)
    ax.set_xticks([x + .5 for x in range(16)])
    ax.set_xticklabels([str(x) for x in range(16)], fontsize=8.5, color="#555")
    ax.set_yticks([y + .5 for y in range(0, h, 5)])
    ax.set_yticklabels([str(y) for y in range(0, h, 5)], fontsize=8.5, color="#555")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_color("#999")
    ax.grid(False)
    for x in range(1, 16):
        ax.axvline(x, color="#ece6da", lw=.4, zorder=0)
    fig.savefig(out, dpi=200)
    plt.close(fig)


def label_at(ax, fig, x, y, label):
    """Écrit l'étiquette et renvoie la position x de l'élément suivant (largeur mesurée)."""
    t = ax.text(x + 1.05, y + .4, label, va="center", fontsize=6.6, color=INK)
    fig.canvas.draw()
    bb = t.get_window_extent().transformed(ax.transData.inverted())
    return bb.x1 + 0.9


def legend(out):
    fig = plt.figure(figsize=(7.2, 0.62), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 36)
    ax.set_ylim(0, 3.1)
    ax.axis("off")
    items = [
        ("rect", COL["sol"], "sol"), ("rect", COL["bloc"], "bloc (pilier)"), ("rect", COL["porte"], "porte"),
        ("lift", None, "ascenseur"), ("rect", COL["effondre"], "s'effondre"),
        ("circ", "#c8323c", "boule"), ("circ", "#3f9e4d", "rebondisseur"), ("tri", "#d9a400", "monte-descend"),
    ]
    x = 0.2
    for kind, c, label in items:
        y = 1.9
        if kind == "rect":
            ax.add_patch(Rectangle((x, y), .8, .8, color=c))
        elif kind == "circ":
            ax.add_patch(Circle((x + .4, y + .4), .36, color=c))
        elif kind == "tri":
            ax.add_patch(Polygon([(x + .05, y + .05), (x + .75, y + .05), (x + .4, y + .75)], color=c))
        else:
            ax.add_patch(Rectangle((x + .28, y - .1), .24, 1, color=COL["trajet"]))
            ax.add_patch(Rectangle((x + .02, y + .2), .76, .35, color="#7a3fa0"))
        x = label_at(ax, fig, x, y, label)
    x = 0.2
    for txt, c, label in [("D", "#2b7a3d", "départ"), ("S", "#d4402b", "sortie"), ("B", "#0f8f8f", "porte bonus"),
                          ("1", None, "étape de la soluce"), ("P", "ring", "arrivée du passage secret")]:
        y = 0.45
        if c == "ring":
            ax.add_patch(Circle((x + .4, y + .4), .38, facecolor="none", edgecolor="#0f8f8f", lw=1.2, ls=(0, (2, 1.2))))
        elif c is None:
            ax.add_patch(Circle((x + .4, y + .4), .4, facecolor="white", edgecolor=INK, lw=.9))
            ax.text(x + .4, y + .38, txt, ha="center", va="center", fontsize=6, weight="bold", color=INK)
        else:
            ax.add_patch(Rectangle((x, y), .8, .8, facecolor=c, edgecolor=INK, lw=.6))
            ax.text(x + .4, y + .4, txt, ha="center", va="center", fontsize=6, weight="bold", color="white")
        x = label_at(ax, fig, x, y, label)
    fig.savefig(out, dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent / "build")
    out.mkdir(parents=True, exist_ok=True)
    for k in range(8):
        draw(k, out / f"plan{k + 1}.png")
    legend(out / "legende.png")
    print("plans écrits dans", out)
