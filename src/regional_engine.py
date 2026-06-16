# src/regional_engine.py

class RegionalPricingEngine:
    def __init__(self):
        # Base regional matrix ratio to USD (post-2024 pricing updates)
        self.regional_ratios = {
            "USD": {"symbol": "$", "ratio": 1.0, "format_string": "${:.2f}"},
            "INR": {"symbol": "₹", "ratio": 48.0, "format_string": "₹{:.0f}"},  # Steam regional pricing baseline
            "EUR": {"symbol": "€", "ratio": 0.92, "format_string": "€{:.2f}"},
            "BRL": {"symbol": "R$", "ratio": 3.2, "format_string": "R${:.2f}"},
            "TRY": {"symbol": "$", "ratio": 1.0, "format_string": "USD-TRY ${:.2f}"}, # LATAM/MENA Steam Updates
            "ARS": {"symbol": "$", "ratio": 1.0, "format_string": "USD-ARS ${:.2f}"}
        }

    def calculate_regional_prices(self, usd_price: float, publisher: str) -> dict:
        regional_output = {}
        
        # Check if publisher enforces strict conversion rules
        strict_publishers = ["Sony", "FromSoftware"]
        pub_modifier = 1.15 if publisher in strict_publishers else 1.0

        for currency, configuration in self.regional_ratios.items():
            if currency == "USD":
                calculated_price = usd_price
            elif currency in ["TRY", "ARS"]:
                # Account for regional premiums to mitigate hyperinflation arbitrage
                calculated_price = usd_price * pub_modifier
            else:
                calculated_price = usd_price * configuration["ratio"] * pub_modifier
                
            # Formatting optimizations
            if currency == "INR":
                # Round to clean Steam India denominations (e.g., ends in 99 or 49)
                calculated_price = round(calculated_price / 50) * 50 - 1
                if calculated_price < 0: calculated_price = 449
            
            regional_output[currency] = {
                "value": calculated_price,
                "display": configuration["format_string"].format(calculated_price)
            }
            
        return regional_output
