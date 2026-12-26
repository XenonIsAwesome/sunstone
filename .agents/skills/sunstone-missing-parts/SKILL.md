---
name: sunstone-missing-parts
description: Finish blocks that Sunstone draws only partly or not at all because a mod or the game draws them from code (block entities, moving parts, OBJ meshes). Use when the map's log says a block "may be missing parts", when someone says a modded or vanilla block on the map looks incomplete, hollow or invisible, or after adding mods.
---

# Missing parts of blocks

A block's model file is often not the whole block. A machine's cog, head or wheel is drawn by the mod's code,
which Sunstone can't run. You work out which model files that code draws and write them down.

## What is already automatic

Don't write entries for these:

- Models that use NeoForge's `neoforge:obj` loader are read as meshes.
- A block with one model for all its states, whose item model holds all its boxes and more, gets the extra boxes.
- Chests, shulker boxes, banners, heads, pots, bells, and (in versions without models for them) beds and signs
  are built into `server/figures.calx`.

## What isn't supported

`neoforge:composite` and other loaders than obj. Such a block stays as the server leaves it; say so.

## 1. List the suspects

Run the map with `--mods` and read its log (`docker compose logs` with Docker). Collect:

- `<block> may be missing parts ...`
- `<block> is drawn by its mod's own code ...` (another loader than obj: a table entry can't fix the model
  itself, only add models beside it)
- Blocks the person points out. The log misses blocks whose parts are shared models kept elsewhere.

The log only speaks of blocks the world had at start. A click on a block on the map gives its name and place.

## 2. Find the parts

In the mod's jar (a zip; extract into an empty scratch folder, never run anything from it):

1. `assets/<ns>/blockstates/<block>.json` names the block's models.
2. Look beside them in `assets/<ns>/models/block/<block>/` for names such as `head`, `inner`, `wheel`, `cog`.
3. Read `assets/<ns>/models/item/<block>.json` and its parents. It shows what the whole block looks like.
4. Shared parts, such as shafts, lie directly in `models/block/`.
5. If still unclear, the class names in the jar (`*Renderer`, `*PartialModels`) and, for an open-source mod, its
   source say which model the renderer draws and how it turns it.

Jars bundled in `META-INF/jarjar/` are read as well, so look inside them for the models. What a mod's renderer draws may be flipped or moved from how its model lies (Simulated's swivel bearing draws its cog facing backwards): if a part leaves a gap, read the renderer with `javap -c -p`.

## 3. Write `data/parts.json`

The key is the block's model, as the blockstate file names it, with its namespace. Not the block's ID.

```json
{
  "create:block/gearbox/block": [
    { "model": "create:block/shaft_half" },
    { "model": "create:block/shaft_half", "y": 90 }
  ]
}
```

- `x`, `y`, `z` turn the part, in degrees, as in a blockstate file, **before** the turn the blockstate gives the
  block. So place each part as it sits on the block's unturned model, and every facing follows.
- Read the part's `from` and `to` to see which way it points unturned. `y: 90` takes north to east.
  `x: 90` takes north to down and south to up.
- `[]` says a reported block is whole, and silences the report.
- A block with several models needs an entry for each.
- What a part looks like must not depend on a state the model doesn't change with. If it does (a press that's
  down, a filled tank), draw the resting state.

## 4. Check it on screen

Rebuild and restart (`docker compose up -d --build`), then look. Find the block:

```sh
python3 -I .agents/skills/sunstone-missing-parts/scripts/find_blocks.py WORLD/region <ns>:<block>
```

Newer worlds keep the Overworld in `WORLD/dimensions/minecraft/overworld/region`.

Fetch a picture of it and look at it. The path is `/preview/X/Y/Z/DISTANCE/TURN/TILT/HOUR.jpg`:

```sh
curl -s -o /tmp/block.jpg 'http://127.0.0.1:8123/preview/-68/108/557/5/45/40/12.0.jpg'
```

Use a short distance, and try two or three turns. Check that each part is there, faces the right way, meets its
neighbours, and has its textures. Check a second facing of the same block if the world has one.
The same address with `/at/` in place of `/preview/` and no `.jpg` opens the page there.

## Limits to report

- Parts stand still. Nothing animates.
- Textures chosen by the block's saved data (a wheel made of another wood) show the model's own.
- Parts never hide what's behind them, on purpose: don't change `closes` for them.
- A block with no model file for a part, built from code alone, needs a shape in `server/figures.calx`.
  Ask before adding one.

Don't commit unless asked.
