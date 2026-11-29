import streamlit as st
import pandas as pd
import requests

st.set_page_config(page_title="Ujian Sambungan Database Makmal", layout="wide")

# Panggil nama kunci dari Secrets
API_URL = st.secrets["apps_script_url"]
API_KEY = st.secrets["apps_script_key"]
NAMA_TAB = "Database_Trial_1"  # Pastikan sama dengan nama tab di Google Sheets

# --- 1. BACA DATA DARI GOOGLE SHEETS ---
response = requests.get(API_URL, params={"key": API_KEY, "sheet": NAMA_TAB})

try:
    res = response.json()
except Exception:
    st.error("Gagal membaca JSON daripada Google Apps Script. Respons sebenar pelayan:")
    st.code(response.text)
    st.stop()

if isinstance(res, dict) and "error" in res:
    st.error(f"Ralat Apps Script: {res['error']}")
    st.stop()

# Semak jika tab sudah ada header dan data
if len(res) > 1:
    df_rekod = pd.DataFrame(res[1:], columns=res[0])
elif len(res) == 1:
    df_rekod = pd.DataFrame(columns=res[0])
else:
    st.warning(f"Tab '{NAMA_TAB}' masih kosong. Sila masukkan tajuk lajur (header) di baris 1 Google Sheets.")
    df_rekod = pd.DataFrame()

st.subheader(f"Data Semasa dalam '{NAMA_TAB}'")
st.dataframe(df_rekod, use_container_width=True)

# --- 2. HANTAR REKOD BARU (HANYA BILA BUTANG DIKLIK) ---
if st.button("Uji Hantar 1 Rekod Baru", type="primary"):
    payload = {
        "key": API_KEY,
        "sheet": NAMA_TAB,  # Hantar nama tab supaya doPost menulis ke tab yang sama
        "row": ["2026-11-28", "admin", 2026, "11 - November", "Bakteriologi", "Darah", "Culture", 50, 2250, 37.5]
    }
    post_res = requests.post(API_URL, json=payload)
    
    if post_res.text == "Success":
        st.success("Berjaya dihantar ke Google Sheets! Sila klik 'Rerun' atau muat semula untuk lihat baris baru.")
        st.rerun()
    else:
        st.error(f"Gagal menghantar data. Respons pelayan: {post_res.text}")
