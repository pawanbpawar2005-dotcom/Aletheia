# src/sale_predictor.py
import requests
import sqlite3
import os
import sys
import time
import re
from datetime import datetime
from src.regional_engine import RegionalPricingEngine

CYAN = '\033[96m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
RESET = '\033[0m'

class SteamSalePredictorEngine:
    def __init__(self):
        self.regional_engine = RegionalPricingEngine()
        self.db_path = "telemetry_feedback.db"
        self._initialize_database()
        
        self.sale_event_weights = {
            "Steam Winter Sale": 1.00,
            "Steam Summer Sale": 0.95,
            "Steam Autumn Sale": 0.85,
            "Steam Spring Sale": 0.80,
            "Publisher Weekend": 0.75,
            "Daily Deal": 0.55
        }

    def _initialize_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS telemetry_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                app_id TEXT UNIQUE,
                publisher TEXT,
                predicted_discount INTEGER,
                actual_current_discount INTEGER,
                error_margin INTEGER,
                timestamp TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS system_config (
                key TEXT UNIQUE,
                value TEXT
            )
        """)
        try:
            cursor.execute("ALTER TABLE telemetry_logs ADD COLUMN historical_lowest_price REAL")
            cursor.execute("ALTER TABLE telemetry_logs ADD COLUMN historical_highest_discount INTEGER")
        except sqlite3.OperationalError:
            pass 
        try:
            cursor.execute("ALTER TABLE telemetry_logs ADD COLUMN game_name TEXT")
        except sqlite3.OperationalError:
            pass
        conn.commit()
        conn.close()

    def _get_current_offset(self) -> int:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM system_config WHERE key = 'scrape_offset'")
        row = cursor.fetchone()
        conn.close()
        return int(row[0]) if row else 0

    def _update_offset(self, new_offset: int):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("INSERT OR REPLACE INTO system_config (key, value) VALUES ('scrape_offset', ?)", (str(new_offset),))
        conn.commit()
        conn.close()

    def analyze_publisher_behavior(self, publishers: list) -> dict:
        if not publishers:
            return {"multiplier": 1.0, "label": "Standard Publisher Strategy"}
        pub_string = "".join(publishers).lower()
        if any(x in pub_string for x in ["ubisoft", "electronic arts", "ea", "2k", "warner bros", "sega"]):
            return {"multiplier": 1.35, "label": "Aggressive Decay Strategy (Fast, steep price cuts)"}
        if any(x in pub_string for x in ["sony", "playstation", "fromsoftware", "activision", "rockstar", "valve", "capcom"]):
            return {"multiplier": 0.80, "label": "Premium Value Retention (Resists deep discounts)"}
        return {"multiplier": 1.0, "label": "Standard Linear Lifecycle Strategy"}

    def get_reinforcement_biases(self, publisher: str, target_discount: int):
        """
        OPTIMIZED: Segmented Matrix Mapping + Bayesian Smoothing Core Math Engine
        Calculates localized group bias while avoiding low sample-size noise.
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Determine the contextual bracket of the discount to isolate behavior models
        if target_discount <= 30:
            low_bound, high_bound = 0, 35
        elif target_discount <= 65:
            low_bound, high_bound = 36, 69
        else:
            low_bound, high_bound = 70, 100

        # 1. Fetch Segmented Group Behavior (Specific Publisher + Specific Discount Bracket)
        cursor.execute("""
            SELECT error_margin FROM telemetry_logs 
            WHERE publisher = ? AND actual_current_discount BETWEEN ? AND ?
            ORDER BY id DESC LIMIT 20
        """, (publisher, low_bound, high_bound))
        group_rows = cursor.fetchall()
        
        # 2. Fetch Global Background Benchmark (To act as our baseline stabilizer)
        cursor.execute("SELECT error_margin FROM telemetry_logs ORDER BY id DESC LIMIT 50")
        global_rows = cursor.fetchall()
        
        cursor.execute("SELECT COUNT(*) FROM telemetry_logs")
        total_global_samples = cursor.fetchone()[0]
        conn.close()
        
        # Compute plain Global Baseline Average
        global_avg = sum([r[0] for r in global_rows]) / len(global_rows) if global_rows else 0.0
        
        if not group_rows:
            # Fallback directly to global reference frame if group is entirely novel
            return global_avg, 0, total_global_samples

        # 3. Calculate Dynamic Learning Decay Weights (Recent points weigh progressively higher)
        group_errors = [r[0] for r in group_rows]
        n_samples = len(group_errors)
        
        weighted_sum = 0.0
        weight_denominator = 0.0
        for idx, error in enumerate(reversed(group_errors)):
            # Linear decay scaling: most recent indices get maximum weight allocation
            weight = (idx + 1) * 1.5
            weighted_sum += error * weight
            weight_denominator += weight
            
        segmented_group_avg = weighted_sum / weight_denominator

        # 4. Bayesian Smoothing Formulation
        # K acts as our system confidence threshold parameter
        K = 5.0 
        smoothed_bias = ((n_samples * segmented_group_avg) + (K * global_avg)) / (n_samples + K)
        
        return smoothed_bias, n_samples, total_global_samples

    def log_prediction_feedback(self, app_id: str, game_name: str, publisher: str, pred_discount: int, actual_discount: int, current_price: float):
        error_margin = actual_discount - pred_discount
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("SELECT historical_lowest_price, historical_highest_discount FROM telemetry_logs WHERE app_id = ?", (str(app_id),))
        row = cursor.fetchone()
        
        is_new_all_time_low = False
        if row and row[0] is not None:
            if current_price < row[0]:
                is_new_all_time_low = True
            hist_lowest_price = min(row[0], current_price)
            hist_highest_discount = max(row[1], actual_discount)
        else:
            hist_lowest_price = current_price
            hist_highest_discount = actual_discount
            
        cursor.execute("""
            INSERT OR REPLACE INTO telemetry_logs (app_id, game_name, publisher, predicted_discount, actual_current_discount, error_margin, historical_lowest_price, historical_highest_discount, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (str(app_id), game_name, publisher, pred_discount, actual_discount, error_margin, hist_lowest_price, hist_highest_discount, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        return is_new_all_time_low

    def sync_global_market_behavior(self) -> int:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        records_parsed = 0
        current_offset = self._get_current_offset()
        target_app_ids = []
        
        print(f"\n{YELLOW}[*] Indexing Global Steam Search Pool (Starting at Rank #{current_offset + 1})...{RESET}")
        
        try:
            page_offset = current_offset
            while len(target_app_ids) < 60 and page_offset < 5000:
                search_url = f"https://store.steampowered.com/search/results/?query=&start={page_offset}&count=50&cc=in&snr=1_7_7_7_150_1"
                response = requests.get(search_url, headers=headers, timeout=10)
                
                found_ids = re.findall(r'data-ds-appid="([0-9]+)"', response.text)
                if not found_ids:
                    break
                    
                for aid in found_ids:
                    if aid not in target_app_ids:
                        target_app_ids.append(aid)
                page_offset += 50
            
            if not target_app_ids:
                print(f"{RED}[!] Failed to discover deep catalog assets. Resetting offset parameters...{RESET}")
                self._update_offset(0)
                return 0
                
            active_batch = target_app_ids[:60]
            total_items = len(active_batch)
            
            print(f"{GREEN}[✓] Discovered {total_items} deeper unique titles. Executing parsing chain...{RESET}")
            print(f"[*] Safest Anti-Ban Delay Active: 3.0s delay.")
            print(f"[*] Press Ctrl+C at any time to safely halt progress.\n")
            
            for index, app_id in enumerate(active_batch):
                try:
                    detail_url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&cc=in"
                    detail_res = requests.get(detail_url, headers=headers, timeout=10).json()
                    
                    if detail_res and detail_res.get(app_id, {}).get('success', False):
                        game_data = detail_res[app_id]['data']
                        g_name = game_data.get('name', f'Unknown App {app_id}')
                        price_overview = game_data.get('price_overview', {})
                        live_discount = price_overview.get('discount_percent', 0)
                        
                        if live_discount > 0:
                            publishers = game_data.get('publishers', [])
                            pub_name = publishers[0] if publishers else "Standard"
                            live_current_price = price_overview.get('final', 0) / 100.0
                            
                            pub_profile = self.analyze_publisher_behavior(publishers)
                            simulated_guess = round((0.35 * pub_profile["multiplier"] * 0.90 * 20)) * 5
                            
                            new_low = self.log_prediction_feedback(app_id, g_name, pub_name, simulated_guess, live_discount, live_current_price)
                            records_parsed += 1
                            
                            if new_low:
                                print(f"{YELLOW}[🔥 NEW HISTORICAL LOW] {g_name} dropped to ₹{live_current_price:.2f}!{RESET}")
                            else:
                                print(f"{GREEN}[✓ {index+1}/{total_items}] Saved: {g_name[:25]:<25} ({live_discount}% Off){RESET}")
                        else:
                            print(f"{CYAN}[- {index+1}/{total_items}] Skipped: {g_name[:25]:<25} (No active discount){RESET}")
                    
                except requests.RequestException:
                    print(f"{RED}[!] Network transmission error on AppID {app_id}. Skipping...{RESET}")
                    continue
                
                time.sleep(3)
            
            self._update_offset(current_offset + total_items)
            
        except KeyboardInterrupt:
            self._update_offset(current_offset + records_parsed)
            print(f"\n{YELLOW}[!] Scraper execution interrupted by user.{RESET}")
            print(f"{GREEN}[✓] Saved index checkpoint. {records_parsed} new unique game entries added safely to database.{RESET}")
            return records_parsed
            
        except Exception as e:
            print(f"{RED}Sync unexpectedly failed: {e}{RESET}")
            
        return records_parsed

    def fetch_pure_live_data(self, app_id: str) -> dict:
        headers = {'User-Agent': 'Mozilla/5.0'}
        store_url = f"https://store.steampowered.com/api/appdetails?appids={app_id}&cc=in"
        store_res = requests.get(store_url, headers=headers, timeout=10).json()
        
        if not store_res or not store_res.get(str(app_id), {}).get('success', False):
            raise ValueError(f"AppID {app_id} could not be resolved or is region-locked.")
            
        data = store_res[str(app_id)]['data']
        
        ccu_url = f"https://api.steampowered.com/ISteamUserStats/GetNumberOfCurrentPlayers/v1/?appid={app_id}"
        ccu_res = requests.get(ccu_url, headers=headers, timeout=10).json()
        live_ccu = ccu_res.get('response', {}).get('player_count', 0)
        
        return data, live_ccu

    def predict_discount(self, app_id: str, sale_type: str) -> dict:
        data, live_ccu = self.fetch_pure_live_data(app_id)
        
        game_name = data.get('name', 'Unknown App')
        publishers = data.get('publishers', [])
        pub_name = publishers[0] if publishers else "Standard"
        genres = [g.get('description', '') for g in data.get('genres', [])]
        is_free = data.get('is_free', False)
        release_date_str = data.get('release_date', {}).get('date', 'Unknown')
        
        price_overview = data.get('price_overview', {})
        live_base_price = price_overview.get('initial', 0) / 100.0 if price_overview else 0.0
        live_current_price = price_overview.get('final', 0) / 100.0 if price_overview else 0.0
        live_active_discount = price_overview.get('discount_percent', 0) if price_overview else 0

        if is_free:
            live_base_price = 0.0
            live_current_price = 0.0

        pub_profile = self.analyze_publisher_behavior(publishers)
        is_major_budget = live_base_price >= 2000.0
        
        demand_factor = 1.0
        if live_ccu > 80000:
            demand_factor = 0.75  
        elif live_ccu < 2000 and not is_major_budget:
            demand_factor = 1.25  
            
        event_modifier = self.sale_event_weights.get(sale_type, 0.50)
        
        if is_free:
            predicted_discount = 0
            sample_size, total_global_samples = 0, 0
            bias_offset = 0
        else:
            base_discount_calc = 0.35 * pub_profile["multiplier"] * demand_factor * event_modifier
            predicted_discount = round(base_discount_calc * 20) * 5
            
            # UPGRADED INVOCATION: Passing target prediction context to the segmented matrix
            bias_offset, sample_size, total_global_samples = self.get_reinforcement_biases(pub_name, predicted_discount)
            predicted_discount = round((predicted_discount + (bias_offset * 0.75)) / 5) * 5
            
            predicted_discount = max(min(predicted_discount, 90), 0)
            
        estimated_sale_price = live_base_price * (1.0 - (predicted_discount / 100.0))
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT historical_lowest_price FROM telemetry_logs WHERE app_id = ?", (str(app_id),))
        db_row = cursor.fetchone()
        conn.close()
        
        fallback_historical_low = live_base_price * (1.0 - (min(90, predicted_discount + 15) / 100.0))
        is_tracked_data = False
        
        if db_row and db_row[0] is not None:
            historical_low_price = min(db_row[0], live_current_price)
            is_tracked_data = True
        else:
            if live_active_discount > 0:
                historical_low_price = live_current_price
                is_tracked_data = True
            else:
                historical_low_price = fallback_historical_low
        
        base_confidence = 72
        experience_bonus = min(18, total_global_samples * 0.5)
        accuracy_penalty = min(25, abs(bias_offset)) if sample_size > 0 else 2
        confidence_score = max(min(base_confidence + experience_bonus - accuracy_penalty, 98), 45)

        if not is_free and live_active_discount > 0:
            self.log_prediction_feedback(app_id, game_name, pub_name, predicted_discount, live_active_discount, live_current_price)

        regional_prices = self.regional_engine.calculate_regional_prices(estimated_sale_price / 83.5, pub_name)
        regional_historical = self.regional_engine.calculate_regional_prices(historical_low_price / 83.5, pub_name)

        return {
            "game_name": game_name,
            "publisher": pub_name,
            "publisher_strategy": pub_profile["label"],
            "genres": ", ".join(genres),
            "live_base_price": live_base_price,
            "live_current_price": live_current_price,
            "live_ccu": live_ccu,
            "predicted_discount_percent": predicted_discount,
            "estimated_sale_price": estimated_sale_price,
            "historical_low": historical_low_price,
            "is_tracked_data": is_tracked_data,
            "confidence_score": int(confidence_score),
            "release_date": release_date_str,
            "regional_prices": regional_prices,
            "regional_historical_lows": regional_historical,
            "publisher_samples": sample_size,
            "total_knowledge_base": total_global_samples
        }

    def predict_discount_manual(self, game_name: str, publisher: str, base_price: float, ccu: int, sale_type: str) -> dict:
        pub_profile = self.analyze_publisher_behavior([publisher])
        is_major_budget = base_price >= 2000.0
        
        demand_factor = 1.0
        if ccu > 80000:
            demand_factor = 0.75  
        elif ccu < 2000 and not is_major_budget:
            demand_factor = 1.25  
            
        event_modifier = self.sale_event_weights.get(sale_type, 0.50)
        
        base_discount_calc = 0.35 * pub_profile["multiplier"] * demand_factor * event_modifier
        predicted_discount = round(base_discount_calc * 20) * 5
        
        bias_offset, sample_size, total_global_samples = self.get_reinforcement_biases(publisher, predicted_discount)
        predicted_discount = round((predicted_discount + (bias_offset * 0.75)) / 5) * 5
        
        predicted_discount = max(min(predicted_discount, 90), 0)
        
        estimated_sale_price = base_price * (1.0 - (predicted_discount / 100.0))
        historical_low_price = base_price * (1.0 - (min(90, predicted_discount + 15) / 100.0))
        
        base_confidence = 72
        experience_bonus = min(18, total_global_samples * 0.5)
        accuracy_penalty = min(25, abs(bias_offset)) if sample_size > 0 else 2
        confidence_score = max(min(base_confidence + experience_bonus - accuracy_penalty, 98), 45)

        regional_prices = self.regional_engine.calculate_regional_prices(estimated_sale_price / 83.5, publisher)
        regional_historical = self.regional_engine.calculate_regional_prices(historical_low_price / 83.5, publisher)

        return {
            "game_name": game_name,
            "publisher": publisher,
            "publisher_strategy": pub_profile["label"],
            "genres": "Custom Manual Entry",
            "live_base_price": base_price,
            "live_current_price": base_price,
            "live_ccu": ccu,
            "predicted_discount_percent": predicted_discount,
            "estimated_sale_price": base_price,
            "historical_low": historical_low_price,
            "is_tracked_data": False,
            "confidence_score": int(confidence_score),
            "release_date": "Theoretical",
            "regional_prices": regional_prices,
            "regional_historical_lows": regional_historical,
            "publisher_samples": sample_size,
            "total_knowledge_base": total_global_samples
        }
