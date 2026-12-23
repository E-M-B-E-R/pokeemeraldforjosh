#!/usr/bin/env python3
"""Randomizes wild encounter species and field items in place.

Run from the repository root: python3 tools/randomize_data.py [seed]
Legendaries are never placed in (or removed from) wild tables, key items and
HMs are never replaced, and "bad" items are never used as replacements.
"""
import glob
import random
import re
import sys

seed = int(sys.argv[1]) if len(sys.argv) > 1 else random.randrange(1 << 30)
rng = random.Random(seed)

LEGENDARY = set("""ARTICUNO ZAPDOS MOLTRES MEWTWO MEW RAIKOU ENTEI SUICUNE LUGIA HO_OH
CELEBI REGIROCK REGICE REGISTEEL LATIAS LATIOS KYOGRE GROUDON RAYQUAZA JIRACHI
DEOXYS""".split())
LEGENDARY = {"SPECIES_" + s for s in LEGENDARY}

species_pool = []
for name, num in re.findall(r"#define (SPECIES_\w+) (\d+)$", open("include/constants/species.h").read(), re.M):
    if 1 <= int(num) <= 386 and "OLD_UNOWN" not in name and name not in LEGENDARY:
        species_pool.append(name)

# Wild encounters
path = "src/data/wild_encounters.json"
text = open(path).read()


def swap_species(m):
    if m.group(1) in LEGENDARY:
        return m.group(0)
    return '"species": "%s"' % rng.choice(species_pool)


text = re.sub(r'"species": "(SPECIES_\w+)"', swap_species, text)
open(path, "w").write(text)

# Items
BAD_ITEMS = {
    "ITEM_NONE", "ITEM_ENIGMA_BERRY", "ITEM_MACHO_BRACE", "ITEM_POKE_DOLL",
    "ITEM_FLUFFY_TAIL", "ITEM_SHOAL_SALT", "ITEM_SHOAL_SHELL", "ITEM_DEEP_SEA_TOOTH",
    "ITEM_DEEP_SEA_SCALE", "ITEM_LIGHT_BALL", "ITEM_LUCKY_PUNCH", "ITEM_METAL_POWDER",
    "ITEM_THICK_CLUB", "ITEM_STICK", "ITEM_EVERSTONE", "ITEM_SOUL_DEW",
    "ITEM_RED_SHARD", "ITEM_BLUE_SHARD", "ITEM_YELLOW_SHARD", "ITEM_GREEN_SHARD",
    "ITEM_TINY_MUSHROOM", "ITEM_BIG_MUSHROOM", "ITEM_BLUE_FLUTE", "ITEM_YELLOW_FLUTE",
    "ITEM_RED_FLUTE", "ITEM_BLACK_FLUTE", "ITEM_WHITE_FLUTE",
}
POCKETS = {"POCKET_ITEMS", "POCKET_POKE_BALLS", "POCKET_BERRIES", "POCKET_TM_HM"}

items = {}
for m in re.finditer(r"\[(ITEM_\w+)\] =\s*\{(.*?)\n    \},", open("src/data/items.h").read(), re.S):
    p = re.search(r"\.pocket = (\w+)", m.group(2))
    if p:
        items[m.group(1)] = p.group(1)


def is_replaceable(item):
    return item in items and items[item] in POCKETS and not item.startswith("ITEM_HM") \
        and item != "ITEM_NONE"


def is_real(item):
    return not re.fullmatch(r"ITEM_[0-9A-F]{3}", item) and "UNUSED" not in item \
        and not item.endswith(("_MAIL", "_SCARF"))


item_pool = [i for i in items if is_replaceable(i) and is_real(i) and i not in BAD_ITEMS]

path = "data/scripts/item_ball_scripts.inc"
text = open(path).read()


def swap_ball(m):
    item = m.group(2)
    if not is_replaceable(item) or "Unused" in m.group(0):
        return m.group(0)
    return m.group(1) + rng.choice(item_pool)


text = re.sub(r"(\tfinditem )(ITEM_\w+)(?!\w)(?:[^\n]*)", swap_ball, text)
open(path, "w").write(text)

for path in glob.glob("data/maps/*/map.json"):
    text = open(path).read()

    def swap_hidden(m):
        item = m.group(2)
        if not is_replaceable(item):
            return m.group(0)
        return m.group(1) + rng.choice(item_pool) + '"'

    new = re.sub(r'("type": "hidden_item",(?:(?!\}).)*?"item": ")(ITEM_\w+)"', swap_hidden, text, flags=re.S)
    if new != text:
        open(path, "w").write(new)

print("seed", seed, "species pool", len(species_pool), "item pool", len(item_pool))
