# src/ui.py
import streamlit as st
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.sale_predictor import SteamSalePredictorEngine

def main():
    st.set_page_config(page_title="Dual-Core Intelligence Engine", layout="wide")
    st.title("📟 Dual-Core Pricing Predictor & Learning Engine")
    st.markdown("---")
    
    predictor = SteamSalePredictorEngine()
    
    st.sidebar.header("🎛️ Operation Mode")
    app_mode = st.sidebar.radio("Select Prediction Engine:", ["📡 Live AppID (Automatic)", "🛠️ Manual Simulation"])
    
    st.sidebar.markdown("---")
    
    if app_mode == "📡 Live AppID (Automatic)":
        if st.sidebar.button("🔄 Autonomous Storefront Sync", use_container_width=True):
            with st.sidebar.status("Crawling current global Steam sales...") as status:
                new_records = predictor.sync_global_market_behavior()
                status.update(label=f"Ingested {new_records} Live Sales!", state="complete")
            st.rerun()
            
        st.sidebar.header("🎯 Target Parameters")
        app_id = st.sidebar.text_input("Steam AppID Target", value="730")
        sale_type = st.sidebar.selectbox("Target Sale Event Horizon", [
            "Steam Summer Sale", "Steam Winter Sale", "Steam Autumn Sale", 
            "Steam Spring Sale", "Publisher Weekend", "Daily Deal"
        ])
    else:
        st.sidebar.header("🛠️ Custom Simulation")
        sim_name = st.sidebar.text_input("Game Title", value="Grand Theft Auto VI")
        sim_pub = st.sidebar.text_input("Publisher Name", value="Rockstar Games")
        sim_price = st.sidebar.number_input("Base Price (INR)", value=3499.0, step=100.0)
        sim_ccu = st.sidebar.number_input("Expected Active Players (CCU)", value=250000, step=10000)
        sale_type = st.sidebar.selectbox("Target Sale Event Horizon", [
            "Steam Summer Sale", "Steam Winter Sale", "Steam Autumn Sale", 
            "Steam Spring Sale", "Publisher Weekend", "Daily Deal"
        ])

    if st.sidebar.button("⚙️ Execute Market Vector Analysis", use_container_width=True):
        with st.spinner("Processing telemetry metrics through reinforced paths..."):
            try:
                if app_mode == "📡 Live AppID (Automatic)":
                    if not app_id:
                        st.error("Please provide a valid numeric Steam AppID.")
                        return
                    results = predictor.predict_discount(app_id, sale_type)
                else:
                    results = predictor.predict_discount_manual(sim_name, sim_pub, sim_price, sim_ccu, sale_type)
                
                c1, c2 = st.columns([2, 1])
                with c1:
                    st.header(f"🎯 {results['game_name']}")
                    st.caption(f"📅 **Release Date:** {results['release_date']} | 🏷️ **Genres:** {results['genres']}")
                    
                    st.markdown("### 📊 Algorithmic Pricing Forecast Report (INR)")
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("Base Price", f"₹{results['live_base_price']:.2f}")
                    m2.metric("Current Store Price", f"₹{results['live_current_price']:.2f}")
                    m3.metric(f"Forecasted {sale_type}", f"₹{results['estimated_sale_price']:.2f}", f"-{results['predicted_discount_percent']}%")
                    
                    # Changes context tracking tag dynamically based on verification state
                    floor_label = "🏆 Tracked Lowest Price" if results['is_tracked_data'] else "🔮 Projected Low Floor"
                    m4.metric(floor_label, f"₹{results['historical_low']:.2f}")
                    
                with c2:
                    st.header("⚙️ System Status")
                    st.metric("Population Evaluated (CCU)", f"{results['live_ccu']:,}")
                    st.metric("Global Knowledge Pool Size", f"{results['total_knowledge_base']} items")
                
                st.markdown("---")
                st.subheader("🧠 Reinforced Structural Analytics Profile")
                col_feed1, col_feed2 = st.columns(2)
                with col_feed1:
                    st.metric("Specific Publisher Samples Gathered", f"{results['publisher_samples']} records")
                    st.metric("Overall Prediction Matrix Confidence", f"{results['confidence_score']}%")
                with col_feed2:
                    st.info(f"**Corporate Entity:** {results['publisher']}\n\n**Adaptive Lifespan Horizon Model:** {results['publisher_strategy']}")
                
                st.markdown("#### 🌍 Computed Regional Price Scaling Matrices")
                reg_cols = st.columns(len(results['regional_prices']))
                for idx, (currency, data) in enumerate(results['regional_prices'].items()):
                    with reg_cols[idx]:
                        st.metric(f"{currency} Sale Price", data['display'])
                        st.caption(f"Floor Low: {results['regional_historical_lows'][currency]['display']}")
                        
            except Exception as e:
                st.error(f"Execution Failure: {e}")

if __name__ == "__main__":
    main()
