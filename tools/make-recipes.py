#!/usr/bin/env python3
"""Writes the ZedComm crafting recipes from tools/recipes.csv.

Outputs, all rewritten in place:
  - the craftRecipe blocks at the end of media/scripts/ZedComm_Items.txt
  - media/lua/shared/Translate/EN/Recipes.json
  - docs/recipes.md, the readable table published with the mod

Edit tools/recipes.csv and run this script to regenerate the outputs.
`--check` writes nothing and exits 1 if any of them is out of date.
"""
import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEDIA = ROOT / "workshop/ZedComm/Contents/mods/ZedComm/42/media"
ITEMS = MEDIA / "scripts/ZedComm_Items.txt"
NAMES = MEDIA / "lua/shared/Translate/EN/ItemName.json"
RECIPE_NAMES = MEDIA / "lua/shared/Translate/EN/Recipes.json"
TABLE = ROOT / "docs/recipes.md"
RECIPE_DATA = Path(__file__).with_name("recipes.csv")

WIRE = "Base.ElectricWire"
# A roll of Base.Wire holds 10 units, and a recipe input counts units.
ROLL, ROLL_UNITS = "Base.Wire", 10
BASE_NAMES = {"Base.ElectronicsScrap": "Electronics Scrap", "Base.SheetMetal": "Sheet Metal", ROLL: "Wire"}
# One unit of roll wire stands in for one Electric Wire in every recipe.
SCRIPT_TYPES = {WIRE: f"{WIRE};{ROLL}"}
TABLE_NAMES = {WIRE: "Electric Wire or Wire"}


def all_recipes():
    recipes = []
    with RECIPE_DATA.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        try:
            for fields in reader:
                if None in fields or None in fields.values():
                    raise ValueError("wrong number of columns")
                group = fields["group"]
                item = fields["item"]
                level = int(fields["electrical"] or "0")
                time = int(fields["time"])
                made = int(fields["output"])
                tool = {"yes": True, "no": False}[fields["screwdriver"]]
                xp = Decimal(fields["xp"])
                if not group or not item or level < 0 or time < 1 or made < 1:
                    raise ValueError("invalid group, item, Electrical level, time, or output quantity")
                if not xp.is_finite() or xp < 0:
                    raise ValueError("xp must be a finite, nonnegative number")

                inputs = {}
                for ingredient in fields["ingredients"].split(";"):
                    full_type, quantity = ingredient.split(":")
                    count = int(quantity)
                    if not full_type or full_type in inputs or count < 1:
                        raise ValueError(f"invalid or repeated ingredient: {ingredient}")
                    inputs[full_type] = count

                identifier = fields["recipe_id"] or "ZedCommMake" + item
                recipes.append((identifier, "", (group, item, level, time, inputs, made, tool, xp)))
                if item == "SignalWire":
                    # Cutting a whole roll takes longer than one cut and less than ten.
                    roll = (group, item, level, time * 5, {ROLL: ROLL_UNITS}, made * ROLL_UNITS, tool, xp)
                    recipes.append((identifier + "FromWireRoll", " (whole Wire roll)", roll))
        except (csv.Error, InvalidOperation, KeyError, ValueError) as error:
            sys.exit(f"{RECIPE_DATA.name}:{reader.line_num}: {error}")

    identifiers = set()
    for identifier, _suffix, _row in recipes:
        if identifier in identifiers:
            sys.exit(f"{RECIPE_DATA.name}: duplicate recipe ID: {identifier}")
        identifiers.add(identifier)
    return recipes


def display_name(names, full_type):
    return BASE_NAMES.get(full_type) or names.get(full_type, full_type).replace("ZedComm ", "", 1)


def script_block(identifier, item, level, time, inputs, made, tool, xp):
    lines = [f"    craftRecipe {identifier}", "    {",
             "        timedAction = MakingElectrical,", f"        time = {time},"]
    if level:
        lines.append(f"        SkillRequired = Electricity:{level},")
    if xp:
        lines.append(f"        xpAward = Electricity:{xp:f},")
    lines += ["        Tags = InHandCraft;Electrical,", "        category = ZedComm,",
              "        inputs", "        {"]
    if tool:
        lines.append("            item 1 tags[base:screwdriver] mode:keep flags[NoBrokenItems],")
    lines += [f"            item {count} [{SCRIPT_TYPES.get(full_type, full_type)}],"
              for full_type, count in inputs.items()]
    lines += ["        }", "        outputs", "        {",
              f"            item {made} ZedComm.{item},", "        }", "    }"]
    return "\n".join(lines)


def build(names, recipes):
    items = ITEMS.read_text(encoding="utf-8")
    head = items[:items.index("    craftRecipe ")]
    icons = dict(re.findall(r"^    item (\w+)\n    \{[^}]*?^        Icon\s*=\s*(\w+),", head, re.MULTILINE))
    blocks = [script_block(identifier, *row[1:]) for identifier, _suffix, row in recipes]
    script = head + "\n\n".join(blocks) + "\n}\n"

    recipe_names = {identifier: "Make " + names["ZedComm." + row[1]] + suffix
                    for identifier, suffix, row in recipes}
    translations = json.dumps(recipe_names, indent=4) + "\n"

    def listed(inputs):
        return ", ".join(f"{count} {TABLE_NAMES.get(full_type) or display_name(names, full_type)}"
                         for full_type, count in inputs.items())

    table = ["# ZedComm crafting recipes", "",
             "Every recipe is in the crafting menu under ZedComm. Recipes marked with a screwdriver "
             "need one in the inventory and do not use it up. Electrical is the skill level required; "
             "a dash means none. XP is the base Electrical award per craft. "
             "Images show the crafted item's inventory icon. Some items share an icon.", "",
             f"Wire means the roll of wire, which holds {ROLL_UNITS} units; amounts of it are in units. "
             "One unit can be used wherever a recipe asks for one Electric Wire.", "",
             "Generated from [tools/recipes.csv](../tools/recipes.csv) by `tools/make-recipes.py`.", ""]
    section = None
    for _identifier, _suffix, (group, item, level, _time, inputs, made, tool, xp) in recipes:
        if group != section:
            section = group
            table += [f"## {group}", "", "| Icon | Makes | Electrical | XP | Ingredients | Screwdriver |",
                      "| :---: | --- | --- | ---: | --- | --- |"]
        name = display_name(names, "ZedComm." + item)
        makes = f"{made} x {name}" if made > 1 else name
        icon = "-"
        if item in icons:
            texture = MEDIA / "textures" / f"Item_{icons[item]}.png"
            if texture.is_file():
                source = texture.relative_to(ROOT).as_posix()
                icon = f'<img src="../{source}" alt="" width="48">'
        table.append(f"| {icon} | {makes} | {level or '-'} | {xp:f} | {listed(inputs)} | {'Yes' if tool else 'No'} |")
    text = "\n".join(table)
    for heading in sorted({row[0] for _i, _s, row in recipes}):
        text = text.replace(f"|\n## {heading}", f"|\n\n## {heading}")
    return {ITEMS: script, RECIPE_NAMES: translations, TABLE: text + "\n"}


def main():
    names = json.loads(NAMES.read_text(encoding="utf-8"))
    recipes = all_recipes()
    outputs = build(names, recipes)
    if "--check" in sys.argv[1:]:
        stale = [str(path.relative_to(ROOT)) for path, text in outputs.items()
                 if not path.exists() or path.read_text(encoding="utf-8") != text]
        if stale:
            sys.exit("out of date, run tools/make-recipes.py: " + ", ".join(stale))
        return
    for path, text in outputs.items():
        path.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {len(recipes)} recipes")


if __name__ == "__main__":
    main()
