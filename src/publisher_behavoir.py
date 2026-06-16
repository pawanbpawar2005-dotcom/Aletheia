# src/publisher_behavior.py
import datetime

class PublisherBehaviorManager:
    def __init__(self):
        # Configuration profiles for pricing behavior
        self.profiles = {
            "Sony": {
                "discount_speed": "slow",
                "max_discount_first_year": 30,
                "floor_discount_historical": 60,
                "participation_frequency": 0.85,
                "price_stability": "high"
            },
            "Ubisoft": {
                "discount_speed": "aggressive",
                "max_discount_first_year": 70,
                "floor_discount_historical": 85,
                "participation_frequency": 0.95,
                "price_stability": "low"
            },
            "FromSoftware": {
                "discount_speed": "moderate",
                "max_discount_first_year": 20,
                "floor_discount_historical": 50,
                "participation_frequency": 0.60,
                "price_stability": "extreme"
            },
            "EA": {
                "discount_speed": "aggressive",
                "max_discount_first_year": 60,
                "floor_discount_historical": 80,
                "participation_frequency": 0.90,
                "price_stability": "low"
            },
            "Indie Standard": {
                "discount_speed": "moderate",
                "max_discount_first_year": 40,
                "floor_discount_historical": 75,
                "participation_frequency": 0.70,
                "price_stability": "medium"
            }
        }

    def get_publisher_profile(self, publisher: str) -> dict:
        return self.profiles.get(publisher, self.profiles["Indie Standard"])

    def calculate_publisher_modifier(self, publisher: str, age_months: float) -> float:
        profile = self.get_publisher_profile(publisher)
        speed = profile["discount_speed"]
        
        if speed == "slow":
            base_modifier = min(age_months * 1.5, profile["floor_discount_historical"])
        elif speed == "aggressive":
            base_modifier = min(age_months * 5.0, profile["floor_discount_historical"])
        elif speed == "moderate":
            base_modifier = min(age_months * 2.5, profile["floor_discount_historical"])
        else:
            base_modifier = min(age_months * 2.0, profile["floor_discount_historical"])
            
        # First year constraint enforcement
        if age_months <= 12:
            base_modifier = min(base_modifier, profile["max_discount_first_year"])
            
        return base_modifier / 100.0
