import streamlit as st
import pandas as pd
import requests

# Panggil NAMA KUNCI dari Secrets, bukan URL sebenar
API_URL = st.secrets["https://script.google.com/macros/s/AKfycbzM1AVXk9YlhJIwjV7Zq8He8HMJSqNGs8pqD8f5LVWUGIaESPd5VQJ2c_Sa3crrYpic/exec"]
API_KEY = st.secrets["unciRahsiaMakmal2026"]

# 1. Baca data dari Google Sheets
res = requests.get(API_URL, params={"key": API_KEY, "sheet": "Database_Trial_1"}).json()
df_rekod = pd.DataFrame(res[1:], columns=res[0])

# 2. Hantar rekod baru ke Google Sheets
requests.post(API_URL, json={"key": API_KEY, "row": ["2026-11-28", "admin", 2026, "11 - November", "Bakteriologi", "Darah", "Culture", 50, 2250, 37.5]})
