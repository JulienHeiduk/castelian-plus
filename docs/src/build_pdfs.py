#!/usr/bin/env python3
"""Fabrique la notice et la soluce de Castelian+ (PDF, A4).

Entrées (docs_src/build/) : plan1..8.png et legende.png (plans.py), titre.png, ecran1..8.png,
hud.png, fin.png (captures d'écran du jeu).
Sorties : Castelian_Plus_Notice.pdf et Castelian_Plus_Soluce.pdf dans le dossier donné.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table,
                                TableStyle, PageBreak, KeepTogether, NextPageTemplate, CondPageBreak)
from PIL import Image as PILImage
from soluce_data import TOWERS

BUILD = HERE / "build"
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
pdfmetrics.registerFont(TTFont("Sans", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Sans-Oblique", str(FONT_DIR / "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("Cond-Bold", str(FONT_DIR / "DejaVuSansCondensed-Bold.ttf")))
pdfmetrics.registerFont(TTFont("Mono", str(FONT_DIR / "DejaVuSansMono.ttf")))
from reportlab.lib.fonts import addMapping
addMapping("Sans", 0, 0, "Sans")
addMapping("Sans", 1, 0, "Sans-Bold")
addMapping("Sans", 0, 1, "Sans-Oblique")
addMapping("Sans", 1, 1, "Sans-Bold")

INK = colors.HexColor("#1d1b2e")
MUTED = colors.HexColor("#5d5a6e")
PURPLE = colors.HexColor("#7a3fa0")
GREEN = colors.HexColor("#2b7a3d")
TEAL = colors.HexColor("#0f8f8f")
RED = colors.HexColor("#c8323c")
PAPER = colors.HexColor("#fbf8f1")
RULE = colors.HexColor("#e3dccd")

W, H = A4
M = 1.8 * cm

ST = {
    "body": ParagraphStyle("body", fontName="Sans", fontSize=9.6, leading=13.6, textColor=INK, spaceAfter=5),
    "small": ParagraphStyle("small", fontName="Sans", fontSize=8.4, leading=11.6, textColor=MUTED, spaceAfter=3),
    "h1": ParagraphStyle("h1", fontName="Cond-Bold", fontSize=22, leading=26, textColor=INK, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="Cond-Bold", fontSize=14, leading=18, textColor=PURPLE, spaceBefore=10,
                         spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="Sans-Bold", fontSize=10.2, leading=13.5, textColor=INK, spaceBefore=6,
                         spaceAfter=3),
    "kicker": ParagraphStyle("kicker", fontName="Sans-Bold", fontSize=8.4, leading=11, textColor=PURPLE,
                             spaceAfter=2),
    "step": ParagraphStyle("step", fontName="Sans", fontSize=9.4, leading=12.6, textColor=INK),
    "num": ParagraphStyle("num", fontName="Sans-Bold", fontSize=9, leading=12, textColor=colors.white,
                          alignment=TA_CENTER),
    "box": ParagraphStyle("box", fontName="Sans", fontSize=9, leading=12.4, textColor=INK),
    "cover": ParagraphStyle("cover", fontName="Cond-Bold", fontSize=40, leading=44, textColor=INK,
                            alignment=TA_CENTER),
    "coversub": ParagraphStyle("coversub", fontName="Sans", fontSize=13, leading=18, textColor=MUTED,
                               alignment=TA_CENTER),
    "center": ParagraphStyle("center", fontName="Sans", fontSize=8.4, leading=11.6, textColor=MUTED,
                             alignment=TA_CENTER),
    "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.8, leading=11.8, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Sans-Bold", fontSize=8.8, leading=11.8, textColor=INK),
}


def img(path, width=None, height=None):
    """Image à la bonne proportion (largeur ou hauteur imposée, ou les deux en maximum)."""
    w, h = PILImage.open(path).size
    if width and height:
        s = min(width / w, height / h)
    elif width:
        s = width / w
    else:
        s = height / h
    return Image(str(path), width=w * s, height=h * s)


def box(title, text, color):
    t = Table([[Paragraph(f"<b>{title}</b>", ST["box"])], [Paragraph(text, ST["box"])]],
              colWidths=None)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f4efe4")),
        ("LINEBEFORE", (0, 0), (0, -1), 3, color),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 5), ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
        ("TOPPADDING", (0, 1), (-1, -1), 1),
    ]))
    return t


def table(rows, widths, header=True):
    data = [[Paragraph(str(c), ST["cellb" if (header and i == 0) else "cell"]) for c in r]
            for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("LEFTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("LINEBELOW", (0, 0), (-1, 0), 1, INK)]
    t.setStyle(TableStyle(style))
    return t


class Doc(BaseDocTemplate):
    def __init__(self, path, title, running):
        super().__init__(str(path), pagesize=A4, leftMargin=M, rightMargin=M, topMargin=M, bottomMargin=M,
                         title=title, author="Castelian+", subject=title)
        self.running = running
        frame = Frame(M, M, W - 2 * M, H - 2 * M, id="f", leftPadding=0, rightPadding=0, topPadding=0,
                      bottomPadding=0)
        self.addPageTemplates([PageTemplate("cover", [frame], onPage=self.bg_cover),
                               PageTemplate("page", [frame], onPage=self.bg_page)])

    def bg_cover(self, c, doc):
        c.saveState()
        c.setFillColor(PAPER)
        c.rect(0, 0, W, H, fill=1, stroke=0)
        c.setFillColor(PURPLE)
        c.rect(0, H - 0.5 * cm, W, 0.5 * cm, fill=1, stroke=0)
        c.setFillColor(GREEN)
        c.rect(0, 0, W, 0.5 * cm, fill=1, stroke=0)
        c.restoreState()

    def bg_page(self, c, doc):
        c.saveState()
        c.setFillColor(PAPER)
        c.rect(0, 0, W, H, fill=1, stroke=0)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        c.line(M, H - M + 0.55 * cm, W - M, H - M + 0.55 * cm)
        c.setFont("Sans-Bold", 7.5)
        c.setFillColor(PURPLE)
        c.drawString(M, H - M + 0.75 * cm, "CASTELIAN+")
        c.setFont("Sans", 7.5)
        c.setFillColor(MUTED)
        c.drawRightString(W - M, H - M + 0.75 * cm, self.running)
        c.drawCentredString(W / 2, M - 0.9 * cm, str(doc.page))
        c.restoreState()


def cover(story, title, subtitle, note):
    story.append(Spacer(1, 2.2 * cm))
    story.append(Paragraph("CASTELIAN+", ST["cover"]))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(title, ParagraphStyle("t", parent=ST["cover"], fontSize=24, leading=30,
                                                 textColor=PURPLE)))
    story.append(Spacer(1, 0.8 * cm))
    t = img(BUILD / "titre.png", width=12 * cm)
    t.hAlign = "CENTER"
    story.append(t)
    story.append(Spacer(1, 0.8 * cm))
    story.append(Paragraph(subtitle, ST["coversub"]))
    story.append(Spacer(1, 2.4 * cm))
    story.append(Paragraph(note, ST["center"]))
    story.append(NextPageTemplate("page"))
    story.append(PageBreak())


# ---------------------------------------------------------------- notice

def notice(out):
    doc = Doc(out, "Castelian+ — Notice", "Notice")
    s = []
    cover(s, "Notice", "Huit nouvelles tours pour Castelian (NES, 1991)",
          "Castelian+ est un mod de fan, gratuit et non officiel. Il se joue en appliquant un patch "
          "sur votre propre copie du jeu d'origine.")
    P = lambda t: s.append(Paragraph(t, ST["body"]))

    s.append(Paragraph("Bienvenue dans Castelian+", ST["h1"]))
    P("Une grenouille doit gravir huit tours qui se dressent au milieu de la mer. Arrivée au sommet, "
      "elle franchit la porte de sortie et la tour s'enfonce dans les flots. Castelian+ garde le jeu, "
      "les commandes et les graphismes de Castelian, mais <b>les huit tours sont entièrement nouvelles</b> : "
      "chacune repose sur une idée, des ascenseurs de la première aux pièges du Grand Final.")
    P("Cette notice explique comment installer le patch, les commandes, les règles et tout ce que "
      "vous croiserez dans les tours. La soluce, fournie à part, donne le chemin complet de chaque tour.")

    s.append(Paragraph("Installation", ST["h2"]))
    P("Il vous faut <b>votre propre copie</b> de la cartouche <b>Castelian (Europe)</b> au format .nes. "
      "Castelian+ ne fournit pas le jeu : seulement le fichier de patch <font face='Mono'>castelian_plus.ips</font>.")
    s.append(table([
        ["Étape", "Comment faire"],
        ["1. Vérifier la ROM", "Castelian (Europe), 128 Ko de programme. Somme de contrôle CRC32 sans "
                                "l'en-tête : <font face='Mono'>CF7CA9BD</font>."],
        ["2. Appliquer le patch", "Avec Floating IPS (Flips), Lunar IPS ou RomPatcher.js (dans le navigateur) : "
                                  "choisir le patch, puis la ROM. Gardez une copie de l'original."],
        ["3. Jouer", "Dans un émulateur NES (Mesen, FCEUX, Nestopia...), réglé en PAL de préférence : "
                     "c'est une version européenne. L'écran titre affiche « PLUS »."],
    ], [4 * cm, W - 2 * M - 4 * cm]))
    s.append(Spacer(1, 4))
    s.append(Paragraph("Sur une vraie console, une cartouche flashable (de type EverDrive) lit la ROM patchée "
                       "comme un émulateur.", ST["small"]))

    s.append(Paragraph("Commandes", ST["h2"]))
    s.append(table([
        ["Bouton", "Action"],
        ["Gauche / Droite", "Marcher. La tour tourne autour de la grenouille."],
        ["A", "Tirer, droit devant."],
        ["A + Gauche / Droite", "Sauter : franchit un vide d'une case, ou monte sur un pilier."],
        ["Haut", "Traverser une porte, monter en ascenseur, entrer dans la sortie."],
        ["Bas", "Redescendre en ascenseur."],
        ["Haut + B", "Devant une porte bonus : +1000 points et passage secret."],
        ["Start", "Commencer la partie, pause."],
    ], [4.2 * cm, W - 2 * M - 4.2 * cm]))

    s.append(CondPageBreak(9 * cm))
    s.append(Paragraph("L'écran de jeu", ST["h2"]))
    hud = img(BUILD / "hud.png", width=9.5 * cm)
    hud_txt = [Paragraph("De gauche à droite, sous la tour :", ST["body"]),
               Paragraph("• <b>Vies</b> restantes ;", ST["body"]),
               Paragraph("• <b>Sablier</b> : le temps qui reste pour cette tour ;", ST["body"]),
               Paragraph("• <b>Score</b> ;", ST["body"]),
               Paragraph("• <b>Tour</b> en cours (1 à 8).", ST["body"])]
    t = Table([[hud, hud_txt]], colWidths=[10 * cm, W - 2 * M - 10 * cm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    s.append(t)

    s.append(Paragraph("Règles", ST["h2"]))
    P("<b>Le temps.</b> Chaque tour a son sablier. S'il tombe à zéro, vous perdez une vie.")
    P("<b>Les chutes.</b> Tomber d'un étage vous fait atterrir plus bas : on remonte. Tomber dans l'eau, "
      "au pied de la tour, coûte une vie.")
    P("<b>Les ennemis.</b> Un ennemi qui vous touche vous fait tomber à travers tous les étages jusqu'à l'eau : "
      "vie perdue, et la tour reprend depuis le bas (les ascenseurs aussi reviennent en bas).")
    P("<b>Fin de tour.</b> La sortie franchie, la tour s'enfonce et un décompte ajoute des points pour le "
      "temps restant, la technique et les extras. Puis vient la tour suivante. Après la huitième : "
      "félicitations !")

    s.append(PageBreak())
    s.append(Paragraph("Ce que vous trouverez dans les tours", ST["h1"]))
    s.append(table([
        ["Élément", "Ce qu'il faut savoir"],
        ["Escalier", "Monte d'une marche par case : il suffit de marcher."],
        ["Vide d'une case", "Se saute (A + direction). Décollez tard, sur la fin de la case. "
                            "Deux cases de vide : impossible."],
        ["Pilier", "Deux cases de haut. Sautez en arrivant contre lui : on atterrit dessus. "
                   "Si vous poussez contre le mur, la grenouille rebondit : lâchez, puis sautez."],
        ["Porte", "Haut : on traverse la tour et on ressort de l'autre côté, à la même hauteur."],
        ["Ascenseur", "Montez dessus, Haut : il monte jusqu'en haut de sa colonne. Bas pour redescendre. "
                      "Une fois en haut, il y reste."],
        ["Leurre", "Un ascenseur qui ne mène nulle part, ou vers une corniche qui s'effondre."],
        ["Corniche qui s'effondre", "Cède dès qu'on pose le pied dessus (tour 1)."],
        ["Porte bonus", "Une porte à part : Haut + B devant elle donne +1000 points et vous téléporte "
                        "plus haut dans la tour. Une par tour."],
    ], [4.2 * cm, W - 2 * M - 4.2 * cm]))

    s.append(Paragraph("Les ennemis", ST["h2"]))
    s.append(table([
        ["Ennemi", "Comportement", "Que faire"],
        ["Boule", "Roule d'un bout à l'autre de son étage.", "Insensible au tir : sautez-la."],
        ["Rebondisseur", "Sautille sur place, puis bondit vers vous quand vous approchez (≈ 4 cases).",
         "Trois tirs le détruisent (+100 points)."],
        ["Monte-et-descend", "Monte et descend sur sa colonne.", "Passez quand il est en haut."],
        ["Volants", "Apparaissent d'eux-mêmes dans les tours 1 à 4 et tournent autour de la tour.",
         "Tirez, ou ne traînez pas."],
    ], [3.4 * cm, 7 * cm, W - 2 * M - 10.4 * cm]))

    s.append(PageBreak())
    s.append(Paragraph("Les huit tours", ST["h1"]))
    P("Chaque tour a son idée. Les tours 5 à 8 n'ont pas de volants : rien que le parcours et ses gardiens.")
    cells, row = [], []
    for k, t in enumerate(TOWERS):
        shot = img(BUILD / f"ecran{k + 1}.png", width=4.1 * cm)
        txt = [Paragraph(f"TOUR {k + 1} · TEMPS {t['temps']}", ST["kicker"]),
               Paragraph(f"<b>{t['nom']}</b>", ST["h3"]),
               Paragraph(t["idee"].split(". ")[0].rstrip(".") + ".", ST["small"])]
        row.append(Table([[shot, txt]], colWidths=[4.3 * cm, 4.2 * cm],
                         style=[("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
        if len(row) == 2:
            cells.append(row)
            row = []
    grid = Table(cells, colWidths=[(W - 2 * M) / 2] * 2)
    grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    s.append(grid)
    s.append(Paragraph("Le temps est celui du sablier de la tour, en unités du jeu (un peu plus d'une seconde "
                       "chacune).", ST["small"]))

    s.append(PageBreak())
    s.append(Paragraph("Conseils", ST["h2"]))
    for tip in [
        "Regardez avant de sauter : la tour tourne, le bon chemin est souvent de l'autre côté.",
        "Dans les tours à ascenseurs, si l'ascenseur proche ne mène nulle part, c'est un leurre : redescendez (Bas).",
        "Face aux rebondisseurs, avancez case par case : un seul se réveille à la fois.",
        "Pour les vides, décollez tard ; pour les piliers, décollez tôt.",
        "Cherchez la porte bonus de chaque tour : 1000 points et un raccourci.",
    ]:
        s.append(Paragraph("• " + tip, ST["body"]))

    s.append(Paragraph("Crédits", ST["h2"]))
    P("<b>Castelian</b> (NES, 1991) : © Rollogame Ltd et The Sales Curve Ltd, sous licence Hewson Consultants. "
      "Programmation Duncan Meech, graphismes Mark Jones, musique David Whittaker, production Howard Rosen.")
    P("<b>Castelian+</b> : nouvelles tours, écran titre « PLUS », patch, outils et documentation. "
      "Projet de fan non officiel, sans lien avec les ayants droit de Castelian.")
    s.append(Paragraph("Castelian+ ne contient aucune partie du jeu d'origine : le patch ne fonctionne qu'avec "
                       "une copie que vous possédez. Ne partagez jamais la ROM, patchée ou non.", ST["small"]))
    s.append(Spacer(1, 10))
    fin = img(BUILD / "fin.png", width=7 * cm)
    fin.hAlign = "CENTER"
    s.append(fin)
    doc.build(s)


# ---------------------------------------------------------------- soluce

def soluce(out):
    doc = Doc(out, "Castelian+ — Soluce", "Soluce")
    s = []
    cover(s, "La soluce", "Le chemin complet des huit tours, avec plans, pièges et portes bonus",
          "À garder sous le coude... ou à ne lire qu'en cas de besoin.")

    s.append(Paragraph("Comment lire les plans", ST["h1"]))
    P = lambda t: s.append(Paragraph(t, ST["body"]))
    P("Chaque plan montre une tour <b>déroulée</b> : les 16 colonnes font le tour complet, et le bord droit "
      "touche le bord gauche. La colonne 0 est celle du départ ; les lignes sont numérotées depuis le bas.")
    P("Une <b>case</b> est une colonne : « 3 cases à droite » veut dire trois pas de la grenouille vers la droite. "
      "Les étapes numérotées du plan correspondent à celles du texte : chaque numéro marque l'endroit où mène "
      "l'étape.")
    leg = img(BUILD / "legende.png", width=W - 2 * M)
    s.append(Spacer(1, 4))
    s.append(leg)
    s.append(Spacer(1, 6))
    s.append(Paragraph("Rappels", ST["h2"]))
    for tip in [
        "Sauter : A + direction. Tirer : A seul. Porte, ascenseur, sortie : Haut. Porte bonus : Haut + B.",
        "Vides : décollez tard, sur la fin de la case. Piliers : décollez tôt, en arrivant contre eux.",
        "Une porte fait ressortir de l'autre côté de la tour (8 cases plus loin), à la même hauteur.",
        "Le passage secret de la porte bonus dépose plus haut : la case P du plan.",
    ]:
        s.append(Paragraph("• " + tip, ST["body"]))
    s.append(Spacer(1, 6))
    s.append(table([["Tour", "Nom", "Temps", "Difficulté principale"]] + [
        [str(k + 1), t["nom"], str(t["temps"]), t["dangers"].split(". ")[0].split(" : ")[0].rstrip(".") + "."]
        for k, t in enumerate(TOWERS)], [1.2 * cm, 4.6 * cm, 1.7 * cm, W - 2 * M - 7.5 * cm]))

    avail_h = H - 2 * M
    for k, t in enumerate(TOWERS):
        s.append(PageBreak())
        head = [Paragraph(f"TOUR {k + 1}", ST["kicker"]), Paragraph(t["nom"], ST["h1"]),
                Paragraph(t["idee"], ST["body"])]
        s += head
        plan_h = avail_h - 4.6 * cm
        plan = img(BUILD / f"plan{k + 1}.png", width=8.4 * cm, height=plan_h)
        right = []
        right.append(table([["Temps", str(t["temps"])], ["Dangers", t["dangers"]]],
                           [1.9 * cm, W - 2 * M - plan.drawWidth - 2.6 * cm], header=False))
        right.append(Spacer(1, 6))
        right.append(Paragraph("Le parcours", ST["h3"]))
        steps = []
        for i, ((a, r), txt) in enumerate(t["etapes"], 1):
            steps.append([Paragraph(str(i), ST["num"]), Paragraph(txt, ST["step"])])
        st = Table(steps, colWidths=[0.62 * cm, W - 2 * M - plan.drawWidth - 1.3 * cm])
        st.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (0, -1), INK),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (1, 0), (1, -1), 7), ("LEFTPADDING", (0, 0), (0, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, -1), 0),
            ("LINEBELOW", (0, 0), (-1, -1), 2.5, PAPER),
        ]))
        right.append(st)
        right.append(Spacer(1, 8))
        right.append(box("Porte bonus", t["bonus"], TEAL))
        right.append(Spacer(1, 6))
        right.append(box("Attention", t["pieges"], RED))
        shot = BUILD / f"ecran{k + 1}.png"
        if shot.exists():
            right.append(Spacer(1, 8))
            right.append(img(shot, width=5.2 * cm))
        layout = Table([[plan, right]], colWidths=[plan.drawWidth + 0.6 * cm, None])
        layout.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                    ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
        s.append(layout)
    doc.build(s)


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else HERE.parent / "docs")
    out.mkdir(parents=True, exist_ok=True)
    notice(out / "Castelian_Plus_Notice.pdf")
    soluce(out / "Castelian_Plus_Soluce.pdf")
    print("PDF écrits dans", out)
