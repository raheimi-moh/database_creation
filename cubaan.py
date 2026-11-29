import io  # Tambah di bahagian paling atas bersama import lain

# ... (Di bahagian Menu Navigasi Sisi, tambah "Laporan Rasmi KKM")
pilihan_menu = ["Input Data Bulanan", "Dashboard Beban Kerja", "Laporan Rasmi KKM"]
if st.session_state.role == "admin":
    pilihan_menu.append("Urus Rujukan Ujian (Admin)")

# ==========================================
# HALAMAN 4: JANA LAPORAN FORMAT RASMI KKM
# ==========================================
elif menu == "Laporan Rasmi KKM":
    st.title("Pathology Services - Report of Laboratory Workload")

    if df_rekod.empty:
        st.warning("Tiada data ditemui dalam pangkalan data.")
        st.stop()

    # 1. Penapis Kepala Laporan (Header Borang KKM)
    c_h1, c_h2, c_h3 = st.columns(3)
    pilih_tahun_kkm = c_h1.selectbox("YEAR", sorted(df_rekod["Tahun"].astype(int).unique(), reverse=True))
    pilih_inst_kkm = c_h2.selectbox("INSTITUTION", sorted(df_rekod["Institut"].dropna().unique()))
    pilih_disp_kkm = c_h3.selectbox("REPORT OF LABORATORY WORKLOAD (Disiplin)", sorted(df_rekod["Disiplin"].dropna().unique()))

    df_kkm = df_rekod[
        (df_rekod["Tahun"].astype(int) == int(pilih_tahun_kkm)) &
        (df_rekod["Institut"] == pilih_inst_kkm) &
        (df_rekod["Disiplin"] == pilih_disp_kkm)
    ].copy()

    # Senarai 12 bulan standard mengikut turutan borang KKM
    senarai_12_bulan = [
        "01 - Januari", "02 - Februari", "03 - Mac", "04 - April",
        "05 - Mei", "06 - Jun", "07 - Julai", "08 - Ogos",
        "09 - September", "10 - Oktober", "11 - November", "12 - Disember"
    ]

    # Asingkan rekod Inhouse vs Referred vs Outsource
    df_inhouse = df_kkm[df_kkm["Jenis_Perkhidmatan"] == "Inhouse"]
    df_referred = df_kkm[df_kkm["Jenis_Perkhidmatan"] == "Referred"]
    df_outsource = df_kkm[df_kkm["Jenis_Perkhidmatan"] == "Outsource"]

    # Bina Jadual Pivot mengikut Kategori_Ujian (Bacteriology, Mycobacteriology, Mycology, dll.)
    piv_spec = df_inhouse.pivot_table(
        index="Bulan", columns="Kategori_Ujian", values="Jumlah_Specimen", aggfunc="sum", fill_value=0
    ).reindex(senarai_12_bulan, fill_value=0)

    piv_test = df_inhouse.pivot_table(
        index="Bulan", columns="Kategori_Ujian", values="Jumlah_Ujian", aggfunc="sum", fill_value=0
    ).reindex(senarai_12_bulan, fill_value=0)

    # Susun lajur bersebelahan: [Kategori - Specimens] & [Kategori - Tests]
    jadual_akhir = pd.DataFrame(index=senarai_12_bulan)
    for kat in sorted(df_kkm["Kategori_Ujian"].dropna().unique()):
        jadual_akhir[f"{kat} (Specimens)"] = piv_spec[kat] if kat in piv_spec.columns else 0
        jadual_akhir[f"{kat} (Tests)"] = piv_test[kat] if kat in piv_test.columns else 0

    # Lajur Jumlah In-House, Referred & Outsourced (seperti bahagian kanan borang)
    jadual_akhir["Total Specimens In-House"] = piv_spec.sum(axis=1)
    jadual_akhir["Total Tests In-House"] = piv_test.sum(axis=1)
    jadual_akhir["Total Specimens (Referred)"] = (
        df_referred.groupby("Bulan")["Jumlah_Specimen"].sum().reindex(senarai_12_bulan, fill_value=0)
    )
    jadual_akhir["Total Specimens (Outsourced)"] = (
        df_outsource.groupby("Bulan")["Jumlah_Specimen"].sum().reindex(senarai_12_bulan, fill_value=0)
    )

    # Tambah Baris GRAND TOTAL di bahagian bawah
    grand_total = pd.DataFrame(jadual_akhir.sum(axis=0)).T
    grand_total.index = ["GRAND TOTAL"]
    jadual_paparan = pd.concat([jadual_akhir, grand_total])

    st.markdown(f"**INSTITUTION:** {pilih_inst_kkm} | **DISCIPLINE:** {pilih_disp_kkm} | **YEAR:** {pilih_tahun_kkm}")
    st.dataframe(jadual_paparan, use_container_width=True)

    # Butang Muat Turun Excel (.xlsx) dengan Tajuk Rasmi KKM
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        jadual_paparan.to_excel(writer, sheet_name="Workload_Report", startrow=6)
        ws = writer.sheets["Workload_Report"]
        ws["A1"] = "PATHOLOGY SERVICES - MINISTRY OF HEALTH, MALAYSIA"
        ws["A2"] = f"REPORT OF LABORATORY WORKLOAD : {pilih_disp_kkm}"
        ws["A3"] = f"YEAR : {pilih_tahun_kkm}"
        ws["A4"] = f"INSTITUTION : {pilih_inst_kkm}"

    st.download_button(
        label="Muat Turun Laporan Format KKM (.xlsx)",
        data=output.getvalue(),
        file_name=f"Laporan_KKM_{pilih_disp_kkm}_{pilih_tahun_kkm}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary"
    )