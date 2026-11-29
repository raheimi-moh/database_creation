import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime

st.set_page_config(page_title="Sistem Beban Kerja Makmal", layout="wide")

# ==========================================
# 1. SKRIN LOG MASUK (USER / PASSWORD)
# ==========================================
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("Sistem Pengurusan Beban Kerja Makmal")
    col_login, _ = st.columns([1, 2])
    with col_login:
        user = st.text_input("ID Pengguna")
        pwd = st.text_input("Kata Laluan", type="password")
        if st.button("Log Masuk", type="primary"):
            users = st.secrets.get("users", {})
            if user in users and users[user]["password"] == pwd:
                st.session_state.authenticated = True
                st.session_state.username = user
                st.session_state.role = users[user].get("role", "user")
                st.rerun()
            else:
                st.error("ID Pengguna atau Kata Laluan tidak sah.")
    st.stop()

# ==========================================
# 2. SAMBUNGAN GOOGLE APPS SCRIPT
# ==========================================
API_URL = st.secrets["apps_script_url"]
API_KEY = st.secrets["apps_script_key"]
TAB_REKOD = "Database_Trial_1"
TAB_RUJUKAN = "Rujukan_Ujian"

@st.cache_data(ttl=15)
def baca_data_sheet(nama_tab):
    response = requests.get(API_URL, params={"key": API_KEY, "sheet": nama_tab})
    try:
        res = response.json()
    except Exception:
        st.error(f"Gagal membaca JSON dari tab '{nama_tab}'. Respons pelayan:")
        st.code(response.text)
        st.stop()

    if isinstance(res, dict) and "error" in res:
        st.error(f"Ralat Apps Script ({nama_tab}): {res['error']}")
        st.stop()

    if len(res) > 1:
        return pd.DataFrame(res[1:], columns=res[0])
    elif len(res) == 1:
        return pd.DataFrame(columns=res[0])
    return pd.DataFrame()

def hantar_baris_baru(nama_tab, baris_data):
    payload = {"key": API_KEY, "sheet": nama_tab, "row": baris_data}
    post_res = requests.post(API_URL, json=payload)
    return post_res.text == "Success", post_res.text

df_rujukan = baca_data_sheet(TAB_RUJUKAN)
df_rekod = baca_data_sheet(TAB_REKOD)

if not df_rekod.empty:
    for col in ["Jumlah_Specimen", "Jumlah_Ujian", "Tahun"]:
        if col in df_rekod.columns:
            df_rekod[col] = pd.to_numeric(df_rekod[col], errors="coerce").fillna(0)

# ==========================================
# 3. MENU NAVIGASI SISI (SIDEBAR)
# ==========================================
st.sidebar.title("Navigasi Sistem")
st.sidebar.info(f"Pengguna: **{st.session_state.username}**\n\nPeranan: **{st.session_state.role.upper()}**")

pilihan_menu = ["Input Data Bulanan", "Dashboard Beban Kerja"]
if st.session_state.role == "admin":
    pilihan_menu.append("Urus Rujukan Ujian (Admin)")

menu = st.sidebar.radio("Pilih Halaman:", pilihan_menu)

if st.sidebar.button("Segar Semula Data"):
    st.cache_data.clear()
    st.rerun()

if st.sidebar.button("Log Keluar"):
    st.session_state.authenticated = False
    st.rerun()

# ==========================================
# HALAMAN 1: INPUT DATA BULANAN
# ==========================================
if menu == "Input Data Bulanan":
    st.title("Borang Rekod Beban Kerja Makmal")

    if df_rujukan.empty:
        st.error("Tab 'Rujukan_Ujian' masih kosong. Sila masukkan senarai rujukan ujian terlebih dahulu.")
        st.stop()

    # Penapis bertingkat (diletakkan di luar st.form supaya senarai dropdown berubah serta-merta)
    st.subheader("1. Pilih Parameter Ujian")
    c_top1, c_top2, c_top3 = st.columns(3)
    
    with c_top1:
        disiplin = st.selectbox("Disiplin", sorted(df_rujukan["Disiplin"].dropna().unique()))
    
    with c_top2:
        df_tapis_disiplin = df_rujukan[df_rujukan["Disiplin"] == disiplin]
        kategori_ujian = st.selectbox("Kategori Ujian", sorted(df_tapis_disiplin["Kategori_Ujian"].dropna().unique()))
    
    with c_top3:
        df_tapis_kategori = df_tapis_disiplin[df_tapis_disiplin["Kategori_Ujian"] == kategori_ujian]
        ujian = st.selectbox("Ujian", sorted(df_tapis_kategori["Ujian"].dropna().unique()))

    # Borang penghantaran (data hanya dimuat naik bila butang Submit ditekan)
    st.subheader("2. Maklumat Kuantiti & Pelaporan")
    with st.form("borang_beban_kerja", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)

        with col1:
            # Senarai Institut boleh disesuaikan mengikut makmal kesihatan awam anda
            senarai_institut = [
                "MKAK Sungai Buloh",
                "MKA Ipoh",
                "MKA Johor Bahru",
                "MKA Kota Bharu",
                "MKA Kota Kinabalu",
                "MKA Kuching",
                "Lain-lain"
            ]
            institut = st.selectbox("Institut", senarai_institut)
            jenis_perkhidmatan = st.selectbox("Inhouse / Referred / Outsource", ["Inhouse", "Referred", "Outsource"])

        with col2:
            jumlah_specimen = st.number_input("Jumlah Specimen", min_value=0, step=1)
            jumlah_ujian = st.number_input("Jumlah Ujian", min_value=1, step=1)

        with col3:
            bulan = st.selectbox("Bulan", [
                "01 - Januari", "02 - Februari", "03 - Mac", "04 - April",
                "05 - Mei", "06 - Jun", "07 - Julai", "08 - Ogos",
                "09 - September", "10 - Oktober", "11 - November", "12 - Disember"
            ])
            tahun = st.selectbox("Tahun", [2025, 2026, 2027, 2028], index=1)
            report_by = st.text_input("Report By", value=st.session_state.username)

        submitted = st.form_submit_button("Submit Rekod ke Google Sheets", type="primary")

        if submitted:
            # Semak duplikasi (Disiplin + Institut + Kategori + Jenis + Ujian + Bulan + Tahun)
            duplikat = False
            if not df_rekod.empty:
                semak = df_rekod[
                    (df_rekod["Disiplin"] == disiplin) &
                    (df_rekod["Institut"] == institut) &
                    (df_rekod["Kategori_Ujian"] == kategori_ujian) &
                    (df_rekod["Jenis_Perkhidmatan"] == jenis_perkhidmatan) &
                    (df_rekod["Ujian"] == ujian) &
                    (df_rekod["Bulan"] == bulan) &
                    (df_rekod["Tahun"].astype(int) == int(tahun))
                ]
                if not semak.empty:
                    duplikat = True

            if duplikat:
                st.error(f"Rekod bagi **{ujian}** ({jenis_perkhidmatan}) di **{institut}** untuk **{bulan} {tahun}** sudah wujud!")
            else:
                # Jana No Siri automatik berdasarkan bilangan baris semasa + 1
                no_siri_baru = len(df_rekod) + 1

                baris_baru = [
                    no_siri_baru,
                    disiplin,
                    institut,
                    kategori_ujian,
                    jenis_perkhidmatan,
                    ujian,
                    int(jumlah_specimen),
                    int(jumlah_ujian),
                    bulan,
                    int(tahun),
                    report_by.strip()
                ]

                berjaya, mesej = hantar_baris_baru(TAB_REKOD, baris_baru)
                if berjaya:
                    st.cache_data.clear()
                    st.success(f"Berjaya dimuat naik! No Siri Rekod: **#{no_siri_baru}** ({ujian} - {jumlah_ujian} ujian).")
                else:
                    st.error(f"Gagal memuat naik data: {mesej}")

# ==========================================
# HALAMAN 2: DASHBOARD BEBAN KERJA
# ==========================================
elif menu == "Dashboard Beban Kerja":
    st.title("Rumusan Kumulatif Beban Kerja Makmal")

    if df_rekod.empty:
        st.warning("Tiada rekod ditemui dalam pangkalan data.")
        st.stop()

    with st.expander("Penapis Dinamik", expanded=True):
        f1, f2, f3, f4 = st.columns(4)
        pilih_tahun = f1.multiselect("Tahun", sorted(df_rekod["Tahun"].astype(int).unique()), default=sorted(df_rekod["Tahun"].astype(int).unique()))
        pilih_bulan = f2.multiselect("Bulan", sorted(df_rekod["Bulan"].unique()), default=sorted(df_rekod["Bulan"].unique()))
        pilih_institut = f3.multiselect("Institut", sorted(df_rekod["Institut"].unique()), default=sorted(df_rekod["Institut"].unique()))
        pilih_disiplin = f4.multiselect("Disiplin", sorted(df_rekod["Disiplin"].unique()), default=sorted(df_rekod["Disiplin"].unique()))

        f5, f6, f7 = st.columns(3)
        pilih_kategori = f5.multiselect("Kategori Ujian", sorted(df_rekod["Kategori_Ujian"].unique()), default=sorted(df_rekod["Kategori_Ujian"].unique()))
        pilih_jenis = f6.multiselect("Inhouse / Referred / Outsource", sorted(df_rekod["Jenis_Perkhidmatan"].unique()), default=sorted(df_rekod["Jenis_Perkhidmatan"].unique()))
        pilih_ujian = f7.multiselect("Ujian", sorted(df_rekod["Ujian"].unique()), default=sorted(df_rekod["Ujian"].unique()))

    df_papar = df_rekod[
        (df_rekod["Tahun"].astype(int).isin(pilih_tahun)) &
        (df_rekod["Bulan"].isin(pilih_bulan)) &
        (df_rekod["Institut"].isin(pilih_institut)) &
        (df_rekod["Disiplin"].isin(pilih_disiplin)) &
        (df_rekod["Kategori_Ujian"].isin(pilih_kategori)) &
        (df_rekod["Jenis_Perkhidmatan"].isin(pilih_jenis)) &
        (df_rekod["Ujian"].isin(pilih_ujian))
    ]

    # Kad Metrik Utama
    m1, m2, m3 = st.columns(3)
    m1.metric("Jumlah Rekod Ditemui", f"{len(df_papar):,}")
    m2.metric("Jumlah Kumulatif Specimen", f"{int(df_papar['Jumlah_Specimen'].sum()):,}")
    m3.metric("Jumlah Kumulatif Ujian", f"{int(df_papar['Jumlah_Ujian'].sum()):,}")

    st.divider()

    c1, c2 = st.columns(2)
    with c1:
        fig_disiplin = px.bar(
            df_papar.groupby(["Disiplin", "Jenis_Perkhidmatan"], as_index=False)["Jumlah_Ujian"].sum(),
            x="Disiplin", y="Jumlah_Ujian", color="Jenis_Perkhidmatan",
            title="Jumlah Ujian Mengikut Disiplin & Jenis Perkhidmatan", barmode="group", text_auto=True
        )
        st.plotly_chart(fig_disiplin, use_container_width=True)

    with c2:
        fig_bulan = px.line(
            df_papar.groupby("Bulan", as_index=False)["Jumlah_Ujian"].sum().sort_values("Bulan"),
            x="Bulan", y="Jumlah_Ujian", title="Trend Jumlah Ujian Bulanan", markers=True
        )
        st.plotly_chart(fig_bulan, use_container_width=True)

    st.subheader("Jadual Terperinci")
    st.dataframe(df_papar, use_container_width=True)

    csv_data = df_papar.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="Muat Turun Laporan (CSV)",
        data=csv_data,
        file_name=f"Laporan_Beban_Kerja_{datetime.now().strftime('%Y%m%d')}.csv",
        mime="text/csv"
    )

# ==========================================
# HALAMAN 3: URUS RUJUKAN UJIAN (ADMIN)
# ==========================================
elif menu == "Urus Rujukan Ujian (Admin)":
    st.title("Pengurusan Senarai Rujukan Ujian (Admin)")

    with st.form("borang_rujukan_baru", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        disp_baru = c1.text_input("Disiplin")
        kat_baru = c2.text_input("Kategori Ujian")
        ujian_baru = c3.text_input("Nama Ujian")

        if st.form_submit_button("Tambah ke Rujukan Ujian", type="primary"):
            if disp_baru and kat_baru and ujian_baru:
                berjaya, mesej = hantar_baris_baru(TAB_RUJUKAN, [disp_baru.strip(), kat_baru.strip(), ujian_baru.strip()])
                if berjaya:
                    st.cache_data.clear()
                    st.success("Berjaya ditambah ke tab Rujukan_Ujian!")
                    st.rerun()
                else:
                    st.error(f"Gagal menambah: {mesej}")
            else:
                st.warning("Sila isi ketiga-tiga ruangan di atas.")

    st.subheader("Senarai Rujukan Sedia Ada")
    st.dataframe(df_rujukan, use_container_width=True)