"""Rebuild normalized fields and the Excel workbook without crawling again."""

import json
from pathlib import Path

import pandas as pd

from build_recipe_data import normalize_ingredient

PROJECT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT / "data"

recipes = json.loads((DATA_DIR / "recipes.json").read_text(encoding="utf-8"))
recipe_rows, ingredient_rows = [], []

for recipe in recipes:
    cleaned = []
    for item in recipe["ingredients"]:
        name = normalize_ingredient(item["raw"])
        if name:
            cleaned.append({"name": name, "raw": item["raw"]})
    recipe["ingredients"] = cleaned
    recipe["ingredient_names"] = sorted({item["name"] for item in cleaned})
    recipe_rows.append({
        "recipe_id": recipe["id"], "title": recipe["title"],
        "source_page": recipe["source_page"], "cook_time": recipe["cook_time"],
        "servings": recipe["servings"], "recipe_url": recipe["recipe_url"],
        "thumbnail_url": recipe["thumbnail_url"],
    })
    ingredient_rows.extend({
        "recipe_id": recipe["id"], "recipe_title": recipe["title"],
        "ingredient_normalized": item["name"], "ingredient_original": item["raw"],
    } for item in cleaned)

(DATA_DIR / "recipes.json").write_text(json.dumps(recipes, ensure_ascii=False, indent=2), encoding="utf-8")
with pd.ExcelWriter(DATA_DIR / "recipes_normalized.xlsx", engine="openpyxl") as writer:
    pd.DataFrame(recipe_rows).to_excel(writer, sheet_name="recipes", index=False)
    pd.DataFrame(ingredient_rows).to_excel(writer, sheet_name="ingredients", index=False)

print(f"{len(recipes)} recipes, {len(ingredient_rows)} normalized ingredients")
