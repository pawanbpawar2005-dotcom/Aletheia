# dashboard.py
import sqlite3
import pandas as pd
import streamlit as st

# 1. Page Configuration
st.set_page_config(page_title="Steam Engine Telemetry", layout="wide")
st.title("🎯 Steam Sale Predictor - Accuracy Dashboard")

# 2. Connect to your SQLite Database
@st.cache_data # This prevents the database from reloading on every click
def load_data():
    conn = sqlite3.connect("telemetry_feedback.db")
    # Pull the data and convert it directly into a Pandas DataFrame
    df = pd.read_sql_query("SELECT * FROM telemetry_logs", conn)
    conn.close()
    
    # Convert timestamps to actual date objects for graphing
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
    return df

df = load_data()

# 3. Top Level Metrics (The Big Numbers)
st.markdown("### Engine Vitals")
col1, col2, col3 = st.columns(3)
col1.metric("Total Games Tracked", f"{len(df):,}")
col2.metric("Overall Average Error", f"{df['error_margin'].mean():.2f}%")
col3.metric("Unique Publishers Mapped", f"{df['publisher'].nunique()}")

st.divider()

# 4. Visualizing the Data
st.markdown("### Live Telemetry Feed")
# Display the raw database with sorting and filtering built-in
st.dataframe(df.sort_values('id', ascending=False), use_container_width=True)

# 5. Publisher Deep Dive
st.markdown("### Worst Offender Publishers (Highest Error Margin)")
# Group by publisher to see who is breaking your math the most
bad_pubs = df.groupby('publisher')['error_margin'].mean().sort_values(ascending=False).head(10)
st.bar_chart(bad_pubs)
