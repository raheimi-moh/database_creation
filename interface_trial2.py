import streamlit as st
import pandas as pd
import requests
from datetime import datetime

st.set_page_config(page_title="Sistem Beban Kerja Makmal", layout="wide")

# ==========================================
# 1. SKRIN LOG MASUK (USER / PASSWORD)
# ==========================================
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("Sistem Pengurusan Data Beban Kerja Makmal Kesihatan Awam")
    st.markdown("Sila log masuk menggunakan ID Pengguna dan Kata Laluan yang didaftarkan.")
    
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
TAB_RUJUKAN = "rujukan_ujian"

@st.cache_data(ttl=5)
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

    if len(res) >= 1:
        header_asal = [str(h).strip().replace(" ", "_") for h in res[0]]
        df = pd.DataFrame(res[1:], columns=header_asal) if len(res) > 1 else pd.DataFrame(columns=header_asal)
        
        # Peta pembetulan automatik jika ejaan huruf besar/kecil berbeza di Google Sheets
        peta_lajur = {col.lower(): col for col in df.columns}
        senarai_sasaran = [
            "No_Siri", "Disiplin", "Institut", "Kategori_Ujian", 
            "Jenis_Perkhidmatan", "Ujian", "Jumlah_Specimen", 
            "Jumlah_Ujian", "Bulan", "Tahun", "Report_By"
        ]
        rename_dict = {}
        for sasaran in senarai_sasaran:
            if sasaran.lower() in peta_lajur:
                rename_dict[peta_lajur[sasaran.lower()]] = sasaran
        df.rename(columns=rename_dict, inplace=True)
        
        df.replace("", pd.NA, inplace=True)
        return df
    return pd.DataFrame()

def hantar_baris_baru(nama_tab, baris_data):
    payload = {"key": API_KEY, "sheet": nama_tab, "row": baris_data}
    post_res = requests.post(API_URL, json=payload)
    return post_res.text == "Success", post_res.text

# Muat turun data dari kedua-dua tab Google Sheets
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
        st.error(f"Tab '{TAB_RUJUKAN}' masih kosong. Sila masukkan data rujukan terlebih dahulu.")
        st.stop()

    lajur_wajib = ["Disiplin", "Kategori_Ujian", "Ujian", "Institut"]
    for lajur in lajur_wajib:
        if lajur not in df_rujukan.columns:
            st.error(f"Tajuk lajur '{lajur}' tidak dijumpai di Baris 1 tab '{TAB_RUJUKAN}'.")
            st.stop()

    # Bersihkan ruang kosong dan baris baharu pada lajur rujukan
    df_ruj_bersih = df_rujukan.copy()
    for col in lajur_wajib:
        df_ruj_bersih[col] = (
            df_ruj_bersih[col]
            .astype(str)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip()
        )
        df_ruj_bersih.loc[df_ruj_bersih[col].isin(["nan", "None", "<NA>", ""]), col] = pd.NA

    # Penapis bertingkat di luar st.form supaya senarai pilihan bertukar serta-merta
    st.subheader("1. Pilih Parameter Ujian")
    c_top1, c_top2, c_top3 = st.columns(3)
    
    with c_top1:
        senarai_disiplin = sorted(df_ruj_bersih["Disiplin"].dropna().unique())
        disiplin = st.selectbox("Disiplin", senarai_disiplin)
    
    with c_top2:
        df_tapis_disiplin = df_ruj_bersih[df_ruj_bersih["Disiplin"] == disiplin]
        senarai_kategori = sorted(df_tapis_disiplin["Kategori_Ujian"].dropna().unique())
        kategori_ujian = st.selectbox("Kategori Ujian", senarai_kategori)
    
    with c_top3:
        df_tapis_kategori = df_tapis_disiplin[df_tapis_disiplin["Kategori_Ujian"] == kategori_ujian]
        senarai_ujian = sorted(df_tapis_kategori["Ujian"].dropna().unique())
        ujian = st.selectbox("Ujian", senarai_ujian)

    # Borang penghantaran (data dimuat naik hanya bila butang Submit ditekan)
    st.subheader("2. Maklumat Kuantiti & Pelaporan")
    with st.form("borang_beban_kerja", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)

        with col1:
            senarai_institut = sorted(df_ruj_bersih["Institut"].dropna().unique())
            institut = st.selectbox("Institut", senarai_institut)
            jenis_perkhidmatan = st.selectbox("Inhouse / Referred / Outsource/ PT Provider/ Environmental/ Non-test Technical Activities", ["Inhouse", "Referred", "Outsource", "PT Provider", "Environmental", "Non-test Technical Activities"])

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
            duplikat = False
            if not df_rekod.empty:
                semak = df_rekod[
                    (df_rekod["Disiplin"].astype(str).str.strip() == disiplin) &
                    (df_rekod["Institut"].astype(str).str.strip() == institut) &
                    (df_rekod["Kategori_Ujian"].astype(str).str.strip() == kategori_ujian) &
                    (df_rekod["Jenis_Perkhidmatan"].astype(str).str.strip() == jenis_perkhidmatan) &
                    (df_rekod["Ujian"].astype(str).str.strip() == ujian) &
                    (df_rekod["Bulan"].astype(str).str.strip() == bulan) &
                    (df_rekod["Tahun"].astype(int) == int(tahun))
                ]
                if not semak.empty:
                    duplikat = True

            if duplikat:
                st.error(f"Rekod bagi **{ujian}** ({jenis_perkhidmatan}) di **{institut}** untuk **{bulan} {tahun}** sudah wujud!")
            else:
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

    lajur_rekod_wajib = ["No_Siri", "Disiplin", "Institut", "Kategori_Ujian", "Jenis_Perkhidmatan", "Ujian", "Jumlah_Specimen", "Jumlah_Ujian", "Bulan", "Tahun", "Report_By"]
    for lajur in lajur_rekod_wajib:
        if lajur not in df_rekod.columns:
            st.error(f"Tajuk lajur '{lajur}' tidak dijumpai di Baris 1 tab '{TAB_REKOD}'. Senarai lajur semasa: {list(df_rekod.columns)}")
            st.stop()

    with st.expander("Penapis Dinamik", expanded=True):
        f1, f2, f3, f4 = st.columns(4)
        pilih_tahun = f1.multiselect("Tahun", sorted(df_rekod["Tahun"].astype(int).unique()), default=sorted(df_rekod["Tahun"].astype(int).unique()))
        pilih_bulan = f2.multiselect("Bulan", sorted(df_rekod["Bulan"].dropna().unique()), default=sorted(df_rekod["Bulan"].dropna().unique()))
        pilih_institut = f3.multiselect("Institut", sorted(df_rekod["Institut"].dropna().unique()), default=sorted(df_rekod["Institut"].dropna().unique()))
        pilih_disiplin = f4.multiselect("Disiplin", sorted(df_rekod["Disiplin"].dropna().unique()), default=sorted(df_rekod["Disiplin"].dropna().unique()))

        f5, f6, f7 = st.columns(3)
        pilih_kategori = f5.multiselect("Kategori Ujian", sorted(df_rekod["Kategori_Ujian"].dropna().unique()), default=sorted(df_rekod["Kategori_Ujian"].dropna().unique()))
        pilih_jenis = f6.multiselect("Inhouse / Referred / Outsource", sorted(df_rekod["Jenis_Perkhidmatan"].dropna().unique()), default=sorted(df_rekod["Jenis_Perkhidmatan"].dropna().unique()))
        pilih_ujian = f7.multiselect("Ujian", sorted(df_rekod["Ujian"].dropna().unique()), default=sorted(df_rekod["Ujian"].dropna().unique()))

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

    # Carta Visualisasi (Terbina dalam Streamlit)
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Jumlah Ujian Mengikut Disiplin & Perkhidmatan")
        if not df_papar.empty:
            df_chart_disiplin = df_papar.pivot_table(
                index="Disiplin",
                columns="Jenis_Perkhidmatan",
                values="Jumlah_Ujian",
                aggfunc="sum",
                fill_value=0
            )
            st.bar_chart(df_chart_disiplin)

    with c2:
        st.subheader("Trend Jumlah Ujian Bulanan")
        if not df_papar.empty:
            df_chart_bulan = (
                df_papar.groupby("Bulan", as_index=True)["Jumlah_Ujian"]
                .sum()
                .sort_index()
            )
            st.line_chart(df_chart_bulan)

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
    st.title("Pengurusan Senarai Rujukan Ujian & Institut (Admin)")

    with st.form("borang_rujukan_baru", clear_on_submit=True):
        c1, c2 = st.columns(2)
        disp_baru = c1.text_input("Disiplin")
        kat_baru = c2.text_input("Kategori Ujian")
        ujian_baru = c1.text_input("Nama Ujian")
        inst_baru = c2.text_input("Nama Institut (Pilihan - boleh biar kosong jika tiada institut baru)")

        if st.form_submit_button("Tambah ke Rujukan Ujian", type="primary"):
            if (disp_baru and kat_baru and ujian_baru) or inst_baru:
                baris_rujukan = [
                    disp_baru.strip() if disp_baru else "",
                    kat_baru.strip() if kat_baru else "",
                    ujian_baru.strip() if ujian_baru else "",
                    inst_baru.strip() if inst_baru else ""
                ]
                berjaya, mesej = hantar_baris_baru(TAB_RUJUKAN, baris_rujukan)
                if berjaya:
                    st.cache_data.clear()
                    st.success("Berjaya ditambah ke tab rujukan_ujian!")
                    st.rerun()
                else:
                    st.error(f"Gagal menambah: {mesej}")
            else:
                st.warning("Sila isi maklumat Ujian (Disiplin, Kategori, Nama Ujian) atau Nama Institut.")

    st.subheader("Senarai Rujukan Sedia Ada")
    st.dataframe(df_rujukan, use_container_width=True)
