# Castelian+

**Huit nouvelles tours pour *Castelian* (NES, 1991).** Un romhack de fan : même jeu, mêmes commandes,
mêmes graphismes, mais chaque tour est neuve et repose sur sa propre idée.

*Eight brand-new towers for the NES game Castelian (1991). Fan-made romhack distributed as an IPS patch:
bring your own copy of the game. Documentation is in French.*

![Écran titre de Castelian+](docs/images/titre.png)

![Les huit tours](docs/images/tours.png)

## Les huit tours

| # | Tour | L'idée |
|---|------|--------|
| 1 | La Cage d'ascenseurs | Deux salles par palier, reliées par des portes ; un seul ascenseur sur deux mène plus haut. |
| 2 | L'Escalier gardé | Une spirale d'escaliers gardée par des boules qui roulent, à sauter. |
| 3 | Le Labyrinthe des portes | Des salles séparées par des vides ; portes et escaliers, dont certains mènent à des impasses. |
| 4 | La Horde | 17 rebondisseurs à abattre au tir, trois tirs chacun. |
| 5 | Le Grand Saut | Aucun ennemi : 35 sauts au-dessus de vides d'une case. |
| 6 | Les Blocs | Des chemins barrés de piliers à franchir d'un saut. |
| 7 | Le Puits | Huit anneaux reliés par des ascenseurs ; le bon est souvent de l'autre côté de la tour. |
| 8 | Le Grand Final | Un étage par mécanique : ascenseurs, boules, rebondisseurs, vides, piliers, porte. |

Chaque tour a sa porte bonus (Haut + B : +1000 points et un passage secret).

## Jouer

1. **Procurez-vous votre propre copie** de *Castelian (Europe)* au format `.nes` (idéalement en copiant
   votre cartouche). Ce dépôt ne contient pas le jeu. ROM attendue :

   | | |
   |---|---|
   | Taille | 131 088 octets (en-tête de 16 octets + 128 Ko de programme, mapper 2) |
   | CRC32 sans l'en-tête | `CF7CA9BD` |
   | SHA-1 sans l'en-tête | `85abcffdc088e1a7b9af2c7eed0a75d72bb26cb4` |

2. **Appliquez le patch** [`patch/castelian_plus.ips`](patch/castelian_plus.ips) avec
   [Floating IPS](https://github.com/Alcaro/Flips), Lunar IPS ou
   [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) (dans le navigateur). Le patch ne touche pas
   l'en-tête : il s'applique aussi aux copies dont l'en-tête diffère.

3. **Jouez** dans un émulateur NES (Mesen, FCEUX, Nestopia...), en PAL de préférence : c'est une version
   européenne. L'écran titre affiche « PLUS ». Sur une vraie console, une cartouche flashable lit la ROM patchée.

Résultat attendu : CRC32 sans l'en-tête `660DA559`.

## Documentation

- [Notice](docs/Castelian_Plus_Notice.pdf) : installation, commandes, règles, éléments des tours, ennemis.
- [Soluce](docs/Castelian_Plus_Soluce.pdf) : le chemin complet des huit tours, avec plans annotés.
- [Notes de rétro-ingénierie](docs/NOTES.md) : format des tours, tables du jeu, mesures de jouabilité.

## Contenu du dépôt

```
patch/castelian_plus.ips   le patch à appliquer
towers/tour1..8.txt        les 8 tours, au format texte (la source du patch)
src/
  castelian_towers.py      l'outil : extraire, vérifier, reconstruire les tours, écrire le patch
  cage.py ... finale.py    un générateur par tour (tour 1 à 8), qui écrit towers/tourN.txt
  test_tours.py            tests : chaque tour jouée de bout en bout par un pilote automatique
  autopilot.py, bench.py, emu.py   pilote automatique, banc d'essai, outils d'émulation
  dis6502.py, nes_inspect.py       désassembleur 6502 et inspection de ROM
docs/
  Castelian_Plus_Notice.pdf, Castelian_Plus_Soluce.pdf, NOTES.md
  src/                     scripts qui fabriquent les plans, les captures et les PDF
  images/
rom/                       placez ici votre ROM (castelian.nes) ; ignoré par git
```

## Reconstruire le patch

Il faut Python 3.10 ou plus.

```bash
pip install -r requirements.txt
cp "chemin/vers/Castelian (Europe).nes" rom/castelian.nes
make patch        # towers/*.txt -> build/castelian_plus.nes et patch/castelian_plus.ips
make check        # vérifie les 8 tours sans rien écrire
make towers       # régénère towers/*.txt depuis les générateurs src/*.py
make test         # joue chaque tour avec le pilote automatique (émulateur cynes, quelques minutes)
make docs         # captures, plans annotés, notice et soluce PDF
```

Sans `make`, la commande principale est :

```bash
python src/castelian_towers.py build rom/castelian.nes towers build/castelian_plus.nes \
       --ips patch/castelian_plus.ips --titre PLUS
```

## Créer ou modifier une tour

Une tour est un fichier texte : quelques paramètres, puis la grille (16 colonnes = un tour complet de la tour,
le haut du fichier = le haut de la tour). Extrait de `towers/tour2.txt` :

```
@temps 150          temps limite
@sortie 1 44        porte de sortie : angle, ligne
@bonus 5 16         porte bonus (Haut + B)
@limite 51          limite haute (sortie + 7)
@passage 12 30      où mène le passage secret
@volants non        (optionnel) coupe les ennemis volants du jeu dans cette tour
@ascenseur 14 2     un ascenseur : angle, ligne du pied de sa colonne
```

Principaux codes de la grille : `81` sol, `83` porte, `80` colonne d'ascenseur, `FF` bloc (sous un `81`),
`91` sol qui s'effondre, `B1` sol glissant, `10`/`60` boules, `30` rebondisseur, `40`/`50` monte-et-descend.
Toutes les règles mesurées (hauteur libre de 4 cases au-dessus d'un sol, saut d'une seule case de vide,
piliers de 2 de haut, ascenseurs...) sont dans [docs/NOTES.md](docs/NOTES.md).

Puis `make check` et `make patch`. L'outil refuse une tour incohérente (sortie qui n'est pas une porte,
ascenseur sans colonne, trop d'entrées dans une liste...).

## Comment ça marche

Les tours du jeu d'origine sont des grilles de 16 × 256 octets rangées dans les banks 0 à 2 de la ROM ;
leurs paramètres (temps, sortie, porte bonus, listes d'ascenseurs...) sont dans des tables de la bank 5.
Le patch remplace ces données, écrit « PLUS » dans l'écran titre et ajoute une petite routine en bank fixe
pour couper les ennemis volants dans les tours 5 à 8. Le détail est dans [docs/NOTES.md](docs/NOTES.md).

## Mentions légales

*Castelian* © 1991 Rollogame Ltd et The Sales Curve Ltd, sous licence Hewson Consultants. Castelian+ est un
projet de fan, gratuit et non officiel, sans lien avec les ayants droit. Ce dépôt ne contient aucune ROM et
n'en distribuera pas : le patch ne fonctionne qu'avec une copie que vous possédez. Ne partagez pas de ROM,
patchée ou non.

## Licence

Le code, les tours et la documentation de Castelian+ sont sous licence MIT (voir [LICENSE](LICENSE)).
Cette licence ne couvre pas le jeu *Castelian* lui-même.
