# 냉장고 한 끼

만개의레시피 매거진 목록 CSV를 기반으로, 냉장고 재료와 맞는 레시피를 찾는 정적 웹사이트입니다.

## 실행 순서

1. `pip install requests beautifulsoup4 pandas openpyxl` 실행
2. `python scripts/build_recipe_data.py` 실행
3. 프로젝트 폴더에서 `python -m http.server 8000` 실행
4. 브라우저에서 `http://localhost:8000/public/` 열기

`data/recipes_normalized.xlsx`는 Excel에서 열 수 있는 정규화 결과이며, `recipes`와 `ingredients` 시트로 분리되어 있습니다.
