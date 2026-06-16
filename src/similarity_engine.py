# src/similarity_engine.py
import numpy as np

class GameSimilarityEngine:
    def __init__(self):
        # Seeded library of architectural lookalikes for validation models
        self.reference_library = [
            {"name": "Dark Souls 3", "genres": ["RPG", "Soulslike"], "scope": "AAA", "ccu": 25000, "rating": 0.94, "base_usd": 59.99},
            {"name": "Lies of P", "genres": ["RPG", "Soulslike"], "scope": "AA", "ccu": 18000, "rating": 0.92, "base_usd": 59.99},
            {"name": "Dragon's Dogma 2", "genres": ["Action", "RPG", "Open World"], "scope": "AAA", "ccu": 180000, "rating": 0.72, "base_usd": 69.99},
            {"name": "Hades", "genres": ["Action", "Indie"], "scope": "Indie", "ccu": 35000, "rating": 0.98, "base_usd": 24.99},
            {"name": "Cyberpunk 2077", "genres": ["Action", "RPG", "Open World"], "scope": "AAA", "ccu": 240000, "rating": 0.82, "base_usd": 59.99}
        ]

    def compute_similarity(self, target_game: dict, reference_game: dict) -> float:
        # Weights: 0.25 genre, 0.15 graphics/scope tier, 0.20 playerbase, 0.20 review, 0.20 scope match
        genre_match = len(set(target_game["genres"]) & set(reference_game["genres"])) / max(len(target_game["genres"]), 1)
        scope_match = 1.0 if target_game["scope"] == reference_game["scope"] else 0.3
        
        # Logarithmic sizing for CCU matrices
        target_ccu_log = np.log1p(target_game.get("ccu", 5000))
        ref_ccu_log = np.log1p(reference_game["ccu"])
        ccu_match = 1.0 - min(abs(target_ccu_log - ref_ccu_log) / max(target_ccu_log, ref_ccu_log, 1), 1.0)
        
        rating_match = 1.0 - abs(target_game.get("rating", 0.85) - reference_game["rating"])
        
        score = (0.30 * genre_match) + (0.20 * scope_match) + (0.25 * ccu_match) + (0.25 * rating_match)
        return float(score)

    def find_nearest_pricing_models(self, target_game: dict, top_n: int = 3) -> list:
        rankings = []
        for ref in self.reference_library:
            sim = self.compute_similarity(target_game, ref)
            rankings.append((ref["name"], sim, ref["base_usd"]))
        rankings.sort(key=lambda x: x[1], reverse=True)
        return rankings[:top_n]
