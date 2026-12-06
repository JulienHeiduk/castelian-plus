# Castelian (NES, Europe) — notes de rétro-ingénierie

ROM : CRC32 PRG+CHR `CF7CA9BD`, NES 2.0, mapper 2 (UxROM, sous-mapper 2 = bus conflicts),
128 Ko PRG (8 banks de 16 Ko), CHR-RAM, mirroring vertical.

## Banks
| Bank | Contenu |
|---|---|
| 0, 1, 2 | Cartes des tours ($8000-$AFFF) + graphismes ($B000-$BFFF, bank 2 aussi $A000) |
| 3, 4 | Code du jeu (actives pendant la partie) |
| 5 | Code + tables des paramètres des tours ($A282-$A2FB) |
| 6 | Code + 7 blocs de 1 408 octets (11×128 métatiles) en $A90C… — pas utilisés pendant les tours |
| 7 (fixe, $C000) | Noyau : RESET $C154, bank switch $C00B, lecture lointaine $C0F7, manette $CD78 |

## Routines utiles (bank fixe)
- `$C00B` changer de bank (A = bank, mémorisée en `$02`).
- `$C0F7` lire 1 octet dans une autre bank (X = bank, pointeur `$52/$53`).
- `$CD78` lecture manette → `$22` (A=$80, B=$40, Select=$20, Start=$10, Haut=$08, Bas=$04, Gauche=$02, Droite=$01).
- `$E7C5` position du joueur → pointeur carte `$18/$19` : angle = `$B0 >> 3`, ligne = (`$B3:$B2`) >> 2.
- `$EC70` logique des portes : sortie (`$019E/$019D`) → fin de tour ; bonus (`$01F9/$01F8`) + B → +1000 points.
- NMI `$C008` = `JMP ($0000)` ; en partie le gestionnaire est `$C955`.

## Format d'une tour
- 16 angles × 256 lignes ; adresse = `($BB + angle) << 8 | ligne` dans la bank de la tour ; ligne 0 en bas.
- Décalage fichier = 16 + bank×16384 + (page − $80 + angle)×256 + ligne.
- Le joueur démarre à l'angle 0, ligne 2. À l'écran : angles 11-15 à gauche, 1-5 à droite.

| Tour | Bank | Adresse | Hauteur | Temps | Sortie (angle, ligne) | Bonus |
|---|---|---|---|---|---|---|
| 1 | 0 | $8000 | 65 | 100 | 4, 43 | 9, 20 |
| 2 | 0 | $9000 | 88 | 120 | 5, 67 | 10, 22 |
| 3 | 0 | $A000 | 72 | 140 | 4, 45 | 4, 2 |
| 4 | 1 | $8000 | 82 | 160 | 9, 62 | 15, 35 |
| 5 | 1 | $9000 | 114 | 180 | 10, 92 | 3, 14 |
| 6 | 1 | $A000 | 93 | 200 | 2, 60 | 14, 28 |
| 7 | 2 | $8000 | 124 | 220 | 1, 76 | 1, 98 |
| 8 | 2 | $9000 | 115 | 240 | 10, 92 | 11, 16 |

## Codes
Bit 7 = bloc ; 2 bits bas = type (0 trajet d'ascenseur, 1 sol, 3 porte) ; bits 4-6 = variante.

| Code | Effet | Statut |
|---|---|---|
| `81` | plateforme | testé en émulation |
| `91` | plateforme qui s'effondre sous le joueur | testé |
| `B1` | plateforme glissante, entraîne vers la droite | testé |
| `80` | trajet d'ascenseur (invisible) ; Haut/Bas pour monter/descendre | testé |
| `83` | porte : Haut = traverser, ressort à l'angle +8 | testé |
| `E3` | porte, dessin de fenêtre | testé |
| `FF` | bloc de mur : dans le jeu d'origine toujours sous une `81` (piliers). Seul, il bloque la grenouille (à éviter) | testé |
| `82`, `C0` | invisibles, non solides, pas des portes | rôle inconnu |
| `10`–`70` (bit 7 à 0) | ennemis (10 boule roulante, 40 volant vertical…) | en partie |

Les portes vont par paires à +8 angles (422 cases sur 461) ; exceptions : sortie et quelques portes isolées.

## Paramètres (bank 5, index = tour 0..7)
| Table | Variable | Rôle | Statut |
|---|---|---|---|
| `$A282` (3 o/tour) | `$41-$43` | temps limite, un chiffre par octet | testé (050) |
| `$A2A3` | `$0172` | bank des données | lu |
| `$A2AB` | `$BB` | page de base | lu |
| `$A2E3` / `$A2EB` | `$019E` / `$019D` | porte de sortie : angle / ligne | testé |
| `$A2F3` / `$A2FB` | `$01F9` / `$01F8` | porte bonus (Haut+B) : angle / ligne | testé (+1000 et téléportation) |
| `$A2DB` | `$DF` | limite haute, toujours sortie + 6/7 | règle observée, effet exact non testé |
| `$A29A` | `$54` | ? (04 01 06 03 05 08 0A 0B) | inconnu |
| `$A31B` + pointeurs `$A323` | `$7A,X` / `$6B,X` | **liste des ascenseurs** (ligne du pied, angle), 15 max | testé |
| `$A3C5` + pointeurs `$A3CD` | `$8D,X` / `$99,X` | **liste 1** : toutes les `91` (+ des `C0`) | observé |
| `$A451` + pointeurs `$A459` | `$C9,X` / `$C2,X` | **liste 2** : toutes les `82` (+ des `C0`) | observé |
| `$ECF2` / `$ECFA` / `$ED02` (bank fixe) | `$01FD-$01FF` | **destination du passage secret** : angle×8+4, ligne×4 (lo/hi) | testé |

## Règles découvertes en construisant une tour
- Une colonne `80` ne fait rien seule : l'ascenseur doit être déclaré dans la liste des ascenseurs
  (ligne du pied de la colonne, angle). Il repose sur le pied et monte jusqu'au haut de la colonne.
- Une `91` doit être dans la liste 1 ; une `82` dans la liste 2.
- Une liste 2 vide (taille `$FF`, pourtant prévue par le code) laisse l'écran noir : toujours au moins une entrée.
- Espace libre sûr en bank 5 : `$BFF0-$BFFF` (16 octets = une liste de 8 ascenseurs).
- Porte bonus : **Haut + B** devant elle → +1000 points et téléportation vers la destination du passage secret.
- Le chrono baisse d'environ 1 unité toutes les 1,4 s (PAL).

## Mesures de jouabilité (tour 2)
- Une `91` cède dès qu'on marche dessus : il faut la **sauter**. Une `91` hors `@liste91` s'effondre et
  réapparaît après une vie perdue comme une `91` listée (la liste sert sans doute à l'affichage).
- Saut (A + direction) : ~1,5 angle, +1 ligne au plus → on franchit une seule case.
- Escalier (+1 ligne par angle) : se monte en marchant.
- Touché par un ennemi : la grenouille tombe jusqu'en bas (vie perdue si rien ne l'arrête).
- Le jeu fait apparaître ses propres ennemis volants, en plus de ceux de la carte.
- Une tour peut n'avoir aucun ascenseur (l'outil écrit une entrée fictive).
- Entre deux tours : décompte, mini-jeu bonus, « Entering the … », puis la tour suivante.

## Mesures de jouabilité (tour 3)
- Porte : Haut → la tour tourne pendant ~120 frames, on ressort **exactement à +8 angles**, même hauteur
  (même dans une salle étroite entourée de vides). Attendre ~150 frames avant d'agir.
- Hauteur libre : il faut **4 cases vides** au-dessus d'un sol ou d'une marche (plafond à +4 : bloqué ; +5 : passe).
- Un vide de 2 cases ou plus ne se saute pas.

## Ennemis (mesurés en émulation)
| Code | Comportement | Tir | Drapeau `$0155` |
|---|---|---|---|
| `10`, `60` | boule, aller-retour sur son étage (rebondit aux bouts et contre les marches) | insensible : la sauter | 2 / 9 |
| `20` | boule qui rebondit en roulant | insensible | 1 |
| `30` | rebondit sur place ; si la grenouille arrive à ~4 angles **à sa hauteur**, bondit vers elle | **3 tirs** le détruisent (+100 pts) ; portée du tir ~4 angles | 1 |
| `40`, `50` | monte et descend sur sa colonne jusqu'au plafond (sans plafond : monte sans fin) | insensible | 8 |
| `70` | boule rapide | insensible | 9 |
- Emplacements d'objets : angle×8 en `$0125+i`, hauteur×4 en `$012B+i`/`$0131+i` (i = 0..5) ; l'un d'eux copie la grenouille ;
  un emplacement détruit garde ses dernières coordonnées.
- Chaque tour a aussi ses ennemis volants propres (tour 2 : petits oiseaux jaunes, drapeau 0), indépendants de la carte.
- Touché : la grenouille est projetée et tombe ; selon les cas elle s'arrête sur un étage ou va jusqu'à l'eau (vie perdue,
  retour au pied de la tour).

## Mesures de jouabilité (tour 4, La Horde)
- La grenouille démarre tournée vers la **gauche** : faire un pas à droite avant de tirer vers la droite.
- Un rebondisseur sur un autre étage (autre hauteur) ne réagit pas.

## Mesures de jouabilité (tour 5, Le Grand Saut)
- Saut (A + Droite) : franchit **un** vide d'une case, retombe ~1,5 angle plus loin ; atterrissage à la même hauteur,
  +1 ligne ou plus bas ; +2 : non. Décoller sur la **sous-position 5 à 7** de la dernière case.
- Sommet du saut +2,25 lignes : plafond à +5 au-dessus du décollage = saut à +1 raté ; +6 : passe.

## Mesures de jouabilité (tour 6, Les Blocs)
- Pilier de 2 de haut (`FF` + `81` dessus) : sauter en arrivant contre lui (moitié de la case d'avant -> pied du mur),
  on atterrit dessus puis on redescend. Pousser contre le mur fait rebondir la grenouille et le saut rate.
- `81` + `81` se comporte comme `FF` + `81`. Pilier de 3 de haut : infranchissable.

## Mesures de jouabilité (tour 7, Le Puits)
- Ascenseur : ~1 ligne toutes les 11 frames ; relâché en route, il finit sa course. En haut, Bas le fait redescendre.
- Une fois en haut, il y reste : impossible de le rappeler d'en bas, et sa colonne bloque le passage au pied.
  D'où le Puits en anneaux complets : aucune chute ne peut bloquer la partie.
- Une porte (`83`) posée au-dessus d'un ascenseur : Haut maintenu en haut de course fait traverser la porte (+8 angles).
- Des plateformes sur les angles voisins ne gênent pas la montée.
- L'outil relit une liste réduite à l'entrée fictive (4, 120) comme une liste vide.

## Mesures de jouabilité (tour 8, Le Grand Final)
- **Touché par un ennemi, la grenouille traverse tous les sols** jusqu'à l'eau : vie perdue, retour en bas,
  chrono remis à zéro et **ascenseurs remis en bas**. Une touche ne peut donc pas bloquer la partie ;
  seule une chute volontaire sous un ascenseur déjà pris le pourrait.
- Après la tour 8 : décompte (temps, technique, extras), « CONGRATULATIONS », puis l'écran titre.
- La ligne de lettres en bas de l'image titre (« UKS ... TUVFFFFWXY ») existe déjà dans la ROM d'origine.

## Ennemis volants du jeu (propres à chaque tour)
- Lancés en `$D5B0` quand le compte à rebours `$0164` passe sous 0 (`$FF` = jamais) : objet en état 7 (`$0150,X`),
  il fait le tour de la tour à la hauteur de la grenouille.
- `@volants non` : `$D5B0` devient `JSR $C6E1 / BEQ $D60B / NOP NOP` ; la routine en `$C6E1` lit le n° de tour
  (`$000A,Y`, Y = `$14`) et une table de 8 octets en `$C6F2` (0 = pas de volants). Coupés dans les tours 5 à 8.

## Écran titre
- Image + logo : tuiles copiées telles quelles depuis la bank 5, lignes 0-11 en `$8000`, lignes 12-23 en `$8DC0`
  (32 tuiles par ligne). Les lignes 0-2 sont vides (tuile `$00`) : c'est là qu'est écrit « PLUS » (ligne 2, col. 25).
- Crédits : 4 lignes dessinées en `$F8D3-$F924` (adresse PPU + pointeur de texte par ligne) ; la 3ᵉ est vide.
- Police (`$FC33`) : A-Z = tuiles `$C4-$DD`, 0-9 = `$DF-$E8`, `$FF` = ©, espace = tuile `$FF`. Pas de « + ».
- Noms des tours (« ENTERING THE … ») : bank 6 vers `$BCA6`, ASCII.
- Espaces libres : bank fixe `$FFC4-$FFF9` (54 o) et `$C6E1` (31 o, dont 25 utilisés par `@volants non`) ; bank 4 `$B88B` (1909 o) ; bank 6 `$BDDC` (548 o).

## Contrôles
Gauche/Droite = marcher (la tour tourne) ; A = tirer ; A + direction = sauter ; Haut = porte / monter en ascenseur ; Bas = descendre ; Haut + B devant la porte bonus = passage secret.

## Méthode
Désassemblage récursif → appels de `$C00B` → pointeurs `(zp),Y` échantillonnés en partie dans un
émulateur headless (cynes) → hypothèse → validation par patch + capture d'écran + entrées scriptées.
