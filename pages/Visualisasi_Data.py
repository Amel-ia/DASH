import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from scipy.stats import chi2_contingency
from itertools import combinations

# load layout, data, prepdata
from utils.data_source import get_data_source
from utils.prep_data import PrepData
from utils.layout import load_layout
load_layout()

# HYPERLINK DARI MAIN_DASH
# Tombol kembali
st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
if st.button("🏠︎ HOME"):
    st.switch_page("HOME.py")

st.subheader("VISUALISASI DATA")

# CONTOH FORMAT DATA ANOVA
with st.expander("Klik untuk melihat contoh format data VISUALISASI"):
    st.image("assets/format_data_visual.png", caption="Contoh Format Data Visualisasi", width=450)

# =======================
# AMBIL DATA DI DATA_SOURCE & PREP_DATA
# =======================
df = None   # <<< WAJIB inisialisasi dulu

df_raw = get_data_source("visual")

if df_raw is not None:
    df = PrepData.visual(df_raw)

# ======================
# TAMPILKAN DATAs
# ======================
if df is None:
    st.warning("Silakan upload data terlebih dahulu.")
    st.stop()

# ======================
# TAMPILKAN DATA
# ======================
st.success("Data berhasil dimuat")
with st.expander("Klik untuk melihat preview data upload"):
    st.dataframe(df.head(20))

# ======================
# MULAI DASHBOARD
# ======================
all_cols = df.columns.tolist()

time_col = st.selectbox(
    "Pilih Kolom Base Time-Line (rentang data yang digunakan)",
    options=all_cols,
    index=0
)

# =======================
# FILTER DATA (TIME LINE)
# =======================
col_start, col_end = st.columns(2)

if pd.api.types.is_numeric_dtype(df[time_col]):
    min_val = int(df[time_col].min())
    max_val = int(df[time_col].max())
    with col_start:
        start_val = st.number_input("Mulai", value=min_val, min_value=min_val, max_value=max_val)
    with col_end:
        end_val = st.number_input("Selesai", value=max_val, min_value=min_val, max_value=max_val)
    if start_val > end_val:
        st.error("Nilai mulai tidak boleh lebih besar dari nilai selesai.")
        st.stop()
    df_filter = df[(df[time_col] >= start_val) & (df[time_col] <= end_val)].copy()

elif pd.api.types.is_datetime64_any_dtype(df[time_col]):
    min_date = df[time_col].min()
    max_date = df[time_col].max()
    with col_start:
        start_date = st.date_input("Tanggal Mulai", value=min_date, min_value=min_date, max_value=max_date)
    with col_end:
        end_date = st.date_input("Tanggal Selesai", value=max_date, min_value=min_date, max_value=max_date)
    df_filter = df[
        (df[time_col] >= pd.to_datetime(start_date)) &
        (df[time_col] <= pd.to_datetime(end_date))
    ].copy()
else:
    unique_vals = df[time_col].dropna().astype(str).drop_duplicates().tolist()
    with col_start:
        start_val = st.selectbox("Mulai", unique_vals, index=0, key="timeline_start")
    with col_end:
        end_val = st.selectbox("Selesai", unique_vals, index=len(unique_vals) - 1, key="timeline_end")
    start_idx = unique_vals.index(start_val)
    end_idx = unique_vals.index(end_val)
    if start_idx > end_idx:
        start_idx, end_idx = end_idx, start_idx
    allowed_vals = unique_vals[start_idx:end_idx + 1]
    df_filter = df[df[time_col].astype(str).isin(allowed_vals)].copy()

if df_filter.empty:
    st.warning("⚠ Tidak ada data pada rentang yang dipilih.")
    st.stop()

# =======================
# SETTINGAN SIDEBAR: PILIH VARIABEL (FIXED LOGIC)
# =======================
# Definisikan tipe kolom di awal
numeric_cols = df_filter.select_dtypes(include=np.number).columns.tolist()
string_cols = df_filter.select_dtypes(include=["object", "category"]).columns.tolist()

st.sidebar.header("Pilih Variabel KPI & Chart")

# --- KPI 1 & 2 (Hanya jika ada numerik) ---
st.sidebar.markdown("## Metric 1&2 (Sum)")
if len(numeric_cols) > 0:
    # Safe index handling
    idx_kpi2 = 1 if len(numeric_cols) > 1 else 0
    
    kpi_col1 = st.sidebar.selectbox("Metric 1 Sum", numeric_cols, index=0, key="kpi_1")
    kpi_col2 = st.sidebar.selectbox("Metric 2 Sum", numeric_cols, index=idx_kpi2, key="kpi_2")
else:
    st.sidebar.info("Tidak ada kolom numerik untuk Metric Sum.")
    kpi_col1 = None
    kpi_col2 = None

# --- KPI 3 (Persentase) ---
st.sidebar.markdown("## Metric 3 (Persentase)")
persen_col = st.sidebar.selectbox(
    "Pilih Variabel Persentase",
    df_filter.columns,
    key="persentase"
)

is_numeric = pd.api.types.is_numeric_dtype(df_filter[persen_col])
if not is_numeric:
    kategori_opsi = df_filter[persen_col].dropna().unique().tolist()
    if len(kategori_opsi) > 0:
        persen_kategori = st.sidebar.selectbox("Pilih Kategori sebagai Pembilang", kategori_opsi, key="kategori_persen")
    else:
        persen_kategori = None
        st.sidebar.warning("Kolom ini kosong.")
else:
    operator = st.sidebar.selectbox("Pilih Operator", [">", "<", "=", ">=", "<="], key="operator_persen")
    angka_persen = st.sidebar.number_input("Masukkan Nilai", value=0.0, key="angka_persen")

# --- KPI 4 (Rasio) ---
st.sidebar.markdown("## Metric 4 (Rasio)")
if len(numeric_cols) >= 1:
    idx_rasio2 = 1 if len(numeric_cols) > 1 else 0
    rasio_var1 = st.sidebar.selectbox("Variabel Rasio 1 (Pembilang)", numeric_cols, index=0, key="rasio_1")
    rasio_var2 = st.sidebar.selectbox("Variabel Rasio 2 (Penyebut)", numeric_cols, index=idx_rasio2, key="rasio_2")
else:
    st.sidebar.info("Tidak ada kolom numerik untuk Rasio.")
    rasio_var1 = None
    rasio_var2 = None

st.sidebar.markdown("------------------")

# --- Line Chart ---
st.sidebar.markdown("### Chart Line")
x_line = st.sidebar.selectbox("Pilih X (Time / Kategori)", options=all_cols, key="line_x")

if len(numeric_cols) > 0:
    options_y = ["Semua Variabel"] + numeric_cols
    y_line = st.sidebar.multiselect("Pilih Y (Numerik)", options=options_y, key="line_y", default=numeric_cols[0])
    if "Semua Variabel" in y_line:
        y_line = numeric_cols
else:
    y_line = []
    st.sidebar.warning("Tidak ada variabel numerik untuk sumbu Y Line Chart.")

# --- Scatterplot ---
st.sidebar.markdown("### Chart Scatter")
if len(numeric_cols) >= 1:
    idx_scatter2 = 1 if len(numeric_cols) > 1 else 0
    var1 = st.sidebar.selectbox("X Scatter", numeric_cols, index=0, key="scatter1")
    var2 = st.sidebar.selectbox("Y Scatter", numeric_cols, index=idx_scatter2, key="scatter2")
else:
    var1 = None
    var2 = None
    st.sidebar.info("Butuh numerik untuk Scatter.")

# --- Pie Chart ---
st.sidebar.markdown("### Chart Pie")
opsi_kolom_pie = df_filter.select_dtypes(include=["object", "category", "number"]).columns.tolist()
X1 = st.sidebar.selectbox("Pilih Kategori", opsi_kolom_pie, key="pie1")

st.sidebar.markdown("------------------")

# --- Statistika Deskriptif ---
st.sidebar.markdown("### Statistika Deskriptif")
if len(numeric_cols) > 0:
    options_stat = ["Semua Variabel"] + numeric_cols
    selected_col = st.sidebar.multiselect("Pilih Variabel", options=options_stat, key="statdes_select")
    if "Semua Variabel" in selected_col:
        selected_col = numeric_cols
else:
    selected_col = []
    st.sidebar.info("Tidak ada numerik untuk Statistik.")

st.sidebar.markdown("------------------")

# --- Korelasi Pearson ---
st.sidebar.markdown("### Korelasi Variabel Numerik & Kategorik")
st.sidebar.markdown("*Korelasi Pearson (Numerik)*")
if len(numeric_cols) > 0:
    options_corr = ["Semua Variabel"] + numeric_cols
    selected_num = st.sidebar.multiselect("Pilih Variabel (Numerik)", options=options_corr, key="pearson_select")
    if "Semua Variabel" in selected_num:
        selected_num = numeric_cols
else:
    selected_num = []
    st.sidebar.info("Tidak ada numerik untuk Pearson.")

# --- Korelasi Cramer's V ---
st.sidebar.markdown("*Korelasi Cramer's V (kategori)*")
if len(string_cols) > 0:
    selected_col_string = st.sidebar.multiselect(
        "Pilih Variabel (Kategori)",
        options=["Semua Variabel"] + string_cols,
        key="cramer_select"
    )
    if "Semua Variabel" in selected_col_string:
        selected_col_string = string_cols
else:
    selected_col_string = []
    st.sidebar.info("Tidak ada kategorik untuk Cramer's V.")

st.sidebar.markdown("-------------------------------")

# ==================
# JUDUL DASHBOARD
# ==================
st.subheader("Dashboard Interactive")

# =======================
# HITUNG KPI
# =======================
total_data = len(df_filter)

# Metric 3 Logic
if total_data > 0:
    if not is_numeric and 'persen_kategori' in locals() and persen_kategori is not None:
        pembilang = df_filter[df_filter[persen_col] == persen_kategori].shape[0]
    elif is_numeric:
        if operator == ">": pembilang = df_filter[df_filter[persen_col] > angka_persen].shape[0]
        elif operator == "<": pembilang = df_filter[df_filter[persen_col] < angka_persen].shape[0]
        elif operator == "=": pembilang = df_filter[df_filter[persen_col] == angka_persen].shape[0]
        elif operator == ">=": pembilang = df_filter[df_filter[persen_col] >= angka_persen].shape[0]
        elif operator == "<=": pembilang = df_filter[df_filter[persen_col] <= angka_persen].shape[0]
        else: pembilang = 0
    else:
        pembilang = 0
    persentase = (pembilang / total_data) * 100
else:
    pembilang = 0
    persentase = 0

# Metric 4 Logic
if rasio_var1 and rasio_var2:
    sum1 = df_filter[rasio_var1].sum()
    sum2 = df_filter[rasio_var2].sum()
    rasio_value = sum1 / sum2 if sum2 != 0 else 0
else:
    sum1, sum2, rasio_value = 0, 0, 0

# =======================
# TAMPILAN KPI CARD
# =======================
st.markdown("""
<style>
.kpi-card {background-color:#f6ffbc; padding:8px 14px; border-radius:8px; margin-bottom:10px; box-shadow: 0 8px 20px rgba(0,0,0,0.3);}
.kpi-title {font-size:12px; font-weight:600;}
.kpi-value {font-size:30px; font-weight:700; margin-top:4px;}
.kpi-card:hover {transform: translateY(-4px);}
</style>
""", unsafe_allow_html=True)

k1, k2, k3, k4 = st.columns(4, gap="small")

with k1:
    if kpi_col1:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>{kpi_col1}</div><div class='kpi-value'>{df_filter[kpi_col1].sum():,.0f}</div></div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>Metric 1</div><div class='kpi-value'>N/A</div></div>", unsafe_allow_html=True)

with k2:
    if kpi_col2:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>{kpi_col2}</div><div class='kpi-value'>{df_filter[kpi_col2].sum():,.0f}</div></div>", unsafe_allow_html=True)
    else:
        st.markdown(f"<div class='kpi-card'><div class='kpi-title'>Metric 2</div><div class='kpi-value'>N/A</div></div>", unsafe_allow_html=True)

with k3:
    st.markdown(f"""
                <div class='kpi-card'>
                <div class='kpi-title'>persentase {persen_col}</div>
                <div class='kpi-value'>{persentase:.2f}%</div>
                <div style='font-size:14px'>({pembilang} dari {total_data})</div>
                </div>""", unsafe_allow_html=True)

with k4:
    if rasio_var1 and rasio_var2:
        st.markdown(f"""
            <div class='kpi-card'>
                <div class='kpi-title'>Rasio {rasio_var1} / {rasio_var2}</div>
                <div class='kpi-value'>{rasio_value:.2f}</div>
                <div style='font-size:14px'>{sum1:,.0f} : {sum2:,.0f}</div>
            </div>""", unsafe_allow_html=True)
    else:
         st.markdown(f"<div class='kpi-card'><div class='kpi-title'>Rasio</div><div class='kpi-value'>N/A</div></div>", unsafe_allow_html=True)

st.markdown("-------------------------------------------")

# =======================
# CHARTS
# =======================
kol1, kol2, kol3 = st.columns(3, gap="small")

# Line Chart
with kol1:
    st.markdown("*Line Chart*")
    if len(y_line) > 0:
        y_vars = [v for v in y_line if v is not None]
        title_line_lc = "Line Chart of " + ", ".join(y_vars)
        
        fig_left = px.line(df_filter, x=x_line, y=y_vars, markers=True,
                           color_discrete_sequence=["#066D6D", "#B37100", "#00d6d6"])
        fig_left.update_layout(height=500, plot_bgcolor="#f6ffbc", paper_bgcolor="#f6ffbc",
                               margin=dict(l=20, r=20, t=40, b=20), legend=dict(orientation="h", y=1.02),
                               title=dict(text=title_line_lc, x=0.5, xanchor="center", font=dict(size=12, color="#242424")))
        fig_left.update_xaxes(showgrid=True, gridcolor="#9EB7E7")
        fig_left.update_yaxes(showgrid=True, gridcolor="#9EB7E7")
        st.plotly_chart(fig_left, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("Pilih variabel Y numerik di sidebar.")

# Scatterplot
with kol2:
    st.markdown("*Scatterplot*")
    if var1 and var2:
        title_line_scp = f"Scatterplot of {var1}, {var2}"
        fig_right = px.scatter(df_filter, x=var1, y=var2, size_max=10,
                               color_discrete_sequence=["#711bff", "#74e107", "#ffa600"])
        fig_right.update_layout(height=500, plot_bgcolor="#f6ffbc", paper_bgcolor="#f6ffbc",
                                margin=dict(l=20, r=20, t=40, b=20),
                                title=dict(text=title_line_scp, x=0.5, xanchor="center", font=dict(size=12, color="#242424")))
        fig_right.update_xaxes(showgrid=True, gridcolor="#9EB7E7")
        fig_right.update_yaxes(showgrid=True, gridcolor="#9EB7E7")
        st.plotly_chart(fig_right, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("Butuh minimal 2 kolom numerik.")

# Pie Chart
with kol3:
    st.markdown("*Pie Chart*")
    title_pie = f"Pie Chart of {X1}"
    pie_data = df_filter[X1].value_counts().reset_index()
    pie_data.columns = [X1, "JUMLAH"]
    
    fig_pie = px.pie(pie_data, names=X1, values="JUMLAH", hole=0,
                     color_discrete_sequence=["#DE1A58","#FFD41D", "#45B8E6","#96FA68", "#74e107", "#F16D34", "#FF986A", "#B8DB80", "#85409D"])
    fig_pie.update_traces(textinfo="percent+label", textfont_size=12)
    fig_pie.update_layout(height=500, title=dict(text=title_pie, x=0.5, xanchor="center", font=dict(size=12)),
                          plot_bgcolor="#f6ffbc", paper_bgcolor="#f6ffbc", margin=dict(l=20, r=20, t=50, b=20))
    st.plotly_chart(fig_pie, use_container_width=True, config={"displayModeBar": False})

# =======================
# STATISTIK DESKRIPTIF
# =======================
st.markdown("*Statistika Deskriptif*")
if "selected_col" in locals() and len(selected_col) > 0:
    stat_desc = df_filter[selected_col].describe().T
    stat_desc["Varians"] = df_filter[selected_col].var()
    stat_desc = stat_desc.reset_index().rename(columns={'index': "Variabel"})
    st.dataframe(stat_desc, use_container_width=True)
else:
    st.info("Pilih minimal 1 variabel numerik di sidebar.")

st.markdown("-------------------------------------------")

# =======================
# KORELASI
# =======================
def check_same_rows(df, vars_list):
    df_selected = df[vars_list]
    df_clean = df_selected.dropna()
    if df_clean.shape[0] == 0:
        st.warning("⚠️ Tidak ada baris data lengkap untuk variabel yang dipilih.")
        return False
    if df_clean.shape[0] < df_selected.shape[0]:
        st.warning("⚠️ Terdapat missing value, analisis menggunakan data valid saja.")
    return True

coll1, coll2 = st.columns(2, gap="small")

# PEARSON
with coll1:
    st.markdown("*Korelasi Pearson (Numerik)*")
    heatmap_vars = selected_num if "selected_num" in locals() else []
    
    if len(heatmap_vars) >= 2:
        if check_same_rows(df_filter, heatmap_vars):
            title_heatmap = "Pairwise Pearson Heatmap"
            short_labels = {var: f"X{i+1}" for i, var in enumerate(heatmap_vars)}
            df_temp = df_filter[heatmap_vars].dropna().rename(columns=short_labels)
            corr = df_temp.corr(method="pearson")
            
            fig_heat = px.imshow(corr, text_auto=".2f", color_continuous_scale="YlGnBu", aspect="equal")
            fig_heat.update_layout(height=500, title=dict(text=title_heatmap, x=0.5), plot_bgcolor="#f6ffbc", paper_bgcolor="#f6ffbc")
            st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})
            
            st.markdown("<p style='font-size:11px; margin-bottom:3px'><b>Keterangan Variabel</b></p>", unsafe_allow_html=True)
            for original, short in short_labels.items():
                st.markdown(f"<p style='font-size:10px; line-height:1.1;'>{short} = {original}</p>", unsafe_allow_html=True)
    else:
        st.info("Pilih minimal 2 variabel numerik.")

# CRAMER'S V
with coll2:
    st.markdown("*Cramer's V (Kategorik)*")
    heatmap_vars_string = selected_col_string if "selected_col_string" in locals() else []
    
    if len(heatmap_vars_string) >= 2:
        if check_same_rows(df_filter, heatmap_vars_string):
            title_heatmap1 = "Pairwise Cramer's V Heatmap"
            short_labels = {var: f"X{i+1}" for i, var in enumerate(heatmap_vars_string)}
            df_temp = df_filter[heatmap_vars_string].dropna().rename(columns=short_labels)
            n = len(short_labels)
            
            cramer_matrix = pd.DataFrame(np.zeros((n, n)), index=short_labels.values(), columns=short_labels.values())
            pvalue_matrix = pd.DataFrame(np.ones((n, n)), index=short_labels.values(), columns=short_labels.values())
            
            for v1, v2 in combinations(short_labels.values(), 2):
                contingency = pd.crosstab(df_temp[v1].fillna("Missing"), df_temp[v2].fillna("Missing"))
                if contingency.shape[0] > 1 and contingency.shape[1] > 1:
                    chi2, p, dof, expected = chi2_contingency(contingency)
                    n_obs = contingency.sum().sum()
                    k = min(contingency.shape)
                    cramer_v = np.sqrt(chi2 / (n_obs * (k - 1)))
                else:
                    cramer_v = 0
                    p = 1
                cramer_matrix.loc[v1, v2] = cramer_v
                cramer_matrix.loc[v2, v1] = cramer_v
                pvalue_matrix.loc[v1, v2] = p
                pvalue_matrix.loc[v2, v1] = p
            
            np.fill_diagonal(cramer_matrix.values, 1)
            np.fill_diagonal(pvalue_matrix.values, 0)
            
            fig_heat = px.imshow(cramer_matrix, text_auto=".2f", color_continuous_scale="YlGnBu", aspect="equal")
            fig_heat.update_layout(height=500, title=dict(text=title_heatmap1, x=0.5), plot_bgcolor="#f6ffbc", paper_bgcolor="#f6ffbc")
            st.plotly_chart(fig_heat, use_container_width=True, config={"displayModeBar": False})
            
            if st.button("Tampilkan p-value Chi-Square Test"):
                fig_p = px.imshow(pvalue_matrix, text_auto=".3f", color_continuous_scale="Purples_r", zmin=0, zmax=1, aspect="equal")
                fig_p.update_layout(height=500, title="Chi-Square Test p-value", plot_bgcolor="#f6ffbc", paper_bgcolor="#f6ffbc")
                st.plotly_chart(fig_p, use_container_width=True, config={"displayModeBar": False})
                st.caption("Semakin gelap warna maka semakin signifikan (p-value<0.05)")
            
            st.markdown("<p style='font-size:11px; margin-bottom:3px'><b>Keterangan Variabel</b></p>", unsafe_allow_html=True)
            for original, short in short_labels.items():
                st.markdown(f"<p style='font-size:10px; line-height:1.1;'>{short} = {original}</p>", unsafe_allow_html=True)
    else:
        st.info("Pilih minimal 2 variabel kategorik.")

st.markdown("-------------------------------------------")