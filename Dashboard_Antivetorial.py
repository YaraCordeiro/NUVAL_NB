import datetime
import os
import unicodedata
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------
# 1. CONFIGURAÇÃO DA PÁGINA E ESTILOS (LIGHT MODE)
# ----------------------------------------------------
st.set_page_config(
    page_title="Painel Antivetorial",
    layout="wide",
)

# Paleta de Cores Especificada
HEX_PRIMARY = "#E84A27"    # Laranja
HEX_SECONDARY = "#8C1D40"  # Vinho
HEX_TEXT = "#2C3E50"       # Cinza Escuro
HEX_BG = "#F4F6F9"         # Cinza Claro
HEX_ACCENT = "#FFFFFF"     # Fundo dos Cards
PLOT_BG = "#FFFFFF"

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {HEX_BG};
        color: {HEX_TEXT};
    }}
    
    /* Tipografia global em negrito */
    html, body, [class*="css"], h1, h2, h3, h4, h5, h6, p, div, span, label {{
        font-weight: 700 !important;
        color: {HEX_TEXT};
    }}

    .metric-card {{
        background-color: {HEX_ACCENT};
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #E0E0E0;
        text-align: center;
        box-shadow: 2px 2px 8px rgba(0,0,0,0.05);
        margin-bottom: 15px;
    }}
    .metric-number {{
        font-size: 30px;
        font-weight: 900 !important;
        color: {HEX_PRIMARY};
        margin-bottom: 5px;
    }}
    .metric-label {{
        font-size: 14px;
        font-weight: 800 !important;
        color: {HEX_TEXT};
    }}
    
    /* Classificações de Risco */
    .badge-satisfatorio {{
        background-color: #28a745;
        color: white !important;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 13px;
        display: inline-block;
        margin-top: 5px;
    }}
    .badge-alerta {{
        background-color: #ffc107;
        color: #212529 !important;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 13px;
        display: inline-block;
        margin-top: 5px;
    }}
    .badge-risco {{
        background-color: #dc3545;
        color: white !important;
        padding: 4px 12px;
        border-radius: 12px;
        font-size: 13px;
        display: inline-block;
        margin-top: 5px;
    }}
    
    .stButton>button {{
        font-weight: bold !important;
    }}
    </style>
""",
    unsafe_allow_html=True,
)

# Cabeçalho Institucional
st.markdown(
    f"""
    <div style="text-align: center; color: {HEX_TEXT}; line-height: 1.25; margin-top: -35px; margin-bottom: 15px;">
        <span style="font-size: 14px; font-weight: 900; display: block; letter-spacing: 0.3px;">GOVERNO DO DISTRITO FEDERAL</span>
        <span style="font-size: 13px; font-weight: 800; display: block;">Secretaria de Estado de Saúde do Distrito Federal</span>
        <span style="font-size: 12px; font-weight: 800; display: block;">Subsecretaria de Vigilância em Saúde</span>
        <span style="font-size: 12px; font-weight: 800; display: block;">Diretoria de Vigilância Ambiental em Saúde</span>
    </div>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------
# 2. CARREGAMENTO E OTIMIZAÇÃO DOS DADOS
# ----------------------------------------------------
DIRETORIO_SCRIPT = os.path.dirname(os.path.abspath(__file__))

def normalizar_chave(texto):
    """Remove acentos apenas para busca de chaves internas mantendo o texto original intacto."""
    if not isinstance(texto, str):
        return ""
    nfkd = unicodedata.normalize('NFKD', texto)
    return "".join([c for c in nfkd if not unicodedata.combining(c)]).lower().replace('\ufeff', '').strip()

def formatar_numero_br(valor, casas=0, eh_porcentagem=False):
    if pd.isna(valor) or np.isinf(valor):
        return "0%" if eh_porcentagem else "0"
    if casas == 0:
        val_str = f"{int(round(valor)):,}".replace(",", ".")
    else:
        val_str = f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{val_str}%" if eh_porcentagem else val_str

def classificar_iip(valor):
    if valor < 1.0:
        return '<span class="badge-satisfatorio">Satisfatório</span>'
    elif 1.0 <= valor <= 3.9:
        return '<span class="badge-alerta">Alerta</span>'
    else:
        return '<span class="badge-risco">Risco</span>'

@st.cache_data(ttl="15m")
def carregar_dados():
    arquivos_pasta = os.listdir(DIRETORIO_SCRIPT)
    
    arquivo_parquet = next((f for f in arquivos_pasta if f.endswith(".parquet")), None)
    arquivo_csv = next((f for f in arquivos_pasta if f.endswith(".csv")), None)

    df = None

    if arquivo_parquet:
        caminho_p = os.path.join(DIRETORIO_SCRIPT, arquivo_parquet)
        try:
            df = pd.read_parquet(caminho_p)
        except Exception as e:
            df = None

    if (df is None or df.empty) and arquivo_csv:
        caminho_c = os.path.join(DIRETORIO_SCRIPT, arquivo_csv)
        for sep in [";", ","]:
            for enc in ["utf-8-sig", "latin1", "cp1252"]:
                try:
                    df = pd.read_csv(caminho_c, sep=sep, encoding=enc, low_memory=False)
                    if len(df.columns) > 1:
                        break
                except Exception:
                    continue
            if df is not None and len(df.columns) > 1:
                break

    if df is None or df.empty:
        st.error(f"❌ Nenhum arquivo com dados (.parquet ou .csv) foi lido com sucesso.")
        st.info(f"Arquivos na pasta: {arquivos_pasta}")
        return pd.DataFrame()

    # Mapeamento dinâmico e flexível de colunas
    mapa_colunas = {normalizar_chave(col): col for col in df.columns}

    def buscar_col(termos):
        for t in termos:
            t_norm = normalizar_chave(t)
            if t_norm in mapa_colunas:
                return mapa_colunas[t_norm]
            # Busca por substring caso o nome exacto divirja
            for k_norm, col_orig in mapa_colunas.items():
                if t_norm in k_norm:
                    return col_orig
        return None

    # Mapeamento das colunas textuais principais
    col_dt = buscar_col(["Data do evento", "Data", "dt_evento"])
    col_se = buscar_col(["Semana epidemiologica", "Semana", "SE"])
    col_nurv = buscar_col(["Nucleo de Vigilancia", "Nucleo", "NURV"])
    col_ra = buscar_col(["Regiao Administrativa", "Regiao", "RA"])
    col_ativ = buscar_col(["Atividade"])
    col_ag = buscar_col(["Agente"])

    df["dt_evento"] = pd.to_datetime(df[col_dt], errors="coerce", dayfirst=True) if col_dt else pd.NaT
    df["Semana epidemiológica"] = df[col_se].astype(str) if col_se else "N/A"
    df["Núcleo de Vigilância"] = df[col_nurv].fillna("Não Informado").astype(str) if col_nurv else "Não Informado"
    df["Região Administrativa"] = df[col_ra].fillna("Não Informado").astype(str) if col_ra else "Não Informado"
    df["Atividade"] = df[col_ativ].fillna("Não Informado").astype(str) if col_ativ else "Não Informado"
    df["Agente"] = df[col_ag].fillna("Não Informado").astype(str) if col_ag else "Não Informado"

    # Mapeamento e vetorização das colunas numéricas
    cols_num_alvo = [
        ("Imóveis Positivos", ["Imoveis Positivos"]),
        ("Total Inspecionados", ["Total Inspecionados"]),
        ("Total Dep. Pos. Ae aeg.", ["Total Dep. Pos. Ae aeg", "Total Dep Pos Ae aeg"]),
        ("% Pend. Agente", ["% Pend. Agente", "Pend. Agente %"]),
        ("Dep. A1 Pos. Ae aeg.", ["Dep. A1 Pos. Ae aeg"]),
        ("Dep. A2 Pos. Ae aeg.", ["Dep. A2 Pos. Ae aeg"]),
        ("Dep. B Pos. Ae aeg.", ["Dep. B Pos. Ae aeg"]),
        ("Dep. C Pos. Ae aeg.", ["Dep. C Pos. Ae aeg"]),
        ("Dep. D1 Pos. Ae aeg.", ["Dep. D1 Pos. Ae aeg"]),
        ("Dep. D2 Pos. Ae aeg.", ["Dep. D2 Pos. Ae aeg"]),
        ("Dep. E Pos. Ae aeg.", ["Dep. E Pos. Ae aeg"]),
        ("Imov. Fech.", ["Imov. Fech", "Imoveis Fechados"]),
        ("Imov. Recus.", ["Imov. Recus", "Imoveis Recusados"]),
        ("Imov. Recup.", ["Imov. Recup", "Imoveis Recuperados"]),
        ("Dep. A1 Insp.", ["Dep. A1 Insp"]),
        ("Dep. A2 Insp.", ["Dep. A2 Insp"]),
        ("Dep. B Insp.", ["Dep. B Insp"]),
        ("Dep. C Insp.", ["Dep. C Insp"]),
        ("Dep. D1 Insp.", ["Dep. D1 Insp"]),
        ("Dep. D2 Insp.", ["Dep. D2 Insp"]),
        ("Dep. E Insp.", ["Dep. E Insp"]),
        ("Dep. Pos. outros culicídeos", ["Dep. Pos. outros culicideos"]),
        ("Pend. Agente", ["Pend. Agente"]),
        ("Total Imóveis", ["Total Imoveis"]),
        ("Imov. Pos. outros culicídeos", ["Imov. Pos. outros culicideos"]),
        ("Imov. Trat.", ["Imov. Trat"]),
        ("Dep. Trat.", ["Dep. Trat"]),
        ("Dep. Eliminados", ["Dep. Eliminados"]),
        ("Total Imov. PE Trat.", ["Total Imov. PE Trat"]),
        ("Imov. PE", ["Imov. PE"])
    ]

    for nome_std, buscas in cols_num_alvo:
        c_orig = buscar_col(buscas)
        if c_orig:
            # Converte com segurança para float substituindo vírgula por ponto
            df[nome_std] = pd.to_numeric(
                df[c_orig].astype(str).str.replace(",", "."), errors="coerce"
            ).fillna(0.0)
        else:
            df[nome_std] = 0.0

    return df

df_raw = carregar_dados()
df = df_raw.copy()

# ----------------------------------------------------
# 3. TÍTULO, BOTÕES DE AÇÃO E FILTROS COMPACTOS
# ----------------------------------------------------
st.title("Painel Antivetorial")

col_b1, col_b2, col_b3 = st.columns([2, 1, 1])

with col_b2:
    if st.button("🔄 Atualizar Dados", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

with col_b3:
    csv_filtrado = df.to_csv(index=False, sep=";", encoding="utf-8-sig")
    st.download_button(
        label="📥 Exportar Dados (CSV)",
        data=csv_filtrado,
        file_name="Dados_Filtrados_Antivetorial.csv",
        mime="text/csv",
        use_container_width=True,
    )

st.markdown("---")

# Filtros Temporais (Inicia por padrão no ano atual)
ano_atual = datetime.datetime.now().year
dt_ini_padrao = datetime.date(ano_atual, 1, 1)
dt_fim_padrao = datetime.date(ano_atual, 12, 31)

for k in ["f_dt_ini", "f_dt_fim", "f_se", "f_nurv", "f_ra", "f_ativ", "f_ag"]:
    if k not in st.session_state:
        if k == "f_dt_ini": st.session_state[k] = dt_ini_padrao
        elif k == "f_dt_fim": st.session_state[k] = dt_fim_padrao
        else: st.session_state[k] = []

def limpar_filtros():
    st.session_state["f_dt_ini"] = dt_ini_padrao
    st.session_state["f_dt_fim"] = dt_fim_padrao
    for k in ["f_se", "f_nurv", "f_ra", "f_ativ", "f_ag"]:
        st.session_state[k] = []

with st.expander("🔍 FILTROS DE PESQUISA", expanded=True):
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    
    with c1:
        dt_ini = st.date_input("De (Data do Evento)", value=st.session_state["f_dt_ini"], format="DD/MM/YYYY")
    with c2:
        dt_fim = st.date_input("Até (Data do Evento)", value=st.session_state["f_dt_fim"], format="DD/MM/YYYY")
    with c3:
        opts = sorted([x for x in df_raw["Semana epidemiológica"].dropna().unique() if x != "N/A"]) if "Semana epidemiológica" in df_raw.columns else []
        sel_se = st.multiselect("Semana epidemiológica", opts, key="f_se")
    with c4:
        opts = sorted([x for x in df_raw["Núcleo de Vigilância"].dropna().unique() if x != "Não Informado"]) if "Núcleo de Vigilância" in df_raw.columns else []
        sel_nurv = st.multiselect("Núcleo de Vigilância", opts, key="f_nurv")
    with c5:
        opts = sorted([x for x in df_raw["Região Administrativa"].dropna().unique() if x != "Não Informado"]) if "Região Administrativa" in df_raw.columns else []
        sel_ra = st.multiselect("Região Administrativa", opts, key="f_ra")
    with c6:
        opts = sorted([x for x in df_raw["Atividade"].dropna().unique() if x != "Não Informado"]) if "Atividade" in df_raw.columns else []
        sel_ativ = st.multiselect("Atividade", opts, key="f_ativ")

    c_ag1, c_ag2 = st.columns([5, 1])
    with c_ag1:
        opts = sorted([x for x in df_raw["Agente"].dropna().unique() if x != "Não Informado"]) if "Agente" in df_raw.columns else []
        sel_ag = st.multiselect("Agente", opts, key="f_ag")
    with c_ag2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.button("🧹 Limpar Todos os Filtros", on_click=limpar_filtros, use_container_width=True)

# Aplicação dos Filtros
if len(df) > 0:
    mask = pd.Series(True, index=df.index)
    if "dt_evento" in df.columns and df["dt_evento"].notna().any():
        mask &= (df["dt_evento"].dt.date >= dt_ini) & (df["dt_evento"].dt.date <= dt_fim)
    if st.session_state["f_se"]: mask &= df["Semana epidemiológica"].isin(st.session_state["f_se"])
    if st.session_state["f_nurv"]: mask &= df["Núcleo de Vigilância"].isin(st.session_state["f_nurv"])
    if st.session_state["f_ra"]: mask &= df["Região Administrativa"].isin(st.session_state["f_ra"])
    if st.session_state["f_ativ"]: mask &= df["Atividade"].isin(st.session_state["f_ativ"])
    if st.session_state["f_ag"]: mask &= df["Agente"].isin(st.session_state["f_ag"])
    df = df[mask]

st.markdown("---")

# ----------------------------------------------------
# 4. SEÇÃO: ÍNDICES
# ----------------------------------------------------
st.header("ÍNDICES")

col_ind_esq, col_ind_dir = st.columns([1, 2])

with col_ind_esq:
    tot_insp = df["Total Inspecionados"].sum() if "Total Inspecionados" in df.columns else 0
    tot_pos = df["Imóveis Positivos"].sum() if "Imóveis Positivos" in df.columns else 0
    iip_val = (tot_pos / tot_insp * 100) if tot_insp > 0 else 0.0
    
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Índice de Infestação Predial (IIP)</div>
            <div class="metric-number">{formatar_numero_br(iip_val, casas=2, eh_porcentagem=True)}</div>
            <div>{classificar_iip(iip_val)}</div>
        </div>
    """, unsafe_allow_html=True)
    
    tot_dep_pos = df["Total Dep. Pos. Ae aeg."].sum() if "Total Dep. Pos. Ae aeg." in df.columns else 0
    ib_val = (tot_dep_pos / tot_insp * 100) if tot_insp > 0 else 0.0
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Índice de Breteau (IB)</div>
            <div class="metric-number">{formatar_numero_br(ib_val, casas=2, eh_porcentagem=False)}</div>
        </div>
    """, unsafe_allow_html=True)

    media_visita_agente = df.groupby("Agente")["% Pend. Agente"].mean().mean() if len(df) > 0 and "Agente" in df.columns else 0.0
    if pd.isna(media_visita_agente): media_visita_agente = 0.0

    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Média de visita por agente</div>
            <div class="metric-number">{formatar_numero_br(media_visita_agente, casas=2, eh_porcentagem=False)}</div>
        </div>
    """, unsafe_allow_html=True)

with col_ind_dir:
    dep_cols_itr = [
        ("Dep. A1 Pos. Ae aeg.", "A1 Caixa d'água (depósitos elevados)"),
        ("Dep. A2 Pos. Ae aeg.", "A2 Depósitos ao nível do solo (consumo doméstico)"),
        ("Dep. B Pos. Ae aeg.", "B Depósitos móveis"),
        ("Dep. C Pos. Ae aeg.", "C Depósitos fixos"),
        ("Dep. D1 Pos. Ae aeg.", "D1 Pneus e outros materiais rodantes"),
        ("Dep. D2 Pos. Ae aeg.", "D2 Lixo, sucatas e entulho"),
        ("Dep. E Pos. Ae aeg.", "E Depósitos naturais")
    ]
    
    den_itr = df["Total Dep. Pos. Ae aeg."].sum() if "Total Dep. Pos. Ae aeg." in df.columns else 0
    itr_data = []
    for col_k, label_v in dep_cols_itr:
        val_k = df[col_k].sum() if col_k in df.columns else 0
        pct_itr = (val_k / den_itr * 100) if den_itr > 0 else 0.0
        itr_data.append({"Tipo": label_v, "Porcentagem": pct_itr})
        
    df_itr = pd.DataFrame(itr_data)
    df_itr["Texto"] = df_itr["Porcentagem"].apply(lambda x: formatar_numero_br(x, casas=2, eh_porcentagem=True))
    
    fig_itr = px.bar(
        df_itr, x="Porcentagem", y="Tipo", orientation="h", text="Texto",
        title="Índice por tipo de depósito (ITR)", color_discrete_sequence=[HEX_PRIMARY]
    )
    fig_itr.update_layout(
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
        yaxis=dict(autorange="reversed")
    )
    st.plotly_chart(fig_itr, use_container_width=True)

st.markdown("---")

# ----------------------------------------------------
# 5. SEÇÃO: VISÃO GERAL
# ----------------------------------------------------
st.header("VISÃO GERAL")

col_vg1, col_vg2 = st.columns(2)

with col_vg1:
    if "Semana epidemiológica" in df.columns and len(df) > 0:
        df_se_insp = df.groupby("Semana epidemiológica")["Total Inspecionados"].sum().reset_index()
        fig_se1 = px.bar(
            df_se_insp, x="Semana epidemiológica", y="Total Inspecionados",
            title="Imóveis inspecionados por semana epidemiológica", color_discrete_sequence=[HEX_PRIMARY]
        )
        fig_se1.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"))
        st.plotly_chart(fig_se1, use_container_width=True)

with col_vg2:
    if "Semana epidemiológica" in df.columns and len(df) > 0:
        df_se_iip = df.groupby("Semana epidemiológica").agg({"Imóveis Positivos": "sum", "Total Inspecionados": "sum"}).reset_index()
        df_se_iip["IIP"] = np.where(df_se_iip["Total Inspecionados"] > 0, (df_se_iip["Imóveis Positivos"] / df_se_iip["Total Inspecionados"]) * 100, 0.0)
        
        fig_se2 = px.bar(
            df_se_iip, x="Semana epidemiológica", y="IIP",
            title="IIP por semana epidemiológica (%)", color_discrete_sequence=[HEX_SECONDARY]
        )
        fig_se2.add_hline(y=1.0, line_dash="dash", line_color="green", annotation_text="Satisfatório (1%)")
        fig_se2.add_hline(y=4.0, line_dash="dash", line_color="red", annotation_text="Risco (4%)")
        fig_se2.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"))
        st.plotly_chart(fig_se2, use_container_width=True)

col_vg3, col_vg4 = st.columns(2)

with col_vg3:
    sit_map = [
        ("Total Inspecionados", "Inspecionados"),
        ("Imov. Fech.", "Fechados"),
        ("Imov. Recus.", "Recusados"),
        ("Imov. Recup.", "Recuperados")
    ]
    df_sit = pd.DataFrame([{"Situação": label, "Total": df[col].sum() if col in df.columns else 0} for col, label in sit_map]).sort_values(by="Total", ascending=False)
    df_sit["Texto"] = df_sit["Total"].apply(formatar_numero_br)
    
    fig_sit = px.bar(
        df_sit, x="Total", y="Situação", orientation="h", text="Texto",
        title="Situação dos imóveis visitados", color_discrete_sequence=[HEX_PRIMARY]
    )
    fig_sit.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_sit, use_container_width=True)

with col_vg4:
    dep_insp_ordem = [
        ("Dep. A1 Insp.", "A1 Caixa d'água (depósitos elevados)"),
        ("Dep. A2 Insp.", "A2 Depósitos ao nível do solo (consumo doméstico)"),
        ("Dep. B Insp.", "B Depósitos móveis"),
        ("Dep. C Insp.", "C Depósitos fixos"),
        ("Dep. D1 Insp.", "D1 Pneus e outros materiais rodantes"),
        ("Dep. D2 Insp.", "D2 Lixo, sucatas e entulho"),
        ("Dep. E Insp.", "E Depósitos naturais"),
        ("Dep. Pos. outros culicídeos", "Outros culicídeos")
    ]
    df_dep_insp = pd.DataFrame([{"Tipo": label, "Total": df[col].sum() if col in df.columns else 0} for col, label in dep_insp_ordem])
    df_dep_insp["Texto"] = df_dep_insp["Total"].apply(formatar_numero_br)
    
    fig_dep_insp = px.bar(
        df_dep_insp, x="Total", y="Tipo", orientation="h", text="Texto",
        title="Depósitos inspecionados por tipo", color_discrete_sequence=[HEX_SECONDARY]
    )
    fig_dep_insp.update_layout(
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
        yaxis=dict(autorange="reversed")
    )
    st.plotly_chart(fig_dep_insp, use_container_width=True)

# IIP por Região Administrativa
st.subheader("IIP por Região Administrativa")
if "Região Administrativa" in df.columns and len(df) > 0:
    df_ra_iip = df.groupby("Região Administrativa").agg({"Imóveis Positivos": "sum", "Total Inspecionados": "sum"}).reset_index()
    df_ra_iip["IIP (%)"] = np.where(df_ra_iip["Total Inspecionados"] > 0, (df_ra_iip["Imóveis Positivos"] / df_ra_iip["Total Inspecionados"]) * 100, 0.0)
    df_ra_iip = df_ra_iip.sort_values(by="IIP (%)", ascending=False)
    
    fig_ra_iip = px.bar(
        df_ra_iip, x="IIP (%)", y="Região Administrativa", orientation="h",
        text=df_ra_iip["IIP (%)"].apply(lambda x: formatar_numero_br(x, casas=2, eh_porcentagem=True)),
        color_discrete_sequence=[HEX_PRIMARY]
    )
    fig_ra_iip.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_ra_iip, use_container_width=True)

    df_ra_iip["Classificação"] = df_ra_iip["IIP (%)"].apply(classificar_iip)
    df_ra_iip["IIP Formatado"] = df_ra_iip["IIP (%)"].apply(lambda x: formatar_numero_br(x, casas=2, eh_porcentagem=True))
    
    st.write("**Classificação por Região Administrativa:**")
    cols_grid = st.columns(4)
    for idx, row in df_ra_iip.iterrows():
        col_curr = cols_grid[idx % 4]
        col_curr.markdown(f"""
            <div style="background-color: white; padding: 8px; border-radius: 5px; margin-bottom: 5px; border: 1px solid #ccc; text-align: center;">
                <b>{row['Região Administrativa']}</b><br>
                <span>{row['IIP Formatado']}</span><br>
                {row['Classificação']}
            </div>
        """, unsafe_allow_html=True)

col_ra_a, col_ra_b = st.columns(2)
with col_ra_a:
    if "Região Administrativa" in df.columns and len(df) > 0:
        df_ra_insp = df.groupby("Região Administrativa")["Total Inspecionados"].sum().reset_index().sort_values(by="Total Inspecionados", ascending=False)
        df_ra_insp["Texto"] = df_ra_insp["Total Inspecionados"].apply(formatar_numero_br)
        fig_ra_insp = px.bar(
            df_ra_insp, x="Total Inspecionados", y="Região Administrativa", orientation="h", text="Texto",
            title="Imóveis Inspecionados por Região Administrativa", color_discrete_sequence=[HEX_PRIMARY]
        )
        fig_ra_insp.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_ra_insp, use_container_width=True)

with col_ra_b:
    if "Região Administrativa" in df.columns and len(df) > 0:
        df_ra_pend = df.groupby("Região Administrativa")["Pend. Agente"].sum().reset_index().sort_values(by="Pend. Agente", ascending=False)
        df_ra_pend["Texto"] = df_ra_pend["Pend. Agente"].apply(formatar_numero_br)
        fig_ra_pend = px.bar(
            df_ra_pend, x="Pend. Agente", y="Região Administrativa", orientation="h", text="Texto",
            title="Pendências por Região Administrativa", color_discrete_sequence=[HEX_SECONDARY]
        )
        fig_ra_pend.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_ra_pend, use_container_width=True)

col_nu_a, col_nu_b = st.columns(2)
with col_nu_a:
    if "Núcleo de Vigilância" in df.columns and len(df) > 0:
        df_nu_insp = df.groupby("Núcleo de Vigilância")["Total Inspecionados"].sum().reset_index().sort_values(by="Total Inspecionados", ascending=False)
        df_nu_insp["Texto"] = df_nu_insp["Total Inspecionados"].apply(formatar_numero_br)
        fig_nu_insp = px.bar(
            df_nu_insp, x="Total Inspecionados", y="Núcleo de Vigilância", orientation="h", text="Texto",
            title="Imóveis Inspecionados por Núcleo", color_discrete_sequence=[HEX_PRIMARY]
        )
        fig_nu_insp.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_nu_insp, use_container_width=True)

with col_nu_b:
    if "Núcleo de Vigilância" in df.columns and len(df) > 0:
        df_nu_pend = df.groupby("Núcleo de Vigilância")["Pend. Agente"].sum().reset_index().sort_values(by="Pend. Agente", ascending=False)
        df_nu_pend["Texto"] = df_nu_pend["Pend. Agente"].apply(formatar_numero_br)
        fig_nu_pend = px.bar(
            df_nu_pend, x="Pend. Agente", y="Núcleo de Vigilância", orientation="h", text="Texto",
            title="Pendências por Núcleo", color_discrete_sequence=[HEX_SECONDARY]
        )
        fig_nu_pend.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_nu_pend, use_container_width=True)

st.markdown("---")

# ----------------------------------------------------
# 6. SEÇÃO: COBERTURA OPERACIONAL
# ----------------------------------------------------
st.header("COBERTURA OPERACIONAL")
c_co1, c_co2, c_co3 = st.columns(3)

with c_co1:
    tot_imov = df["Total Imóveis"].sum() if "Total Imóveis" in df.columns else 0
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis visitados</div>
            <div class="metric-number">{formatar_numero_br(tot_imov)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_co2:
    tot_insp_co = df["Total Inspecionados"].sum() if "Total Inspecionados" in df.columns else 0
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis inspecionados</div>
            <div class="metric-number">{formatar_numero_br(tot_insp_co)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_co3:
    tot_fech = df["Imov. Fech."].sum() if "Imov. Fech." in df.columns else 0
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis fechados</div>
            <div class="metric-number">{formatar_numero_br(tot_fech)}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 7. SEÇÃO: SITUAÇÃO ENTOMOLÓGICA
# ----------------------------------------------------
st.header("SITUAÇÃO ENTOMOLÓGICA")
c_se1, c_se2, c_se3, c_se4 = st.columns(4)

with c_se1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis positivos (Ae. aegypti)</div>
            <div class="metric-number">{formatar_numero_br(df["Imóveis Positivos"].sum() if "Imóveis Positivos" in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_se2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos positivos (Ae. aegypti)</div>
            <div class="metric-number">{formatar_numero_br(df["Total Dep. Pos. Ae aeg."].sum() if "Total Dep. Pos. Ae aeg." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_se3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis positivos (outros culicídeos)</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Pos. outros culicídeos"].sum() if "Imov. Pos. outros culicídeos" in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_se4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos positivos (outros culicídeos)</div>
            <div class="metric-number">{formatar_numero_br(df["Dep. Pos. outros culicídeos"].sum() if "Dep. Pos. outros culicídeos" in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 8. SEÇÃO: CONTROLE VETORIAL
# ----------------------------------------------------
st.header("CONTROLE VETORIAL")
c_cv1, c_cv2, c_cv3, c_cv4 = st.columns(4)

with c_cv1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis tratados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Trat."].sum() if "Imov. Trat." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_cv2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos tratados</div>
            <div class="metric-number">{formatar_numero_br(df["Dep. Trat."].sum() if "Dep. Trat." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_cv3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos eliminados</div>
            <div class="metric-number">{formatar_numero_br(df["Dep. Eliminados"].sum() if "Dep. Eliminados" in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_cv4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Pontos Estratégicos (PE) tratados</div>
            <div class="metric-number">{formatar_numero_br(df["Total Imov. PE Trat."].sum() if "Total Imov. PE Trat." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 9. SEÇÃO: PRODUTIVIDADE E ESFORÇO
# ----------------------------------------------------
st.header("PRODUTIVIDADE E ESFORÇO")

if len(df) > 0 and "Agente" in df.columns:
    agentes_validos = df[df["Agente"] != "Não Informado"]
    qtd_agentes = len(agentes_validos["Agente"].unique())
    pessoa_dia = agentes_validos.groupby("Agente")["dt_evento"].nunique().sum() if "dt_evento" in df.columns and df["dt_evento"].notna().any() else 0
    
    tot_insp_prod = df["Total Inspecionados"].sum() if "Total Inspecionados" in df.columns else 0
    insp_pessoa_dia = (tot_insp_prod / pessoa_dia) if pessoa_dia > 0 else 0.0
    
    tot_dep_pos_prod = df["Total Dep. Pos. Ae aeg."].sum() if "Total Dep. Pos. Ae aeg." in df.columns else 0
    dep_pessoa_dia = (tot_dep_pos_prod / pessoa_dia) if pessoa_dia > 0 else 0.0
else:
    qtd_agentes = 0
    pessoa_dia = 0
    insp_pessoa_dia = 0.0
    dep_pessoa_dia = 0.0

c_pe1, c_pe2, c_pe3, c_pe4, c_pe5 = st.columns(5)

with c_pe1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Pessoa-dia trabalhado</div>
            <div class="metric-number">{formatar_numero_br(pessoa_dia)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_pe2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Agentes em atividade</div>
            <div class="metric-number">{formatar_numero_br(qtd_agentes)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_pe3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis inspec./pessoa-dia</div>
            <div class="metric-number">{formatar_numero_br(insp_pessoa_dia, casas=2)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_pe4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos inspec./pessoa-dia</div>
            <div class="metric-number">{formatar_numero_br(dep_pessoa_dia, casas=2)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_pe5:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Pontos Estratégicos visitados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. PE"].sum() if "Imov. PE" in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)

# TOP 10 Agentes
col_top1, col_top2 = st.columns(2)

if len(df) > 0 and "Agente" in df.columns:
    df_ag_pend = df[df["Agente"] != "Não Informado"].groupby("Agente")["Pend. Agente"].sum().reset_index()

    with col_top1:
        df_top10_menos = df_ag_pend.sort_values(by="Pend. Agente", ascending=True).head(10)
        df_top10_menos["Texto"] = df_top10_menos["Pend. Agente"].apply(formatar_numero_br)
        fig_top_menos = px.bar(
            df_top10_menos, x="Pend. Agente", y="Agente", orientation="h", text="Texto",
            title="TOP 10 Agentes com MENOS Pendências", color_discrete_sequence=[HEX_PRIMARY]
        )
        fig_top_menos.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total descending'})
        st.plotly_chart(fig_top_menos, use_container_width=True)

    with col_top2:
        df_top10_mais = df_ag_pend.sort_values(by="Pend. Agente", ascending=False).head(10)
        df_top10_mais["Texto"] = df_top10_mais["Pend. Agente"].apply(formatar_numero_br)
        fig_top_mais = px.bar(
            df_top10_mais, x="Pend. Agente", y="Agente", orientation="h", text="Texto",
            title="TOP 10 Agente com MAIS Pendências", color_discrete_sequence=[HEX_SECONDARY]
        )
        fig_top_mais.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total descending'})
        st.plotly_chart(fig_top_mais, use_container_width=True)

# Diagrama de Dispersão
st.subheader("Imóveis visitados por agente por dia (padrão: 20 por dia)")
if "Agente" in df.columns and "dt_evento" in df.columns and df["dt_evento"].notna().any() and len(df) > 0:
    df_disp_ag = df[df["Agente"] != "Não Informado"].groupby(["Agente", df["dt_evento"].dt.date])["Total Imóveis"].sum().reset_index()
    
    fig_disp = px.scatter(
        df_disp_ag, x="Total Imóveis", y="Total Imóveis", hover_data=["Agente"],
        color_discrete_sequence=[HEX_PRIMARY],
        title="Imóveis visitados por agente por dia"
    )
    fig_disp.add_hline(
        y=20, line_dash="solid", line_color="red",
        annotation_text="média de visita/agente/dia (20)", annotation_position="top left"
    )
    
    max_val_y = max(df_disp_ag["Total Imóveis"].max() if len(df_disp_ag) > 0 else 40, 40)
    fig_disp.update_layout(
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
        yaxis=dict(dtick=20, range=[0, max_val_y + 10]),
        xaxis_title="Imóveis Visitados",
        yaxis_title="Imóveis Visitados (Eixo Y)"
    )
    st.plotly_chart(fig_disp, use_container_width=True)

st.markdown("---")

# ----------------------------------------------------
# 10. SEÇÃO: ACESSO E PENDÊNCIAS
# ----------------------------------------------------
st.header("ACESSO E PENDÊNCIAS")

if len(df) > 0 and "Agente" in df.columns:
    agentes_val = df[df["Agente"] != "Não Informado"]
    tot_pend_ag = agentes_val.groupby("Agente")["Pend. Agente"].sum().mean() if "Pend. Agente" in agentes_val.columns else 0.0
    if pd.isna(tot_pend_ag): tot_pend_ag = 0.0
    
    pct_pend_ag = agentes_val.groupby("Agente")["% Pend. Agente"].mean().mean() if "% Pend. Agente" in agentes_val.columns else 0.0
    if pd.isna(pct_pend_ag): pct_pend_ag = 0.0
else:
    tot_pend_ag = 0.0
    pct_pend_ag = 0.0

c_ap1, c_ap2, c_ap3, c_ap4, c_ap5 = st.columns(5)

with c_ap1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis fechados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Fech."].sum() if "Imov. Fech." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis recusados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Recus."].sum() if "Imov. Recus." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis recuperados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Recup."].sum() if "Imov. Recup." in df.columns else 0)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis pendentes</div>
            <div class="metric-number">{formatar_numero_br(tot_pend_ag, casas=1)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap5:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Pendência de visitas (%)</div>
            <div class="metric-number">{formatar_numero_br(pct_pend_ag, casas=2, eh_porcentagem=False)}</div>
        </div>
    """, unsafe_allow_html=True)

# 11. RODAPÉ DE AUTORIA
# ----------------------------------------------------
st.markdown(
    f"""
    <div style="text-align: center; color: {HEX_TEXT}; margin-top: 30px; padding: 10px; font-size: 12px; font-weight: bold;">
        <b>Elaborado por:</b><br>
        Yara Lima Cordeiro<br>
        Médica veterinária<br>
        Residente Multiprofissional em Vigilância em Saúde - Fiocruz Brasília<br>
        NUVAL - NB<br>
        Brasília - DF, novembro de 2026
    </div>
""",
    unsafe_allow_html=True,
)
