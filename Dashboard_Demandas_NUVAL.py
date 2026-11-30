import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------
# 1. CONFIGURAÇÃO INICIAL DA PÁGINA
# ----------------------------------------------------
st.set_page_config(
    page_title="Demandas Atendidas pelos Núcleos de Vigilância Ambiental",
    layout="wide",
)

# ----------------------------------------------------
# 2. CORES FIXAS (LIGHT MODE)
# ----------------------------------------------------
HEX_PRIMARY = "#1F77B4"  # Azul Principal
HEX_SECONDARY = "#2E7D32"  # Verde Escuro
HEX_TEXT = "#2C3E50"  # Cinza Escuro
HEX_BG = "#F4F6F9"  # Cinza Claro
HEX_ACCENT = "#FFFFFF"  # Fundo dos Cards
PLOT_BG = "#FFFFFF"

st.markdown(
    f"""
    <style>
    .stApp {{
        background-color: {HEX_BG};
        color: {HEX_TEXT};
    }}
    .metric-card {{
        background-color: {HEX_ACCENT};
        padding: 20px;
        border-radius: 10px;
        border: 1px solid {HEX_SECONDARY};
        text-align: center;
        box-shadow: 2px 2px 8px rgba(0,0,0,0.05);
    }}
    .metric-number {{
        font-size: 38px;
        font-weight: bold;
        color: {HEX_PRIMARY};
        margin-bottom: 5px;
    }}
    .metric-label {{
        font-size: 16px;
        font-weight: bold;
        color: {HEX_TEXT};
    }}
    </style>
""",
    unsafe_allow_html=True,
)

# 3. CABEÇALHO INSTITUCIONAL SUPERIOR (COMPACTO)
# ----------------------------------------------------
st.markdown(
    f"""
    <div style="text-align: center; color: {HEX_TEXT}; line-height: 1.25; margin-top: -35px; margin-bottom: 15px;">
        <span style="font-size: 14px; font-weight: 800; display: block; letter-spacing: 0.3px;">GOVERNO DO DISTRITO FEDERAL</span>
        <span style="font-size: 13px; font-weight: 700; display: block;">Secretaria de Estado de Saúde do Distrito Federal</span>
        <span style="font-size: 12px; font-weight: 700; display: block;">Subsecretaria de Vigilância em Saúde</span>
        <span style="font-size: 12px; font-weight: 700; display: block;">Diretoria de Vigilância Ambiental em Saúde</span>
        <span style="font-size: 11px; font-weight: 700; color: {HEX_TEXT}; display: block;">Gerência de Vigilância Ambiental de Vetores e Animais Peçonhentos de Ações de Campo</span>
        <span style="font-size: 11px; font-weight: 700; color: {HEX_TEXT}; display: block;">Núcleo Regional de Vigilância Ambiental do Núcleo Bandeirante</span>
    </div>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------
# 3. CARREGAMENTO DOS DADOS COM TRATAMENTO INTEGRADO
# ----------------------------------------------------
DIRETORIO_SCRIPT = os.path.dirname(os.path.abspath(__file__))
CAMINHO_CSV = os.path.join(DIRETORIO_SCRIPT, "Planilha_Tratada_Demandas.parquet")


def formatar_numero_br(valor):
  """Formata números com separador de milhar por ponto (ex: 24.856)"""
  try:
    val = int(round(valor))
    return f"{val:,}".replace(",", ".")
  except Exception:
    return str(valor)


def padronizar_solicitante(val):
  if pd.isna(val):
    return ""
  txt = str(val).strip()
  txt_lower = txt.lower()

  if (
      not txt
      or txt_lower
      in ["nan", "none", "", "null", "0", "(vazio)", "xxxx", "test", "teste"]
  ):
    return ""

  if txt_lower in ["outros", "outro", "diversos"]:
    return "Outros"

  if any(k in txt_lower for k in ["bombeiro", "cbmdf"]):
    return "Bombeiros"
  if any(k in txt_lower for k in ["denúncia", "denuncia", "anônimo", "anonimo"]):
    return "Denúncia / Anônimo"
  if any(
      k in txt_lower
      for k in [
          "escola",
          "colégio",
          "colegio",
          "universidade",
          "unb",
          "faculdade",
          "ensino",
          "creche",
      ]
  ):
    return "Instituição de Ensino"
  if "ofício" in txt_lower or "oficio" in txt_lower:
    return "Ofício"
  if any(
      k in txt_lower for k in ["ouvidoria", "participa df", "e-ouv", "e-ouvidoria"]
  ):
    return "Ouvidorias"
  if any(
      k in txt_lower for k in ["polícia", "policia", "pmdf", "pcdf", "delegacia"]
  ):
    return "Polícia"
  if any(k in txt_lower for k in ["sei", "processo"]):
    return "Processos SEI"
  if any(
      k in txt_lower
      for k in [
          "gdf",
          "órgão público",
          "orgao publico",
          "secretaria",
          "administração",
          "administracao",
          "caesb",
          "neoenergia",
          "slu",
          "novacap",
      ]
  ):
    return "Órgão Público / GDF"

  partes = [p for p in txt.split() if p.isalpha()]
  if len(partes) >= 1 and not any(char.isdigit() for char in txt):
    return "Pessoa física"

  return "Outros"


def padronizar_nucleo(val):
  """Trata e padroniza a coluna Núcleo de Vigilância (Normalização de case e junções)"""
  if pd.isna(val):
    return None
  txt = str(val).strip()

  invalidos = ["DEMANDA", "F", "TESTE", "XXXXX"]
  if not txt or txt.upper() in invalidos:
    return None

  txt_lower = txt.lower()

  if "nurva" in txt_lower:
    txt_lower = txt_lower.replace("nurva", "nuval")

  mapa_capitalizacao = {
      "nuvalgam": "NuvalGam",
      "nuvalband": "NuvalBand",
      "nuvalcei": "NuvalCei",
      "nuvalbraz": "NuvalBraz",
      "nuvalgua": "NuvalGua",
      "nuvalnorte": "NuvalNorte",
      "nuvalpar": "NuvalPar",
      "nuvalpla": "NuvalPla",
      "nuvalrec": "NuvalRec",
      "nuvalsam": "NuvalSam",
      "nuvalsant": "NuvalSant",
      "nuvalseb": "NuvalSeb",
      "nuvalsob": "NuvalSob",
      "nuvalsul": "NuvalSul",
      "nuvaltag": "NuvalTag",
      "nuval tag": "NuvalTag",
      "nurva tag": "NuvalTag",
  }

  key_limpa = txt_lower.replace(" ", "")
  if key_limpa in mapa_capitalizacao:
    return mapa_capitalizacao[key_limpa]

  return txt.title()


@st.cache_data(ttl="15m", show_spinner="Carregando base de dados otimizada em Parquet...")
def carregar_dados():
    if not os.path.exists(CAMINHO_CSV):
        st.error(f"❌ Arquivo Parquet não encontrado: {CAMINHO_CSV}")
        return pd.DataFrame()

    try:
        # Leitura ultra-rápida do arquivo Parquet
        df = pd.read_parquet(CAMINHO_CSV)

        col_carimbo = None
        for c in [
            "Carimbo de data/hora",
            "Carimbo de data / hora",
            "Carimbo de data/hora ",
            "Timestamp",
        ]:
            if c in df.columns:
                col_carimbo = c
                break

        if not col_carimbo:
            col_carimbo = df.columns[0]

        df["COLUNA_CONTAGEM_REF"] = df[col_carimbo]

        df["dt_carimbo_parsed"] = pd.to_datetime(
            df["COLUNA_CONTAGEM_REF"], errors="coerce", dayfirst=True
        )
        df["Ano_Inspecao"] = df["dt_carimbo_parsed"].dt.year
        df["Num_Mes_Inspecao"] = df["dt_carimbo_parsed"].dt.month

        mapa_meses = {
            1: "Janeiro",
            2: "Fevereiro",
            3: "Março",
            4: "Abril",
            5: "Maio",
            6: "Junho",
            7: "Julho",
            8: "Agosto",
            9: "Setembro",
            10: "Outubro",
            11: "Novembro",
            12: "Dezembro",
        }
        df["Mes_Inspecao"] = df["Num_Mes_Inspecao"].map(mapa_meses)

        def formatar_ra_segura(val):
            if pd.isna(val):
                return ""
            txt = str(val).strip()
            if txt.upper() in ["RIACHO FUNDO II", "RIACHO FUNDO 2"]:
                return "Riacho Fundo II"
            elif txt.upper() == "RIACHO FUNDO":
                return "Riacho Fundo"
            else:
                return txt.title().replace(" Ii", " II")

        if "Região Administrativa" in df.columns:
            df["Região Administrativa"] = df["Região Administrativa"].apply(
                formatar_ra_segura
            )

        if "Solicitante" in df.columns:
            df["Solicitante"] = df["Solicitante"].apply(padronizar_solicitante)

        col_nurv_origem = None
        for c in [
            "Núcleo de Vigilância",
            "Núcleo de vigilância",
            "NURV",
            "Núcleo",
            "Nucleo",
            "Nucleo de vigilancia",
        ]:
            if c in df.columns:
                col_nurv_origem = c
                break

        if col_nurv_origem:
            df["Núcleo de Vigilância"] = df[col_nurv_origem].apply(padronizar_nucleo)
            df = df[
                df["Núcleo de Vigilância"].notna()
                & (df["Núcleo de Vigilância"] != "")
            ]

        return df
    except Exception as e:
        st.error(f"❌ Erro ao ler ou processar o arquivo Parquet: {e}")
        return pd.DataFrame()


df_raw = carregar_dados()
df = df_raw.copy()

COLUNAS_MOTIVOS = [
    "Motivo_Mosquito/Dengue/Fumacê",
    "Motivo_Água Parada",
    "Motivo_Escorpião",
    "Motivo_Roedor",
    "Motivo_Lixo/Entulho",
    "Motivo_Pombo",
    "Motivo_Caramujo",
    "Motivo_Morcego",
    "Motivo_Carrapato",
    "Motivo_Aranha",
    "Motivo_Lagarta",
    "Motivo_Barbeiro",
    "Motivo_Lacraia",
    "Motivo_Pulga/Bicho-de-pé",
    "Motivo_Acumulador",
    "Motivo_Vacinação Antirrábica",
]

# ----------------------------------------------------
# 4. TÍTULO E BOTOES DE AÇÃO NO TOPO
# ----------------------------------------------------
st.title("Demandas Atendidas pelos Núcleos de Vigilância Ambiental")

col_b1, col_b2, col_b3 = st.columns([2, 1, 1])

with col_b2:

  def recarregar_dados_completos():
    st.cache_data.clear()

  st.button(
      "🔄 Atualizar Dados",
      on_click=recarregar_dados_completos,
      use_container_width=True,
  )

with col_b3:
  csv_filtrado = df.to_csv(index=False, sep=";", encoding="utf-8-sig")
  st.download_button(
      label="📥 Exportar Dados (CSV)",
      data=csv_filtrado,
      file_name="Dados_Filtrados_Demandas.csv",
      mime="text/csv",
      use_container_width=True,
  )

st.markdown("---")

# ----------------------------------------------------
# 5. PAINEL DE FILTROS HORIZONTAIS
# ----------------------------------------------------
st.subheader("🔍 Filtros de Vistoria")

for k in ["f_ano", "f_mes", "f_nurv", "f_ra", "f_motivo", "f_coleta"]:
  if k not in st.session_state:
    st.session_state[k] = []


def limpar_filtros():
  for k in ["f_ano", "f_mes", "f_nurv", "f_ra", "f_motivo", "f_coleta"]:
    st.session_state[k] = []


with st.form(key="form_filtros"):
  c1, c2, c3 = st.columns(3)
  c4, c5, c6 = st.columns(3)

  with c1:
    if "Ano_Inspecao" in df_raw.columns:
      anos_validos = sorted([
          str(int(x))
          for x in df_raw["Ano_Inspecao"].dropna().unique()
          if float(x) > 0
      ])
      opts_ano = ["Limpar Seleções"] + anos_validos
      sel_ano = st.multiselect("Ano da inspeção", opts_ano, key="f_ano")

  with c2:
    if "Mes_Inspecao" in df_raw.columns and "Num_Mes_Inspecao" in df_raw.columns:
      df_meses_ord = (
          df_raw[["Num_Mes_Inspecao", "Mes_Inspecao"]]
          .dropna()
          .drop_duplicates()
          .sort_values("Num_Mes_Inspecao")
      )
      opts_mes = ["Limpar Seleções"] + df_meses_ord["Mes_Inspecao"].tolist()
      sel_mes = st.multiselect("Mês da inspeção", opts_mes, key="f_mes")

  with c3:
    if "Núcleo de Vigilância" in df_raw.columns:
      nucleos_unicos = sorted([
          str(x).strip()
          for x in df_raw["Núcleo de Vigilância"].dropna().unique()
          if str(x).strip() not in ["nan", "none", "", "null", "0"]
      ])
      opts_nurv = ["Limpar Seleções"] + nucleos_unicos
      sel_nurv = st.multiselect("Núcleo de Vigilância", opts_nurv, key="f_nurv")

  with c4:
    if "Região Administrativa" in df_raw.columns:
      ras_unicas = [
          ra
          for ra in df_raw["Região Administrativa"].dropna().unique()
          if str(ra).lower() not in ["nan", "none", "", "null", "0"]
      ]
      opts_ra = ["Limpar Seleções"] + sorted(list(set(ras_unicas)))
      sel_ra = st.multiselect("Região Administrativa", opts_ra, key="f_ra")

  with c5:
    motivos_existentes = [c for c in COLUNAS_MOTIVOS if c in df_raw.columns]
    if motivos_existentes:
      lista_motivos_limpos = sorted(
          [c.replace("Motivo_", "") for c in motivos_existentes]
      )
      opts_motivo = ["Limpar Seleções"] + lista_motivos_limpos
      sel_motivo = st.multiselect("Motivo da inspeção", opts_motivo, key="f_motivo")

  with c6:
    if "Coleta de espécimes: SIM / NÃO" in df_raw.columns:
      coletas = sorted([
          x
          for x in df_raw["Coleta de espécimes: SIM / NÃO"].dropna().unique()
          if str(x).strip() != ""
      ])
      opts_coleta = ["Limpar Seleções"] + coletas
      sel_coleta = st.multiselect(
          "Coleta de espécimes", opts_coleta, key="f_coleta"
      )

  btn_col1, btn_col2 = st.columns([1, 4])
  with btn_col1:
    btn_filtrar = st.form_submit_button(
        "🔍 Filtrar", use_container_width=True, type="primary"
    )

st.button("🧹 Limpar Todos os Filtros", on_click=limpar_filtros)

# ----------------------------------------------------
# 6. APLICAÇÃO DOS FILTROS NA BASE DE DADOS
# ----------------------------------------------------
if "Limpar Seleções" in st.session_state["f_ano"]:
  st.session_state["f_ano"] = []
if "Limpar Seleções" in st.session_state["f_mes"]:
  st.session_state["f_mes"] = []
if "Limpar Seleções" in st.session_state["f_nurv"]:
  st.session_state["f_nurv"] = []
if "Limpar Seleções" in st.session_state["f_ra"]:
  st.session_state["f_ra"] = []
if "Limpar Seleções" in st.session_state["f_motivo"]:
  st.session_state["f_motivo"] = []
if "Limpar Seleções" in st.session_state["f_coleta"]:
  st.session_state["f_coleta"] = []

if st.session_state["f_ano"]:
  df = df[
      df["Ano_Inspecao"]
      .fillna(0)
      .astype(int)
      .astype(str)
      .isin(st.session_state["f_ano"])
  ]

if st.session_state["f_mes"]:
  df = df[df["Mes_Inspecao"].isin(st.session_state["f_mes"])]

if st.session_state["f_nurv"]:
  df = df[df["Núcleo de Vigilância"].isin(st.session_state["f_nurv"])]

if st.session_state["f_ra"]:
  df = df[df["Região Administrativa"].isin(st.session_state["f_ra"])]

if st.session_state["f_motivo"]:
  condicoes = [
      df[f"Motivo_{m}"].astype(str).str.upper() == "SIM"
      for m in st.session_state["f_motivo"]
      if f"Motivo_{m}" in df.columns
  ]
  if condicoes:
    query_motivos = condicoes[0]
    for cond in condicoes[1:]:
      query_motivos = query_motivos | cond
    df = df[query_motivos]

if st.session_state["f_coleta"]:
  df = df[
      df["Coleta de espécimes: SIM / NÃO"].isin(st.session_state["f_coleta"])
  ]

st.markdown("<br>", unsafe_allow_html=True)

# ----------------------------------------------------
# 7. CARTÕES DE NÚMERO
# ----------------------------------------------------
col_card1, col_card2 = st.columns(2)

total_visitas = df["COLUNA_CONTAGEM_REF"].count()
total_visitas_str = formatar_numero_br(total_visitas)

with col_card1:
  st.markdown(
      f"""
        <div class="metric-card">
            <div class="metric-number">{total_visitas_str}</div>
            <div class="metric-label">Visitas realizadas</div>
        </div>
    """,
      unsafe_allow_html=True,
  )

media_dias = (
    pd.to_numeric(df["Dias_Uteis_Atendimento"], errors="coerce").mean()
    if "Dias_Uteis_Atendimento" in df.columns
    else 0
)
valor_media_str = (
    f"{media_dias:.1f}".replace(".", ",") if pd.notna(media_dias) else "N/A"
)

with col_card2:
  st.markdown(
      f"""
        <div class="metric-card">
            <div class="metric-number">{valor_media_str}</div>
            <div class="metric-label">Média de dias úteis até o atendimento</div>
        </div>
    """,
      unsafe_allow_html=True,
  )

st.markdown("<br>", unsafe_allow_html=True)

# ----------------------------------------------------
# 8. GRÁFICOS INICIAIS (RA E NÚCLEO)
# ----------------------------------------------------
col_g1, col_g2 = st.columns(2)

with col_g1:
  if "Região Administrativa" in df.columns and len(df) > 0:
    st.subheader("Região Administrativa")
    df_ra_chart = (
        df.groupby("Região Administrativa")["COLUNA_CONTAGEM_REF"]
        .count()
        .reset_index(name="Total")
        .sort_values(by="Total", ascending=False)
    )
    df_ra_chart["Total_Texto"] = df_ra_chart["Total"].apply(formatar_numero_br)

    fig_ra = px.bar(
        df_ra_chart,
        x="Total",
        y="Região Administrativa",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_PRIMARY],
    )
    fig_ra.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_ra, use_container_width=True)

with col_g2:
  if "Núcleo de Vigilância" in df.columns and len(df) > 0:
    st.subheader("Núcleo de Vigilância")
    df_nurv_chart = (
        df.groupby("Núcleo de Vigilância")["COLUNA_CONTAGEM_REF"]
        .count()
        .reset_index(name="Total")
        .sort_values(by="Total", ascending=False)
    )
    df_nurv_chart["Total_Texto"] = df_nurv_chart["Total"].apply(
        formatar_numero_br
    )

    fig_nurv = px.bar(
        df_nurv_chart,
        x="Total",
        y="Núcleo de Vigilância",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_SECONDARY],
    )
    fig_nurv.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_nurv, use_container_width=True)

# ----------------------------------------------------
# 9. GRÁFICO UNIFICADO: MOTIVO DA INSPEÇÃO
# ----------------------------------------------------
st.markdown("<br>", unsafe_allow_html=True)
if len(df) > 0:
  st.subheader("Motivo da Inspeção")
  motivos_contagem = []

  for col_motivo in COLUNAS_MOTIVOS:
    if col_motivo in df.columns:
      nome_motivo_limpo = col_motivo.replace("Motivo_", "")
      qtd_sim = (df[col_motivo].astype(str).str.upper() == "SIM").sum()
      if qtd_sim > 0:
        motivos_contagem.append(
            {"Motivo": nome_motivo_limpo, "Total": qtd_sim}
        )

  if motivos_contagem:
    df_motivos_chart = pd.DataFrame(motivos_contagem).sort_values(
        by="Total", ascending=False
    )
    df_motivos_chart["Total_Texto"] = df_motivos_chart["Total"].apply(
        formatar_numero_br
    )

    fig_motivos = px.bar(
        df_motivos_chart,
        x="Total",
        y="Motivo",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_PRIMARY],
    )
    fig_motivos.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_motivos, use_container_width=True)

# ----------------------------------------------------
# 10. DEMAIS GRÁFICOS DA DASHBOARD
# ----------------------------------------------------
col_g3, col_g4 = st.columns(2)

with col_g3:
  if "Solicitante" in df.columns and len(df) > 0:
    st.subheader("Solicitante")
    df_solic = (
        df.groupby("Solicitante")["COLUNA_CONTAGEM_REF"]
        .count()
        .reset_index(name="Total")
        .sort_values(by="Total", ascending=False)
    )
    df_solic.columns = ["Solicitante", "Total"]
    df_solic["Total_Texto"] = df_solic["Total"].apply(formatar_numero_br)

    fig_solic = px.bar(
        df_solic,
        x="Total",
        y="Solicitante",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_PRIMARY],
    )
    fig_solic.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_solic, use_container_width=True)

with col_g4:
  if "Uso de notificação (sim ou não?" in df.columns and len(df) > 0:
    st.subheader("Status da solicitação")
    df_status = (
        df.groupby("Uso de notificação (sim ou não?")["COLUNA_CONTAGEM_REF"]
        .count()
        .reset_index(name="Total")
        .sort_values(by="Total", ascending=False)
    )
    df_status.columns = ["Status", "Total"]
    df_status["Total_Texto"] = df_status["Total"].apply(formatar_numero_br)

    fig_status = px.bar(
        df_status,
        x="Total",
        y="Status",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_SECONDARY],
    )
    fig_status.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_status, use_container_width=True)

col_g5, col_g6 = st.columns(2)

with col_g5:
  if "Tipo de imóvel" in df.columns and len(df) > 0:
    st.subheader("Tipo de imóvel")
    df_imovel = (
        df.groupby("Tipo de imóvel")["COLUNA_CONTAGEM_REF"]
        .count()
        .reset_index(name="Total")
        .sort_values(by="Total", ascending=False)
    )
    df_imovel.columns = ["Tipo de imóvel", "Total"]
    df_imovel["Total_Texto"] = df_imovel["Total"].apply(formatar_numero_br)

    fig_imovel = px.bar(
        df_imovel,
        x="Total",
        y="Tipo de imóvel",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_PRIMARY],
    )
    fig_imovel.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_imovel, use_container_width=True)

with col_g6:
  if "Prazo_Atendimento_Categoria" in df.columns and len(df) > 0:
    st.subheader("Dias úteis até o atendimento do Núcleo")
    df_prazo = (
        df.groupby("Prazo_Atendimento_Categoria")["COLUNA_CONTAGEM_REF"]
        .count()
        .reset_index(name="Total")
        .sort_values(by="Total", ascending=False)
    )
    df_prazo.columns = ["Prazo", "Total"]
    df_prazo["Total_Texto"] = df_prazo["Total"].apply(formatar_numero_br)

    fig_prazo = px.bar(
        df_prazo,
        x="Total",
        y="Prazo",
        orientation="h",
        text="Total_Texto",
        color_discrete_sequence=[HEX_SECONDARY],
    )
    fig_prazo.update_layout(
        yaxis={"categoryorder": "total ascending"},
        paper_bgcolor=PLOT_BG,
        plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
    )
    st.plotly_chart(fig_prazo, use_container_width=True)

# ----------------------------------------------------
# 11. GRÁFICO DE LINHAS
# ----------------------------------------------------
st.subheader("📈 Monitoramento de Espécimes e Caixas")

colunas_linhas = [
    "Quantidade de espécimes encontrados (insetos ou animais peçonhentos)",
    "Quantidade de Caixas Inspecionadas (escorpiões)",
    "Quantidade de Caixas Positivas (escorpiões)",
    "Quantidade de Caixas Inspecionadas (Roedores)",
    "Quantidade de Caixas Positivas (Roedores)",
    "N° Tocas/ninheiras (Roedores)",
]

colunas_existentes = [c for c in colunas_linhas if c in df.columns]

if colunas_existentes and len(df) > 0:
  if "dt_carimbo_parsed" in df.columns and df["dt_carimbo_parsed"].notna().any():
    df_linhas = (
        df.groupby(df["dt_carimbo_parsed"].dt.to_period("M"))[colunas_existentes]
        .sum()
        .reset_index()
    )
    df_linhas["dt_carimbo_parsed"] = df_linhas["dt_carimbo_parsed"].astype(str)
    eixo_x = "dt_carimbo_parsed"
  else:
    df_linhas = df[colunas_existentes].sum().reset_index()
    df_linhas.columns = ["Métrica", "Total"]
    df_linhas = df_linhas.sort_values(by="Total", ascending=False)
    eixo_x = "Métrica"

  fig_linhas = px.line(
      df_linhas, x=eixo_x, y=colunas_existentes, markers=True
  )
  fig_linhas.update_layout(
      paper_bgcolor=PLOT_BG,
      plot_bgcolor=PLOT_BG,
      font=dict(color=HEX_TEXT, weight="bold"),
  )
  st.plotly_chart(fig_linhas, use_container_width=True)

# 11. RODAPÉ DE AUTORIA
# ----------------------------------------------------
st.markdown(
    f"""
    <div class="footer-autoria">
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