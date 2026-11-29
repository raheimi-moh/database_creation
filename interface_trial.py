import streamlit as st
import pandas as pd
import requests

# Panggil NAMA KUNCI dari Secrets, bukan URL sebenar
API_URL = st.secrets["apps_script_url"]
API_KEY = st.secrets["apps_script_key"]

# 1. Baca data dari Google Sheets
response = requests.get(API_URL, params={"key": API_KEY, "sheet": "Database_Trial_1"})

try:
    res = response.json()
except Exception:
    st.error("Gagal membaca JSON daripada Google Apps Script. Respons sebenar pelayan:")
    st.code(response.text)  # Paparkan punca sebenar (cth: HTML ralat atau teks)
    st.stop()

# Semak jika Apps Script memulangkan mesej ralat JSON (cth: Unauthorized atau Tab tidak dijumpai)
if isinstance(res, dict) and "error" in res:
    st.error(f"Ralat Apps Script: {res['error']}")
    st.stop()
df_rekod = pd.DataFrame(res[1:], columns=res[0])

# 2. Hantar rekod baru ke Google Sheets
requests.post(API_URL, json={"key": API_KEY, "row": ["2026-11-28", "admin", 2026, "11 - November", "Bakteriologi", "Darah", "Culture", 50, 2250, 37.5]})
