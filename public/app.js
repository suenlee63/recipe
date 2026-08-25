let recipes = [];
let selectedIngredients = [];

const normalize = (text) => text.trim().replace(/\s+/g, "");
const input = document.querySelector("#ingredients");
const chips = document.querySelector("#ingredientChips");
const suggestions = document.querySelector("#suggestions");
const results = document.querySelector("#results");
const resultTitle = document.querySelector("#resultTitle");
const resultCount = document.querySelector("#resultCount");
const template = document.querySelector("#recipeTemplate");

function allIngredients() {
  return [...new Set(recipes.flatMap(recipe => recipe.ingredient_names))].sort((a, b) => a.localeCompare(b, "ko"));
}

function hideSuggestions() {
  suggestions.hidden = true;
  suggestions.innerHTML = "";
}

function showSuggestions() {
  const keyword = normalize(input.value);
  if (!keyword) return hideSuggestions();
  const matches = allIngredients()
    .filter(name => name.includes(keyword) && !selectedIngredients.includes(name))
    .slice(0, 8);
  if (!matches.length) return hideSuggestions();
  suggestions.innerHTML = "";
  matches.forEach(name => {
    const option = document.createElement("li");
    option.textContent = name;
    option.addEventListener("mousedown", event => {
      event.preventDefault();
      addIngredient(name);
    });
    suggestions.appendChild(option);
  });
  suggestions.hidden = false;
}

function renderChips() {
  chips.innerHTML = "";
  selectedIngredients.forEach(name => {
    const chip = document.createElement("span");
    chip.className = "ingredient-chip";
    chip.append(document.createTextNode(name));
    const remove = document.createElement("button");
    remove.type = "button";
    remove.setAttribute("aria-label", `${name} 삭제`);
    remove.textContent = "×";
    remove.addEventListener("click", () => {
      selectedIngredients = selectedIngredients.filter(item => item !== name);
      renderChips();
      render(selectedIngredients);
      input.focus();
    });
    chip.append(remove);
    chips.appendChild(chip);
  });
}

function addIngredient(name) {
  const ingredient = normalize(name);
  if (!ingredient || selectedIngredients.includes(ingredient)) {
    input.value = "";
    hideSuggestions();
    return;
  }
  selectedIngredients.push(ingredient);
  input.value = "";
  hideSuggestions();
  renderChips();
  render(selectedIngredients);
  input.focus();
}

function scoreRecipe(recipe, wanted) {
  const recipeIngredients = recipe.ingredient_names.map(normalize);
  const matched = wanted.filter(item => recipeIngredients.some(ingredient => ingredient.includes(item) || item.includes(ingredient)));
  return { ...recipe, matched, score: matched.length / Math.max(wanted.length, 1) };
}

function render(wanted = []) {
  const limit = Number(resultCount.value);
  const scored = recipes.map(recipe => scoreRecipe(recipe, wanted))
    .filter(recipe => wanted.length === 0 || recipe.matched.length > 0)
    .sort((a, b) => b.score - a.score || b.matched.length - a.matched.length)
    .slice(0, limit);

  resultTitle.textContent = wanted.length ? `“${wanted.join(", ")}” 추천 결과` : "추천 레시피";
  results.innerHTML = "";
  if (!scored.length) {
    results.innerHTML = '<p class="empty">일치하는 레시피가 없어요. 다른 재료도 함께 입력해 보세요.</p>';
    return;
  }
  scored.forEach(recipe => {
    const card = template.content.cloneNode(true);
    const image = card.querySelector("img");
    image.src = recipe.thumbnail_url;
    image.alt = recipe.title;
    card.querySelector("h3").textContent = recipe.title;
    card.querySelector(".meta").textContent = `${recipe.cook_time} · ${recipe.servings}`;
    card.querySelector(".match").textContent = wanted.length ? `일치 재료 ${recipe.matched.length}/${wanted.length}: ${recipe.matched.join(", ")}` : `재료 ${recipe.ingredient_names.slice(0, 4).join(", ")}`;
    card.querySelector(".ingredient-list").textContent = `주요 재료: ${recipe.ingredient_names.slice(0, 7).join(", ")}`;
    card.querySelector("a").href = recipe.recipe_url;
    results.appendChild(card);
  });
}

document.querySelector("#searchButton").addEventListener("click", () => {
  if (normalize(input.value)) addIngredient(input.value);
  else render(selectedIngredients);
});
input.addEventListener("input", showSuggestions);
input.addEventListener("keydown", event => {
  if (event.key !== "Enter") return;
  event.preventDefault();
  const firstSuggestion = suggestions.querySelector("li");
  addIngredient(firstSuggestion ? firstSuggestion.textContent : input.value);
});
input.addEventListener("blur", () => setTimeout(hideSuggestions, 150));
resultCount.addEventListener("change", () => {
  render(selectedIngredients);
});

fetch("../data/recipes.json")
  .then(response => { if (!response.ok) throw new Error("data load failed"); return response.json(); })
  .then(data => { recipes = data; render(); })
  .catch(() => { results.innerHTML = '<p class="empty">데이터를 불러오지 못했습니다. 로컬 서버로 실행해 주세요.</p>'; });
