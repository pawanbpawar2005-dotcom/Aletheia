# src/tui.py
import sys
import os
import sqlite3
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.sale_predictor import SteamSalePredictorEngine

CYAN = '\033[96m'
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
RESET = '\033[0m'
BOLD = '\033[1m'

def print_header():
    os.system('clear' if os.name == 'posix' else 'cls')
    print(f"{CYAN}{BOLD}================================================={RESET}")
    print(f"{CYAN}{BOLD}   📟 TERMINAL INTELLIGENCE PRICING ENGINE   {RESET}")
    print(f"{CYAN}{BOLD}================================================={RESET}")

def view_database():
    while True:
        print_header()
        print(f"{CYAN}{BOLD}📂 DATABASE VIEW OPTIONS:{RESET}")
        print("1. 📄 View Detailed Game Ledger (With dynamic game titles)")
        print("2. 📊 View Corporate Summary Matrix (Grouped by Publisher)")
        print("3. ↩️  Return to Main Menu")
        
        sub_choice = input(f"\n{YELLOW}Select a database view mode [1-3]: {RESET}")
        
        if sub_choice == '1':
            print_detailed_ledger()
        elif sub_choice == '2':
            print_publisher_summary()
        elif sub_choice == '3':
            break
        else:
            print(f"{RED}[!] Invalid sub-selection.{RESET}")
            time.sleep(1)

def print_detailed_ledger():
    print(f"\n{YELLOW}[*] Accessing Telemetry Database (Detailed Mode)...{RESET}")
    try:
        conn = sqlite3.connect("telemetry_feedback.db")
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(DISTINCT app_id) FROM telemetry_logs")
        total_unique_games = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT app_id, COALESCE(game_name, 'Unknown Title'), publisher, actual_current_discount, historical_lowest_price 
            FROM telemetry_logs 
            ORDER BY timestamp DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        
        print(f"{GREEN}Total Unique Games Tracked: {total_unique_games} records{RESET}\n")
        
        if rows:
            print(f"{BOLD}{'AppID':<10} | {'Game Title':<25} | {'Publisher':<20} | {'Live Disc.':<10} | {'Tracked Low'}{RESET}")
            print("-" * 85)
            for row in rows:
                app_id_str = str(row[0])
                title_str = str(row[1])[:23]
                publisher_str = str(row[2])[:18]
                live_discount = f"{row[3]}%"
                low_val = f"₹{row[4]:.2f}" if row[4] is not None else "N/A"
                print(f"{app_id_str:<10} | {title_str:<25} | {publisher_str:<20} | {live_discount:<10} | {low_val}")
        else:
            print(f"{RED}Database is currently empty. Run Autonomous Storefront Sync first!{RESET}")
            
    except Exception as e:
        print(f"{RED}Error reading database matrix: {e}{RESET}")
    input(f"\n{CYAN}Press Enter to return to View Menu...{RESET}")

def print_publisher_summary():
    print(f"\n{YELLOW}[*] Accessing Telemetry Database (Summary Mode)...{RESET}")
    try:
        conn = sqlite3.connect("telemetry_feedback.db")
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(DISTINCT publisher) FROM telemetry_logs")
        total_publishers = cursor.fetchone()[0]
        
        cursor.execute("""
            SELECT publisher, COUNT(app_id), AVG(error_margin), MAX(actual_current_discount)
            FROM telemetry_logs 
            GROUP BY publisher 
            ORDER BY COUNT(app_id) DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        
        print(f"{GREEN}Total Corporate Entities Tracked: {total_publishers}{RESET}\n")
        
        if rows:
            print(f"{BOLD}{'Publisher Corporation':<30} | {'Games Swept':<12} | {'Avg Error Margin':<18} | {'Max Peak Disc.'}{RESET}")
            print("-" * 80)
            for row in rows:
                pub_name = str(row[0])[:28]
                games_count = str(row[1])
                avg_error = f"{row[2]:+.1f}%" if row[2] is not None else "0.0%"
                max_disc = f"{row[3]}%" if row[3] is not None else "0%"
                print(f"{pub_name:<30} | {games_count:<12} | {avg_error:<18} | {max_disc}")
        else:
            print(f"{RED}Database is currently empty. Run Autonomous Storefront Sync first!{RESET}")
            
    except Exception as e:
        print(f"{RED}Error reading database metrics: {e}{RESET}")
    input(f"\n{CYAN}Press Enter to return to View Menu...{RESET}")

def print_prediction_results(results):
    print(f"\n{GREEN}{BOLD}🎯 RESULTS: {results['game_name']}{RESET}")
    print(f"Publisher Strategy: {results['publisher_strategy']}")
    print(f"System Confidence : {results['confidence_score']}%")
    print("-" * 50)
    print(f"Live Base Price   : ₹{results['live_base_price']:.2f}")
    print(f"Current Store Price: ₹{results['live_current_price']:.2f}")
    print(f"Predicted Discount: {results['predicted_discount_percent']}%")
    print(f"Estimated Sale    : ₹{results['estimated_sale_price']:.2f}")
    
    label = "Tracked Lowest Price" if results['is_tracked_data'] else "Projected Low Floor"
    print(f"{label:<18}: ₹{results['historical_low']:.2f}")
    input(f"\n{CYAN}Press Enter to return to menu...{RESET}")

def main():
    predictor = SteamSalePredictorEngine()
    
    while True:
        print_header()
        print("1. 🔄 Run Autonomous Storefront Sync (Train Engine)")
        print("2. 🗄️  View Trained Database Matrix (Submenu options)")
        print("3. 📡 Predict Live AppID (Automatic)")
        print("4. 🛠️  Predict Custom Simulation (Manual Input)")
        print("5. ❌ Exit")
        
        choice = input(f"\n{YELLOW}Select a command [1-5]: {RESET}")
        
        if choice == '1':
            while True:
                predictor.sync_global_market_behavior()
                print(f"\n{GREEN}[✓] Storefront Sync cycle completed successfully.{RESET}")
                print("1. 🔄 Redo / Run Sync Process Again")
                print("2. ↩️  Return to Main Menu")
                
                post_sync_choice = input(f"\n{YELLOW}Select an option [1-2]: {RESET}")
                if post_sync_choice == '1':
                    print_header()
                    continue
                elif post_sync_choice == '2':
                    break
                else:
                    print(f"{RED}[!] Invalid choice. Returning to main menu by default.{RESET}")
                    time.sleep(1.5)
                    break
            
        elif choice == '2':
            view_database()
            
        elif choice == '3':
            print(f"\n{CYAN}--- Live AppID Prediction ---{RESET}")
            app_id = input("Enter Steam AppID (e.g., 730): ")
            sale_type = input("Enter Sale Type (e.g., Steam Summer Sale): ")
            if not sale_type: sale_type = "Steam Summer Sale"
            
            print(f"\n{YELLOW}[*] Analyzing...{RESET}")
            try:
                results = predictor.predict_discount(app_id, sale_type)
                print_prediction_results(results)
            except Exception as e:
                print(f"{RED}[!] Error: {e}{RESET}")
                input(f"\n{CYAN}Press Enter to return to menu...{RESET}")
                
        elif choice == '4':
            print(f"\n{CYAN}--- Manual Custom Simulation ---{RESET}")
            name = input("Game Title: ")
            pub = input("Publisher Name: ")
            try:
                price = float(input("Base Price (INR): "))
                ccu = int(input("Expected Active Players (CCU): "))
            except ValueError:
                print(f"{RED}[!] Invalid number format.{RESET}")
                input(f"\n{CYAN}Press Enter to return...{RESET}")
                continue
                
            sale_type = input("Enter Sale Type (e.g., Steam Summer Sale): ")
            if not sale_type: sale_type = "Steam Summer Sale"
            
            print(f"\n{YELLOW}[*] Analyzing through reinforcement matrix...{RESET}")
            try:
                results = predictor.predict_discount_manual(name, pub, price, ccu, sale_type)
                print_prediction_results(results)
            except Exception as e:
                print(f"{RED}[!] Error: {e}{RESET}")
                input(f"\n{CYAN}Press Enter to return to menu...{RESET}")
                
        elif choice == '5':
            print(f"{GREEN}Terminating session. Goodbye!{RESET}")
            break
            
        else:
            print(f"{RED}[!] Invalid selection.{RESET}")

if __name__ == "__main__":
    main()
