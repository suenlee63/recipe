"""Create a small, normalized recipe dataset for the refrigerator recipe finder.

Input: the CSV exported from the magazine list in Colab.
Output: an Excel workbook and a browser-ready JSON file.
Only recommendation metadata (title, ingredient names, time, servings, links) is
stored. Recipe instructions remain on the original recipe page.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

PROJECT = Path(__file__).resolve().parents[1]
SOURCE_CSV = Path.home() / "Downloads" / "10000recipe_magazine_pages_1_10.csv"
OUTPUT_DIR = PROJECT / "data"
DELAY_SECONDS = 1.0
MAX_RECIPES = 200

TOOL_WORDS = {
    "조리용나이프", "도마", "접시", "볼", "프라이팬", "냄비", "숟가락",
    "젓가락", "소스볼", "조리주걱", "니트릴장갑", "체", "국자", "가위",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; personal-recipe-finder/1.0)",
    "Referer": "https://www.10000recipe.com/",
}


def normalize_ingredient(value: str) -> str:
    """Convert display text such as '두부 300g 1모' to a matchable ingredient."""
    if "조리도구" in value:
        return ""
    value = re.sub(r"\[[^]]+\]", "", value)
    value = re.sub(r"\([^)]*\)", "", value)
    value = re.sub(r"\d+(?:[./]\d+)?\s*(?:g|kg|ml|l|T|t|컵|개|장|모|봉|줌|스푼|큰술|작은술|알|줄|조각)?", " ", value, flags=re.I)
    value = re.sub(r"\b(적당량|약간|조금|취향껏|필요량|또는)\b", " ", value)
    value = re.sub(r"[^가-힣a-zA-Z\s]", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"^(?:다진|썰은|송송|채썬|얇게 썬)\s*", "", value)
    value = value.split()[0] if value else ""
    return "" if value in TOOL_WORDS else value


def parse_recipe(session: requests.Session, row: pd.Series) -> dict | None:
    response = session.get(row["recipe_url"], timeout=20)
    response.raise_for_status()
    response.encoding = "utf-8"
    soup = BeautifulSoup(response.text, "html.parser")

    summary = soup.select_one(".view2_summary")
    ingredient_nodes = soup.select(".ready_ingre3 ul li")
    ingredients = []
    for node in ingredient_nodes:
        raw = node.get_text(" ", strip=True)
        normalized = normalize_ingredient(raw)
        if normalized:
            ingredients.append({"name": normalized, "raw": raw})

    if not ingredients:
        return None

    summary_text = summary.get_text(" ", strip=True) if summary else ""
    time_match = re.search(r"(\d+\s*분\s*이내|\d+\s*분)", summary_text)
    serving_match = re.search(r"(\d+\s*인분)", summary_text)

    return {
        "id": re.search(r"/recipe/(\d+)", row["recipe_url"]).group(1),
        "title": row["title"],
        "recipe_url": row["recipe_url"],
        "thumbnail_url": row.get("thumbnail_url", ""),
        "source_page": int(row["page"]),
        "ingredients": ingredients,
        "ingredient_names": sorted({item["name"] for item in ingredients}),
        "cook_time": time_match.group(1) if time_match else "정보 없음",
        "servings": serving_match.group(1) if serving_match else "정보 없음",
    }


def main() -> None:
    if not SOURCE_CSV.exists():
        raise FileNotFoundError(f"CSV를 찾을 수 없습니다: {SOURCE_CSV}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    source = pd.read_csv(SOURCE_CSV).head(MAX_RECIPES)
    session = requests.Session()
    session.headers.update(HEADERS)

    recipes = []
    for index, row in source.iterrows():
        try:
            recipe = parse_recipe(session, row)
            if recipe:
                recipes.append(recipe)
            print(f"[{index + 1}/{len(source)}] {row['title']}")
        except requests.RequestException as error:
            print(f"건너뜀: {row['recipe_url']} ({error})")
        time.sleep(DELAY_SECONDS)

    (OUTPUT_DIR / "recipes.json").write_text(
        json.dumps(recipes, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    recipe_rows = []
    ingredient_rows = []
    for recipe in recipes:
        recipe_rows.append({
            "recipe_id": recipe["id"], "title": recipe["title"],
            "source_page": recipe["source_page"], "cook_time": recipe["cook_time"],
            "servings": recipe["servings"], "recipe_url": recipe["recipe_url"],
            "thumbnail_url": recipe["thumbnail_url"],
        })
        ingredient_rows.extend({
            "recipe_id": recipe["id"], "recipe_title": recipe["title"],
            "ingredient_normalized": item["name"], "ingredient_original": item["raw"],
        } for item in recipe["ingredients"])

    with pd.ExcelWriter(OUTPUT_DIR / "recipes_normalized.xlsx", engine="openpyxl") as writer:
        pd.DataFrame(recipe_rows).to_excel(writer, sheet_name="recipes", index=False)
        pd.DataFrame(ingredient_rows).to_excel(writer, sheet_name="ingredients", index=False)
    print(f"완료: {len(recipes)}개 레시피")


if __name__ == "__main__":
    main()
