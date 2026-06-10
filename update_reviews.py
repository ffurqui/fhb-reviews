"""
FHB Google Reviews — Atualizador Diário
Busca reviews de todas as lojas via Google Places API e salva em data.json
"""

import requests
import json
import os
import time
from datetime import datetime

API_KEY = os.environ.get("GOOGLE_PLACES_API_KEY", "")

STORES = [
    {"id": "grand-plaza",    "name": "Grand Plaza",       "location": "Santo André",              "tier": "High",   "place_id": "ChIJ7ze4DgBDzpQR0UglOgSY200"},
    {"id": "bourbon",        "name": "Bourbon",           "location": "Perdizes, São Paulo",       "tier": "High",   "place_id": "ChIJgRDG3G1XzpQR29RmUIdeMIE"},
    {"id": "eldorado",       "name": "Eldorado",          "location": "Pinheiros, São Paulo",      "tier": "High",   "place_id": "ChIJcVm8HgBXzpQRYubysh-FJ9g"},
    {"id": "cidade-sp",      "name": "Cidade São Paulo",  "location": "Av. Paulista, São Paulo",   "tier": "High",   "place_id": "ChIJVyNFSQBZzpQRy_u4bhhiVk8"},
    {"id": "patio-paulista", "name": "Pátio Paulista",    "location": "Bela Vista, São Paulo",     "tier": "High",   "place_id": "ChIJaU1rk1ZZzpQRla-PP786Yq0"},
    {"id": "tatua",          "name": "Tatuapé",           "location": "Metrô Tatuapé, São Paulo",  "tier": "Medium", "place_id": "ChIJm4GFVABfzpQRvEYj5TmlSBg"},
    {"id": "osasco",         "name": "Osasco",            "location": "SuperShopping Osasco",      "tier": "Medium", "place_id": "ChIJ76NfFwD_zpQR3yEIMO5Vtqk"},
    {"id": "analia-franco",  "name": "Anália Franco",     "location": "Tatuapé, São Paulo",        "tier": "Medium", "place_id": "ChIJq0gJ2_xfzpQRwSZNphHGYrU"},
    {"id": "aricanduva",     "name": "Aricanduva",        "location": "Shopping Aricanduva, SP",   "tier": "Medium", "place_id": "ChIJeRE6YwBnzpQRvPN9krAZ7qs"},
    {"id": "tiete",          "name": "Tietê Plaza",       "location": "Jardim Iris, São Paulo",    "tier": "Medium", "place_id": "ChIJ0wPC9tL5zpQRXIny28fKU5E"},
    {"id": "higienopolis",   "name": "Higienópolis",      "location": "Pátio Higienópolis, SP",    "tier": "Medium", "place_id": "ChIJqeZCagBZzpQRUkhf62X06Ew"},
    {"id": "sp-market",      "name": "SP Market",         "location": "Jurubatuba, São Paulo",     "tier": "Medium", "place_id": "ChIJhbs_GQBRzpQRwhY6SmDY-g8"},
    {"id": "guarulhos",      "name": "Guarulhos",         "location": "Internacional Guarulhos",   "tier": "Low",    "place_id": "ChIJSxucXQBfzpQR2VbCSe2nng8"},
    {"id": "itaquera",       "name": "Itaquera",          "location": "Metrô Itaquera, São Paulo", "tier": "Low",    "place_id": "ChIJX_TicQBnzpQROhFaoKyu8gE"},
    {"id": "interlagos",     "name": "Interlagos",        "location": "Shopping Interlagos, SP",   "tier": "Low",    "place_id": "ChIJmWJdbwBRzpQRTN4zvg_C62k"},
]


def classify_sentiment(stars: int) -> str:
    if stars >= 4:
        return "pos"
    if stars <= 2:
        return "neg"
    return "neu"


def fetch_store(store: dict, api_key: str) -> dict:
    url = "https://maps.googleapis.com/maps/api/place/details/json"
    params = {
        "place_id": store["place_id"],
        "fields": "name,rating,user_ratings_total,reviews",
        "key": api_key,
        "language": "pt-BR",
        "reviews_sort": "newest",
    }
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        result = resp.json().get("result", {})

        reviews = []
        for r in result.get("reviews", []):
            stars = int(r.get("rating", 3))
            reviews.append({
                "date":      r.get("relative_time_description", ""),
                "timestamp": r.get("time", 0),          # Unix — used for sorting
                "stars":     stars,
                "sentiment": classify_sentiment(stars),
                "text":      r.get("text", "").strip(),
            })

        # Sort newest first (highest timestamp first)
        reviews.sort(key=lambda x: x["timestamp"], reverse=True)

        return {
            **store,
            "rating":  result.get("rating", 0),
            "count":   result.get("user_ratings_total", 0),
            "reviews": reviews,
        }

    except Exception as exc:
        print(f"  ⚠  Erro em {store['name']}: {exc}")
        return {**store, "rating": 0, "count": 0, "reviews": [], "error": str(exc)}


def main():
    if not API_KEY:
        print("ERRO: variável GOOGLE_PLACES_API_KEY não definida.")
        raise SystemExit(1)

    print(f"Iniciando atualização — {datetime.now().strftime('%d/%m/%Y %H:%M')}")

    output = {
        "updated_at": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "stores": [],
    }

    for i, store in enumerate(STORES, 1):
        print(f"  [{i:02d}/{len(STORES)}] {store['name']}...")
        output["stores"].append(fetch_store(store, API_KEY))
        time.sleep(0.3)   # respeita rate-limit da API

    out_path = os.path.join(os.path.dirname(__file__), "data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    total_reviews = sum(len(s["reviews"]) for s in output["stores"])
    print(f"\nConcluído. {len(STORES)} lojas · {total_reviews} reviews · salvo em data.json")


if __name__ == "__main__":
    main()
