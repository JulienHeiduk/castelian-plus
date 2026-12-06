"""Contenu de la soluce : pour chaque tour, le parcours en étapes (avec un repère sur le plan),
le bonus, les pièges et les conseils. Les positions sont (angle, ligne) comme dans les fichiers tourN.txt :
l'angle 0 est la colonne de départ, la ligne 1 le sol.
"""

TOWERS = [
    {
        "nom": "La Cage d'ascenseurs",
        "idee": "Cinq paliers, deux salles par palier : une devant, une derrière, reliées par des portes. "
                "À chaque palier, deux ascenseurs : un seul mène au palier suivant.",
        "temps": 90,
        "dangers": "4 ennemis qui montent et descendent, et les volants du jeu (à abattre au tir).",
        "etapes": [
            ((14, 3), "2 cases à gauche : l'ascenseur. Montez (Haut)."),
            ((1, 10), "3 cases à droite : la porte. Haut pour passer de l'autre côté."),
            ((6, 11), "3 cases à gauche : l'ascenseur. Montez."),
            ((8, 18), "2 cases à droite : la porte. Traversez."),
            ((2, 19), "2 cases à droite : l'ascenseur. Montez."),
            ((15, 26), "3 cases à gauche : la porte. Traversez."),
            ((10, 27), "3 cases à droite : l'ascenseur. Montez au dernier palier."),
            ((6, 34), "4 cases à gauche : la porte de sortie. Haut."),
        ],
        "bonus": "Au 2e palier (après la première porte), l'ascenseur juste à droite de l'arrivée est un leurre : "
                 "il monte sur une corniche où se trouve la porte bonus. Haut + B : +1000 points et téléportation "
                 "au 4e palier, à une case de l'ascenseur final.",
        "pieges": "Les autres leurres montent sur une corniche qui s'effondre sous vos pieds : chute garantie.",
    },
    {
        "nom": "L'Escalier gardé",
        "idee": "Une spirale qui tourne toujours vers la droite : sept étages de 9 cases reliés par des escaliers. "
                "Chaque étage est gardé par une ou deux boules qui roulent.",
        "temps": 150,
        "dangers": "Les boules sont insensibles au tir : il faut les sauter (A + Droite).",
        "etapes": [
            ((15, 9), "Rez-de-chaussée : vers la droite jusqu'à l'escalier, montez."),
            ((14, 16), "Étage 1 : une boule. Sautez-la quand elle vient vers vous, puis l'escalier."),
            ((13, 23), "Étage 2 : deux boules (porte bonus au bout). Sautez-les une par une."),
            ((12, 30), "Étage 3 : une boule."),
            ((11, 37), "Étage 4 : deux boules."),
            ((10, 44), "Étage 5 : deux boules."),
            ((1, 44), "Étage 6 : une boule devant la sortie. Haut devant la porte."),
        ],
        "bonus": "Au bout de l'étage 2, juste avant l'escalier : la porte bonus. Haut + B : +1000 points et "
                 "téléportation au début de l'étage 4.",
        "pieges": "Les boules rebondissent aux bouts des étages et contre les marches : attendez qu'elle "
                  "s'éloigne avant de quitter l'escalier.",
    },
    {
        "nom": "Le Labyrinthe des portes",
        "idee": "Chaque étage a deux salles de 4 cases, une devant et une derrière, séparées par des vides "
                "trop larges pour sauter. Une porte relie les deux salles ; un escalier part du bout droit "
                "d'une salle vers l'étage du dessus. Dans chaque salle, un seul chemin mène plus haut.",
        "temps": 120,
        "dangers": "Aucun ennemi : le piège, ce sont les impasses. Une chute ramène dans la salle du dessous.",
        "etapes": [
            ((2, 2), "Rez-de-chaussée : 2 cases à droite, montez l'escalier."),
            ((11, 9), "Étage 1 : prenez la porte (2 cases à droite), pas l'escalier (impasse)."),
            ((4, 9), "De l'autre côté : 1 case à droite, montez l'escalier."),
            ((14, 16), "Étage 2 : pas de porte ici ; 3 cases à droite, l'escalier."),
            ((6, 23), "Étage 3 : la porte, 1 case à droite (l'escalier mène à une impasse)."),
            ((0, 23), "De l'autre côté : 2 cases à droite, l'escalier."),
            ((10, 30), "Étage 4 : 3 cases à droite, l'escalier."),
            ((2, 37), "Étage 5 : la porte, 1 case à droite."),
            ((12, 37), "De l'autre côté : 2 cases à droite, la sortie."),
        ],
        "bonus": "L'escalier de l'étage 1 mène à une salle sans issue... qui cache la porte bonus "
                 "(1 case à droite de l'arrivée). Haut + B : +1000 points et téléportation à l'étage 4.",
        "pieges": "Deux escaliers mènent à des impasses (étages 1 et 3) : il faut redescendre.",
    },
    {
        "nom": "La Horde",
        "idee": "Une spirale d'étages de 12 cases couverts de rebondisseurs : 17 en tout. Ce sont les seuls "
                "ennemis qu'on peut détruire.",
        "temps": 160,
        "dangers": "Un rebondisseur sautille sur place, puis bondit sur vous quand vous arrivez à environ "
                   "4 cases sur son étage. Trois tirs (A) le détruisent : +100 points.",
        "etapes": [
            ((2, 9), "Rez-de-chaussée : un pas à droite (la grenouille démarre tournée à gauche), "
                     "tirez trois fois sur le rebondisseur, montez."),
            ((4, 16), "Étage 1 : trois rebondisseurs. Arrêtez-vous à 3 cases de chacun et tirez."),
            ((6, 23), "Étage 2 : deux rebondisseurs, porte bonus au bout."),
            ((8, 30), "Étage 3 : trois rebondisseurs."),
            ((10, 37), "Étage 4 : trois rebondisseurs (arrivée du passage secret)."),
            ((12, 44), "Étage 5 : trois rebondisseurs."),
            ((7, 44), "Étage 6 : deux rebondisseurs, puis la sortie au bout."),
        ],
        "bonus": "Au bout de l'étage 2 : la porte bonus. Haut + B : +1000 points et téléportation à l'étage 4.",
        "pieges": "Ne foncez pas : deux rebondisseurs réveillés à la fois, c'est une vie perdue. "
                  "Un seul se réveille si vous avancez case par case.",
    },
    {
        "nom": "Le Grand Saut",
        "idee": "Aucun ennemi, rien que des plateformes séparées par des vides d'une case : 35 sauts "
                "le long d'une hélice. Quelques petits escaliers se montent en marchant.",
        "temps": 150,
        "dangers": "Le timing : il faut décoller tard, sur la seconde moitié de la dernière case. "
                   "Un saut raté fait retomber sur le tour d'hélice du dessous.",
        "etapes": [
            ((3, 3), "Les marches : plateformes de 1 ou 2 cases, chaque saut monte d'une marche."),
            ((6, 10), "Les pierres : six cases isolées à enchaîner."),
            ((2, 16), "Le palier : on souffle, puis deux marches à pied."),
            ((9, 19), "Les ricochets : deux sauts restent à la même hauteur."),
            ((9, 26), "Le faux pas : un saut redescend d'une marche, ne vous laissez pas surprendre."),
            ((6, 31), "Le palier haut : la porte bonus est au milieu."),
            ((13, 34), "La flèche : huit cases isolées d'affilée."),
            ((15, 42), "Le sommet : la sortie."),
        ],
        "bonus": "Sur le palier haut, la porte du milieu. Haut + B : +1000 points et téléportation sur la "
                 "4e pierre de la flèche.",
        "pieges": "Deux vides d'un coup ne se sautent pas ; ici tous les vides font une case.",
    },
    {
        "nom": "Les Blocs",
        "idee": "La spirale de la Horde, sans ennemi, mais chaque étage est barré de piliers de deux cases "
                "de haut : 15 en tout, dont deux piliers larges.",
        "temps": 160,
        "dangers": "Sautez tôt, en arrivant contre le pilier : on atterrit dessus puis on redescend. "
                   "Si vous poussez contre le mur, la grenouille rebondit et le saut rate : lâchez la "
                   "manette, puis sautez depuis l'arrêt.",
        "etapes": [
            ((2, 9), "Rez-de-chaussée : un pilier."),
            ((4, 16), "Étage 1 : deux piliers."),
            ((6, 23), "Étage 2 : un pilier large, porte bonus au bout."),
            ((8, 30), "Étage 3 : trois piliers, dont deux à une case l'un de l'autre (enchaînez)."),
            ((10, 37), "Étage 4 : trois piliers (arrivée du passage secret)."),
            ((12, 44), "Étage 5 : un pilier large puis deux piliers."),
            ((6, 44), "Étage 6 : deux piliers, puis la sortie."),
        ],
        "bonus": "Au bout de l'étage 2 : la porte bonus. Haut + B : +1000 points et téléportation à l'étage 4.",
        "pieges": "Un pilier de trois de haut ne se franchit pas ; il n'y en a aucun ici.",
    },
    {
        "nom": "Le Puits",
        "idee": "Huit anneaux de sol complet, l'un au-dessus de l'autre : on ne peut jamais tomber. "
                "Sur chaque anneau, deux ascenseurs : le bon traverse le plafond, le leurre ne monte que "
                "de trois lignes (Bas pour redescendre). Le bon est souvent de l'autre côté de la tour.",
        "temps": 180,
        "dangers": "Deux boules qui roulent (anneaux 3 et 5) et quelques piliers (anneaux 2, 4 et 6).",
        "etapes": [
            ((8, 3), "Anneau 0 : le bon ascenseur est à 8 cases (de l'autre côté). Le leurre est à 4 cases à droite."),
            ((2, 11), "Anneau 1 : 6 cases à gauche (ou 10 à droite). Le leurre est à 4 cases à gauche."),
            ((11, 19), "Anneau 2 : 9 cases à droite, deux piliers en chemin (ou 7 à gauche)."),
            ((5, 27), "Anneau 3 : 6 cases à gauche (ou 10 à droite, avec une boule)."),
            ((14, 35), "Anneau 4 : 9 cases à droite, un pilier en chemin (ou 7 à gauche)."),
            ((7, 43), "Anneau 5 : 9 cases à droite, une boule (ou 7 à gauche)."),
            ((1, 51), "Anneau 6 : 6 cases à gauche (ou 10 à droite, deux piliers)."),
            ((6, 58), "Anneau 7 : 5 cases à droite, la sortie."),
        ],
        "bonus": "Anneau 3 : le leurre à 3 cases à gauche de l'arrivée. Montez (une petite pression sur Haut), "
                 "puis Haut + B devant la porte : +1000 points et téléportation sur l'anneau 6.",
        "pieges": "Si vous gardez Haut appuyé en haut de ce leurre, vous traversez la porte et retombez sur "
                  "l'anneau, sans dommage.",
    },
    {
        "nom": "Le Grand Final",
        "idee": "Un étage par mécanique de Castelian+ : ascenseurs, boules, rebondisseurs, vides, piliers, "
                "porte, puis un sommet qui mélange tout.",
        "temps": 200,
        "dangers": "Tout ce qui précède. Un ennemi qui vous touche vous renvoie au pied de la tour (vie perdue).",
        "etapes": [
            ((8, 3), "Anneau 0 : l'ascenseur à 8 cases (le leurre est à 4 cases à droite)."),
            ((2, 11), "Anneau 1 : l'ascenseur à 6 cases à gauche (le leurre à 4 cases à droite cache le bonus)."),
            ((13, 25), "Anneau 2 : 4 cases à droite, montez l'escalier."),
            ((15, 32), "Étage 1, les boules : sautez-les."),
            ((1, 39), "Étage 2, la horde : trois rebondisseurs à abattre."),
            ((3, 46), "Étage 3, les vides : trois vides d'une case."),
            ((5, 53), "Étage 4, les piliers : trois piliers dont un large."),
            ((7, 53), "Étage 5, la porte : le chemin s'arrête, prenez la porte (2 cases à droite)."),
            ((7, 60), "De l'autre côté : 1 case à droite, l'escalier."),
            ((2, 60), "Le sommet : un vide, un pilier, un rebondisseur, puis la sortie."),
        ],
        "bonus": "Anneau 1 : le leurre à 4 cases à droite de l'arrivée. Petite pression sur Haut, puis Haut + B : "
                 "+1000 points et téléportation au début de l'étage des piliers.",
        "pieges": "Sur l'étage de la porte, le vide de trois cases ne se saute pas : c'est la porte ou la chute.",
    },
]
