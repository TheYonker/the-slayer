# The Slayer

A top-down pixel-art survival game. You're a knight trapped in a torch-lit dungeon while a horde of medieval monsters pours in. Start with your fists, find a sword and a shield, and survive as long as you can.

Runs in the browser: plain HTML5 canvas and JavaScript, no libraries.

## Play

Open `index.html` in a browser (Edge, Chrome or Firefox). Nothing to install.

On Windows you can also build a small launcher that opens the game in its own app window:

```
python build_app.py      # creates "The Slayer.exe"
```

## Controls

| Input | Action |
|---|---|
| W A S D | Move |
| Left click | Attack toward the cursor (hold to keep swinging) |
| Right click | Raise the shield (once you have it) |
| Esc / P | Pause |

## Rules

- You have 10 hearts. When they're gone, it's game over.
- Fists deal 10 damage. The **sword** appears somewhere in the arena at 0:20 and deals 20, with 2px more reach.
- The **shield** appears at 1:00. While raised it blocks attacks from the front, but you move at half speed.

| Monster | HP | Damage | Speed (tiles/s) | Spawns every | Arrives at |
|---|---|---|---|---|---|
| Blemmyes | 40 | 0.25 | 1 | 4 s | 0:00 |
| Behemoth | 80 | 0.5 | 1.25 | 6 s | 0:20 |
| Manticore | 160 | 1.0 | 1.5 | 12 s | 2:00 |
| Witch (ranged) | 80 | 1.5 | 1 | 15 s | 4:00 |

From 4:00 on, every spawn rate goes up 1.15x every 30 seconds. Witches keep their distance and throw projectiles.

All of these numbers are in the tuning block at the top of `game.js`.

## Art
How this was made
I designed the game and sketched the characters. The game code and the sprite-generation scripts were written with AI coding tools;

Every sprite is drawn in code. The scripts are in `sprites/`, and `build_assets.py` runs them and packs the results into `assets.js` (needs Python and Pillow):

```
python -m pip install pillow
python build_assets.py
```

- `make_monster_anims.py`: walk and attack animations for the four monsters
- `make_dungeon.py`: the dungeon arena and its three torch-flicker frames
- `make_gameover.py`: the "Captured." game-over screen
- The knight comes from `knight final.png`. The sword and shield grids come from `make_weapons.py`, which `build_assets.py` re-implements, since that script needs a knight generator that isn't included.
