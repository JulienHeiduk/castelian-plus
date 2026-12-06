# Castelian+

**Eight new towers for *Castelian* (NES, 1991).** A fan-made romhack: same game, same controls, same
graphics, but every tower is new and built around its own idea.

Castelian+ is distributed as an IPS patch: bring your own copy of the game. The Notice, the Walkthrough and
the reverse-engineering notes are in French.

![Castelian+ title screen](docs/images/titre.png)

![The eight towers](docs/images/tours.png)

## The eight towers

| # | Tower | The idea |
|---|-------|----------|
| 1 | The Lift Cage (*La Cage d'ascenseurs*) | Two rooms per floor, linked by doors; only every other lift leads higher. |
| 2 | The Guarded Stairway (*L'Escalier gardé*) | A spiral of stairs guarded by rolling balls you must jump over. |
| 3 | The Maze of Doors (*Le Labyrinthe des portes*) | Rooms separated by gaps; doors and stairs, some of them leading to dead ends. |
| 4 | The Horde (*La Horde*) | 17 bouncers to shoot down, three shots each. |
| 5 | The Great Leap (*Le Grand Saut*) | No enemies: 35 jumps over one-tile gaps. |
| 6 | The Blocks (*Les Blocs*) | Paths barred by pillars that you clear with a jump. |
| 7 | The Well (*Le Puits*) | Eight rings linked by lifts; the right one is often on the other side of the tower. |
| 8 | The Grand Finale (*Le Grand Final*) | One floor per mechanic: lifts, balls, bouncers, gaps, pillars, door. |

Every tower has its bonus door (Up + B: +1000 points and a secret passage).

## Playing

1. **Get your own copy** of *Castelian (Europe)* as a `.nes` file (ideally by dumping your cartridge). This
   repository does not contain the game. Expected ROM:

   | | |
   |---|---|
   | Size | 131,088 bytes (16-byte header + 128 KB of program, mapper 2) |
   | CRC32 without header | `CF7CA9BD` |
   | SHA-1 without header | `85abcffdc088e1a7b9af2c7eed0a75d72bb26cb4` |

2. **Apply the patch** [`patch/castelian_plus.ips`](patch/castelian_plus.ips) with
   [Floating IPS](https://github.com/Alcaro/Flips), Lunar IPS or
   [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) (in the browser). The patch does not touch
   the header, so it also applies to copies whose header differs.

3. **Play** in a NES emulator (Mesen, FCEUX, Nestopia...), preferably in PAL mode since this is the European
   version. The title screen shows "PLUS". On real hardware, a flash cartridge can run the patched ROM.

Expected result: CRC32 without header `660DA559`.

## Documentation

- [Notice](docs/Castelian_Plus_Notice.pdf) (French): installation, controls, rules, tower elements, enemies.
- [Walkthrough](docs/Castelian_Plus_Soluce.pdf) (French): the full route through all eight towers, with
  annotated maps.
- [Reverse-engineering notes](docs/NOTES.md) (French): tower format, game tables, playability measurements.

## Repository contents

```
patch/castelian_plus.ips   the patch to apply
towers/tour1..8.txt        the 8 towers, as text (the source of the patch)
src/
  castelian_towers.py      the tool: extract, check and rebuild towers, write the patch
  cage.py ... finale.py    one generator per tower (towers 1 to 8), each writes towers/tourN.txt
  test_tours.py            tests: each tower played end to end by an autopilot
  autopilot.py, bench.py, emu.py   autopilot, test bench, emulation helpers
  dis6502.py, nes_inspect.py       6502 disassembler and ROM inspection
docs/
  Castelian_Plus_Notice.pdf, Castelian_Plus_Soluce.pdf, NOTES.md
  src/                     scripts that build the maps, screenshots and PDFs
  images/
rom/                       put your ROM here (castelian.nes); ignored by git
```

## Rebuilding the patch

Requires Python 3.10 or later.

```bash
pip install -r requirements.txt
cp "path/to/Castelian (Europe).nes" rom/castelian.nes
make patch        # towers/*.txt -> build/castelian_plus.nes and patch/castelian_plus.ips
make check        # check the 8 towers without writing anything
make towers       # regenerate towers/*.txt from the src/*.py generators
make test         # play each tower with the autopilot (cynes emulator, a few minutes)
make docs         # screenshots, annotated maps, Notice and Walkthrough PDFs
```

Without `make`, the main command is:

```bash
python src/castelian_towers.py build rom/castelian.nes towers build/castelian_plus.nes \
       --ips patch/castelian_plus.ips --titre PLUS
```

## Creating or editing a tower

A tower is a text file: a few parameters, then the grid (16 columns = one full turn around the tower, top of
the file = top of the tower). The parameter keywords are in French. Excerpt from `towers/tour2.txt`:

```
@temps 150          time limit
@sortie 1 44        exit door: angle, row
@bonus 5 16         bonus door (Up + B)
@limite 51          upper limit (exit + 7)
@passage 12 30      where the secret passage leads
@volants non        (optional) disables the game's flying enemies in this tower
@ascenseur 14 2     a lift: angle, row of the foot of its column
```

Main grid codes: `81` floor, `83` door, `80` lift column, `FF` block (under an `81`), `91` crumbling floor,
`B1` slippery floor, `10`/`60` balls, `30` bouncer, `40`/`50` up-and-down enemy. All the measured rules
(4 tiles of headroom above a floor, jumps over a single-tile gap only, pillars 2 tiles high, lifts...) are in
[docs/NOTES.md](docs/NOTES.md).

Then run `make check` and `make patch`. The tool rejects an inconsistent tower (an exit that is not a door,
a lift without a column, too many entries in a list...).

## How it works

The original game's towers are 16 × 256-byte grids stored in banks 0 to 2 of the ROM; their parameters (time,
exit, bonus door, lift lists...) live in tables in bank 5. The patch replaces this data, writes "PLUS" on the
title screen and adds a small routine in the fixed bank to disable flying enemies in towers 5 to 8. Details are
in [docs/NOTES.md](docs/NOTES.md).

## Legal

*Castelian* © 1991 Rollogame Ltd and The Sales Curve Ltd, licensed by Hewson Consultants. Castelian+ is a free,
unofficial fan project with no connection to the rights holders. This repository contains no ROM and will not
distribute one: the patch only works with a copy you own. Do not share ROMs, patched or not.

## License

The Castelian+ code, towers and documentation are released under the MIT license (see [LICENSE](LICENSE)).
This license does not cover the game *Castelian* itself.
