import os
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import plotly.express as px
import streamlit as st

CAMINHO_PARQUET = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "Planilha_Tratada_Demandas.parquet")
COL_CARIMBO = "Carimbo de data/hora"
COL_SOLICITACAO = "Data da solicitação"
COL_INSPECAO = "Data da inspeção"
COL_NUCLEO = "Núcleo de Vigilância"
COL_RA = "Região Administrativa"
COL_SOLICITANTE = "Solicitante"
COL_TIPO = "Tipo de imóvel"
COL_COLETA = "Coleta de espécimes: SIM / NÃO"
COL_ACIDENTE = "Acidente por animais peçonhentos?"
COL_NOTIFICACAO = "Uso de notificação (sim ou não?"
COL_RELATORIO = "Uso de relatório circunstanciado (sim ou não)?"
COL_MOTIVO_TEXTO = "Motivo da solicitação"
COL_RATICIDA_PO = "Raticida em Pó (Qtd. em g.)"
COL_DIAS = "Dias_Uteis_Atendimento"
COL_PRAZO = "Prazo_Atendimento_Categoria"

COLUNAS_NUMERICAS = [
    "Quantidade de espécimes encontrados (insetos ou animais peçonhentos)",
    "Quantidade de Caixas Inspecionadas (escorpiões)",
    "Quantidade de Caixas Positivas (escorpiões)",
    "Quantidade de Caixas Inspecionadas (Roedores)",
    "Quantidade de Caixas Positivas (Roedores)",
    "N° Tocas/ninheiras (Roedores)",
    "N° Trilhas (Roedores)",
    "Isca (unid.) - Roedores",
    "Raticida Bloco (un.)",
]

COLUNAS_MOTIVOS = [f"Motivo_{m}" for m in [
    "Mosquito/Dengue/Fumacê",
    "Água Parada",
    "Escorpião",
    "Roedor",
    "Lixo/Entulho",
    "Pombo",
    "Caramujo",
    "Morcego",
    "Carrapato",
    "Aranha",
    "Lagarta",
    "Barbeiro",
    "Lacraia",
    "Pulga/Bicho-de-pé",
    "Acumulador",
    "Vacinação Antirrábica",
]]

COLUNAS_DATAS = [COL_CARIMBO, COL_SOLICITACAO, COL_INSPECAO]
COLUNAS_PUBLICAS = [
    *COLUNAS_DATAS, COL_NUCLEO, COL_RA, COL_SOLICITANTE, COL_TIPO,
    "Motivos_Padronizados", *COLUNAS_MOTIVOS, COL_COLETA, COL_ACIDENTE,
    COL_NOTIFICACAO, COL_RELATORIO, *COLUNAS_NUMERICAS, COL_RATICIDA_PO,
    COL_DIAS, COL_PRAZO,
]


def agora():
    """Data e hora de Brasília (o servidor do Streamlit usa outro fuso)."""
    return datetime.now(timezone(timedelta(hours=-3))).replace(tzinfo=None)


def chave(texto):
    """Compara nomes sem diferenciar acentos, maiúsculas ou espaços."""
    nfkd = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in nfkd if not unicodedata.combining(c) and not c.isspace()).lower()


def padronizar_nucleo(val):
    txt = str(val).strip()
    if not txt or txt.upper() in ["DEMANDA", "F", "TESTE", "XXXXX", "NAN", "NONE", "0"]:
        return ""
    baixo = txt.lower().replace("nurva", "nuval")
    nomes = ["NuvalGam", "NuvalBand", "NuvalCei", "NuvalBraz", "NuvalGua", "NuvalNorte",
             "NuvalPar", "NuvalPla", "NuvalRec", "NuvalSam", "NuvalSant", "NuvalSeb",
             "NuvalSob", "NuvalSul", "NuvalTag"]
    mapa = {n.lower(): n for n in nomes}
    return mapa.get(baixo.replace(" ", ""), txt.title())


MAPA_RAS = {chave(k): v for k, v in {
    "Asa Norte": "Plano Piloto", "Asa Sul": "Plano Piloto",
    "Plano Piloto - Asa Norte": "Plano Piloto", "Plano Piloto - Asa Sul": "Plano Piloto",
    "Ceilândia SHSN": "Ceilândia",
    "Estrutural": "SCIA/Estrutural", "SCIA/Estrutural": "SCIA/Estrutural",
    "Octogonal": "Sudoeste/Octogonal", "Sudoeste": "Sudoeste/Octogonal",
    "Sudoeste/Octogonal": "Sudoeste/Octogonal",
    "Por do Sol": "Sol Nascente/Por do Sol", "Sol Nascente": "Sol Nascente/Por do Sol",
    "Por do Sol/Sol Nascente": "Sol Nascente/Por do Sol",
    "Sol Nascente/Por do Sol": "Sol Nascente/Por do Sol",
    "Samambaia Sul": "Samambaia",
    "Riacho Fundo 2": "Riacho Fundo II",
}.items()}


def limpar_ra(val):
    txt = str(val).strip()
    if txt.lower() in ["", "0", "teste", "xxxx", "xxxxx", "nan", "none"]:
        return ""
    return MAPA_RAS.get(chave(txt), txt.title().replace(" Ii", " II"))


def padronizar_acidente(valor):
    txt = chave(valor)
    if txt.startswith("sim") or txt in ["s", "sin", "sm", "1"]:
        return "Sim"
    if txt.startswith("nao") or txt in ["n", "nso"]:
        return "Não"
    return ""


# ----------------------------------------------------
# 1. CONFIGURAÇÃO INICIAL DA PÁGINA
# ----------------------------------------------------
st.set_page_config(
    page_title="Demandas Atendidas pelos Núcleos de Vigilância Ambiental",
    layout="wide",
)

# ----------------------------------------------------
# 2. CORES E ESTILO (LARANJA E VINHO)
# ----------------------------------------------------
HEX_PRIMARY = "#E84A27"    # Laranja
HEX_SECONDARY = "#8C1D40"  # Vinho
HEX_TEXT = "#2C3E50"       # Cinza Escuro
HEX_BG = "#F4F6F9"         # Cinza Claro
HEX_ACCENT = "#FFFFFF"     # Fundo dos Cards
PLOT_BG = "#FFFFFF"

st.markdown(
    f"""
    <style>
    .stApp {{ background-color: {HEX_BG}; color: {HEX_TEXT}; }}
    h1, h2, h3, h4, h5, h6, p, label {{ font-weight: 700 !important; color: {HEX_TEXT}; }}
    .metric-card {{
        background-color: {HEX_ACCENT};
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #E0E0E0;
        text-align: center;
        box-shadow: 2px 2px 8px rgba(0,0,0,0.05);
        margin-bottom: 15px;
    }}
    .metric-number {{ font-size: 30px; font-weight: 900; color: {HEX_PRIMARY}; margin-bottom: 5px; }}
    .metric-label {{ font-size: 14px; font-weight: 800; color: {HEX_TEXT}; }}
    button[kind="primary"], button[kind="primaryFormSubmit"] {{
        background-color: {HEX_SECONDARY}; border-color: {HEX_SECONDARY};
    }}
    button[kind="primary"] p, button[kind="primaryFormSubmit"] p {{ color: white; }}
    span[data-baseweb="tag"] {{ background-color: {HEX_SECONDARY}; }}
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
# 4. CARREGAMENTO DOS DADOS (ARQUIVO PARQUET)
# ----------------------------------------------------
def formatar_numero_br(valor):
    """Formata números com separador de milhar por ponto (ex: 24.856)"""
    return f"{int(round(valor)):,}".replace(",", ".")


def para_data(serie):
    """Aceita data já convertida ou texto (DD/MM/AAAA ou AAAA-MM-DD)."""
    if pd.api.types.is_datetime64_any_dtype(serie):
        return serie.dt.tz_localize(None)
    texto = serie.astype("string").str.strip()
    iso = texto.str.match(r"\d{4}-").fillna(False).astype(bool)
    datas = pd.to_datetime(texto.where(~iso), format="mixed", dayfirst=True, errors="coerce")
    return datas.fillna(pd.to_datetime(texto.where(iso), format="ISO8601", errors="coerce"))


@st.cache_data(show_spinner="Carregando dados...")
def carregar_dados(versao_do_arquivo):
    bruto = pd.read_parquet(CAMINHO_PARQUET)
    existentes = {chave(c): c for c in bruto.columns}
    faltando = [c for c in [COL_CARIMBO, COL_SOLICITACAO, COL_INSPECAO] if chave(c) not in existentes]
    if faltando:
        raise ValueError(f"faltam as colunas {faltando}. Colunas do arquivo: {list(bruto.columns)}")

    # só entram as colunas sem dados pessoais
    df = pd.DataFrame(index=bruto.index)
    for c in COLUNAS_PUBLICAS:
        origem = existentes.get(chave(c))
        df[c] = bruto[origem] if origem else pd.NA

    for c in COLUNAS_DATAS:
        df[c] = para_data(df[c])
    for c in [*COLUNAS_NUMERICAS, COL_RATICIDA_PO, COL_DIAS]:
        df[c] = pd.to_numeric(df[c].astype("string").str.replace(",", ".", regex=False),
                              errors="coerce").astype("float64")
    textos = [c for c in COLUNAS_PUBLICAS if c not in [*COLUNAS_DATAS, *COLUNAS_NUMERICAS,
                                                       COL_RATICIDA_PO, COL_DIAS]]
    for c in textos:
        df[c] = df[c].astype("string").fillna("").str.strip().astype(object)
    df[COL_NUCLEO] = df[COL_NUCLEO].map(padronizar_nucleo)
    df[COL_RA] = df[COL_RA].map(limpar_ra)
    df[COL_ACIDENTE] = df[COL_ACIDENTE].map(padronizar_acidente)
    for c in COLUNAS_MOTIVOS:
        df[c] = df[c].map(lambda v: "Sim" if v.upper() == "SIM" else "Não")
    df = df[df[COL_NUCLEO] != ""]
    return df.replace("", pd.NA).reset_index(drop=True)


try:
    if not os.path.exists(CAMINHO_PARQUET):
        pasta = os.path.dirname(CAMINHO_PARQUET)
        raise FileNotFoundError(
            f"'Planilha_Tratada_Demandas.parquet' não está na pasta do painel. "
            f"Arquivos encontrados: {sorted(os.listdir(pasta))}")
    df_raw = carregar_dados(os.path.getmtime(CAMINHO_PARQUET))
except Exception as erro:
    st.error(f"❌ Erro ao carregar o arquivo parquet: {type(erro).__name__}: {erro}")
    st.stop()
if df_raw.empty:
    st.error("O arquivo parquet não tem registros com Núcleo de Vigilância preenchido.")
    st.stop()

# ----------------------------------------------------
# 5. TÍTULO E BOTÕES DE AÇÃO
# ----------------------------------------------------
st.title("Demandas Atendidas pelos Núcleos de Vigilância Ambiental")

col_b1, col_b2, col_b3 = st.columns([2, 1, 1])
with col_b2:
    if st.button("🔄 Atualizar Dados", width="stretch"):
        st.cache_data.clear()
        st.rerun()
with col_b3:
    espaco_download = st.empty()  # preenchido depois dos filtros

st.markdown("---")

# ----------------------------------------------------
# 6. FILTROS (w_ = em edição; a_ = aplicados ao clicar em Filtrar)
# ----------------------------------------------------
hoje = agora().date()
DATAS = ["sol_ini", "sol_fim", "insp_ini", "insp_fim"]
# Solicitação começa sem filtro; inspeção começa no mês atual (dia 1 até hoje)
PADRAO = {k: (None if k.startswith("sol") else (hoje.replace(day=1) if k.endswith("ini") else hoje))
          for k in DATAS}
LISTAS = {"nurv": [], "ra": [], "motivo": [], "coleta": [], "acidente": []}
PADRAO.update(LISTAS)


def valores(coluna):
    return sorted(str(x) for x in df_raw[coluna].dropna().unique())


OPCOES = {
    "nurv": valores(COL_NUCLEO),
    "ra": valores(COL_RA),
    "motivo": sorted(c.replace("Motivo_", "") for c in COLUNAS_MOTIVOS),
    "coleta": valores(COL_COLETA),
    "acidente": valores(COL_ACIDENTE),
}


def copia(v):
    return list(v) if isinstance(v, list) else v


for k, v in PADRAO.items():
    st.session_state.setdefault("w_" + k, copia(v))
    st.session_state.setdefault("a_" + k, copia(v))
# depois de atualizar os dados, descarta seleções que deixaram de existir
for k in LISTAS:
    for prefixo in ["w_", "a_"]:
        st.session_state[prefixo + k] = [x for x in st.session_state[prefixo + k] if x in OPCOES[k]]


def aplicar_filtros():
    for k in PADRAO:
        st.session_state["a_" + k] = copia(st.session_state["w_" + k])


def limpar_filtros():
    for k, v in PADRAO.items():
        st.session_state["w_" + k] = copia(v)
        st.session_state["a_" + k] = copia(v)


def limpar_data(k):
    st.session_state["w_" + k] = None


def calendario(rotulo, k):
    st.date_input(rotulo, key="w_" + k, format="DD/MM/YYYY",
                  min_value=date(2019, 1, 1), max_value=max(hoje, st.session_state["w_" + k] or hoje))
    st.button("✖ Limpar", key="limpar_" + k, on_click=limpar_data, args=(k,))


def multi(rotulo, k):
    st.multiselect(rotulo, OPCOES[k], key="w_" + k, placeholder="Todos")


with st.expander("🔍 FILTROS DE PESQUISA", expanded=True):
    d1, d2, d3, d4 = st.columns(4)
    with d1:
        calendario("Data da solicitação: início", "sol_ini")
    with d2:
        calendario("Data da solicitação: fim", "sol_fim")
    with d3:
        calendario("Data da inspeção: início", "insp_ini")
    with d4:
        calendario("Data da inspeção: fim", "insp_fim")

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        multi("Núcleo de Vigilância", "nurv")
    with c2:
        multi("Região Administrativa", "ra")
    with c3:
        multi("Motivo da inspeção", "motivo")
    with c4:
        multi("Coleta de espécimes", "coleta")
    with c5:
        multi("Acidente por animais peçonhentos?", "acidente")

    b1, b2, _ = st.columns([1, 1, 3])
    with b1:
        st.button("🔎 Filtrar", on_click=aplicar_filtros, type="primary", width="stretch")
    with b2:
        st.button("🧹 Limpar todos os filtros", on_click=limpar_filtros, width="stretch")

f = {k: st.session_state["a_" + k] for k in PADRAO}


def periodo(coluna, ini, fim):
    """Cada ponta é opcional: calendário vazio = sem limite."""
    ok = pd.Series(True, index=df_raw.index)
    if ini:
        ok &= df_raw[coluna] >= pd.Timestamp(ini)
    if fim:
        ok &= df_raw[coluna] < pd.Timestamp(fim) + pd.Timedelta(days=1)
    return ok


mask = periodo(COL_SOLICITACAO, f["sol_ini"], f["sol_fim"])
# registros ainda sem data de inspeção continuam aparecendo
mask &= periodo(COL_INSPECAO, f["insp_ini"], f["insp_fim"]) | df_raw[COL_INSPECAO].isna()
for chave_f, coluna in [("nurv", COL_NUCLEO), ("ra", COL_RA),
                        ("coleta", COL_COLETA), ("acidente", COL_ACIDENTE)]:
    if f[chave_f]:
        mask &= df_raw[coluna].isin(f[chave_f])
if f["motivo"]:  # qualquer um dos motivos escolhidos
    mask &= pd.concat([df_raw[f"Motivo_{m}"] == "Sim" for m in f["motivo"]], axis=1).any(axis=1)
df = df_raw[mask.fillna(False).astype(bool)]


def texto_periodo(nome, ini, fim):
    if not ini and not fim:
        return f"{nome}: sem filtro"
    return f"{nome}: {ini.strftime('%d/%m/%Y') if ini else 'início'} a {fim.strftime('%d/%m/%Y') if fim else 'hoje'}"


st.caption(
    "Filtro aplicado: " + texto_periodo("solicitação", f["sol_ini"], f["sol_fim"]) + "; "
    + texto_periodo("inspeção", f["insp_ini"], f["insp_fim"]) + " (inclui registros sem data de inspeção)."
)
if any(st.session_state["w_" + k] != st.session_state["a_" + k] for k in PADRAO):
    st.caption("⚠️ Há alterações ainda não aplicadas: clique em **Filtrar**.")


def gerar_csv(base):
    saida = base.copy()
    saida[COL_CARIMBO] = saida[COL_CARIMBO].dt.strftime("%d/%m/%Y %H:%M:%S")
    for c in [COL_SOLICITACAO, COL_INSPECAO]:
        saida[c] = saida[c].dt.strftime("%d/%m/%Y")
    # utf-8-sig em bytes: os acentos abrem certo no Excel
    return saida.to_csv(index=False, sep=";").encode("utf-8-sig")


espaco_download.download_button(
    label="📥 Exportar Dados (CSV)",
    data=gerar_csv(df),
    file_name="Dados_Filtrados_Demandas.csv",
    mime="text/csv",
    width="stretch",
)


# ----------------------------------------------------
# 7. CARTÕES DE NÚMERO
# ----------------------------------------------------
def cartao(rotulo, valor):
    st.markdown(
        f"""<div class="metric-card">
            <div class="metric-label">{rotulo}</div>
            <div class="metric-number">{valor}</div>
        </div>""",
        unsafe_allow_html=True,
    )


st.markdown("---")
st.header("INDICADORES")
media = df[COL_DIAS].mean()
c1, c2 = st.columns(2)
with c1:
    cartao("Visitas realizadas", formatar_numero_br(len(df)))
with c2:
    cartao("Média de dias úteis até o atendimento",
           "—" if pd.isna(media) else f"{media:.1f}".replace(".", ","))

if df.empty:
    st.info("Nenhum registro para o filtro selecionado.")


# ----------------------------------------------------
# 8. GRÁFICOS DE BARRAS
# ----------------------------------------------------
def barras(dados, categoria, titulo, cor):
    dados = dados.sort_values("Total", ascending=False)
    fig = px.bar(dados, x="Total", y=categoria, orientation="h",
                 text=dados["Total"].map(formatar_numero_br),
                 title=titulo, color_discrete_sequence=[cor])
    fig.update_layout(yaxis={"categoryorder": "total ascending"}, paper_bgcolor=PLOT_BG,
                      plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"))
    st.plotly_chart(fig, width="stretch")


def contagem(coluna, titulo, cor, nome=None):
    dados = df[coluna].dropna().value_counts().rename_axis(nome or coluna).reset_index(name="Total")
    if len(dados):
        barras(dados, nome or coluna, titulo, cor)


if len(df):
    st.markdown("---")
    st.header("VISÃO GERAL")
    g1, g2 = st.columns(2)
    with g1:
        contagem(COL_RA, "Região Administrativa", HEX_PRIMARY)
    with g2:
        contagem(COL_NUCLEO, "Núcleo de Vigilância", HEX_SECONDARY)

    motivos = pd.DataFrame(
        [{"Motivo": c.replace("Motivo_", ""), "Total": int((df[c] == "Sim").sum())} for c in COLUNAS_MOTIVOS]
    )
    motivos = motivos[motivos["Total"] > 0]
    if len(motivos):
        barras(motivos, "Motivo", "Motivo da Inspeção", HEX_PRIMARY)

    st.markdown("---")
    st.header("PERFIL DO ATENDIMENTO")
    g3, g4 = st.columns(2)
    with g3:
        contagem(COL_SOLICITANTE, "Solicitante", HEX_PRIMARY)
    with g4:
        contagem(COL_NOTIFICACAO, "Status da solicitação", HEX_SECONDARY, nome="Status")
    g5, g6 = st.columns(2)
    with g5:
        contagem(COL_TIPO, "Tipo de imóvel", HEX_PRIMARY)
    with g6:
        contagem(COL_PRAZO, "Dias úteis até o atendimento do Núcleo", HEX_SECONDARY, nome="Prazo")

# ----------------------------------------------------
# 9. GRÁFICO DE LINHAS: ESPÉCIMES E CAIXAS
# ----------------------------------------------------
COLUNAS_LINHAS = [
    "Quantidade de espécimes encontrados (insetos ou animais peçonhentos)",
    "Quantidade de Caixas Inspecionadas (escorpiões)",
    "Quantidade de Caixas Positivas (escorpiões)",
    "Quantidade de Caixas Inspecionadas (Roedores)",
    "Quantidade de Caixas Positivas (Roedores)",
    "N° Tocas/ninheiras (Roedores)",
]

base_linhas = df.dropna(subset=[COL_CARIMBO])
if len(base_linhas):
    st.markdown("---")
    st.header("📈 Monitoramento de Espécimes e Caixas")
    carimbo = base_linhas[COL_CARIMBO]
    por_dia = (carimbo.max() - carimbo.min()).days <= 62  # períodos curtos: um ponto por dia
    eixo = carimbo.dt.normalize() if por_dia else carimbo.dt.to_period("M").dt.to_timestamp()
    linhas = (base_linhas[COLUNAS_LINHAS].astype("float64").fillna(0)
              .groupby(eixo.rename("Data")).sum().reset_index())

    totais = st.columns(3)
    for i, c in enumerate(COLUNAS_LINHAS):
        with totais[i % 3]:
            cartao(c, formatar_numero_br(linhas[c].sum()))

    fig = px.line(linhas, x="Data", y=COLUNAS_LINHAS, markers=True,
                  color_discrete_sequence=[HEX_PRIMARY, HEX_SECONDARY, "#F2A541",
                                           "#2C3E50", "#2A9D8F", "#8D99AE"],
                  title="Por dia" if por_dia else "Por mês")
    fig.update_xaxes(title="Data de envio do formulário", tickformat="%d/%m" if por_dia else "%m/%Y")
    fig.update_yaxes(title="Quantidade", rangemode="tozero")
    fig.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, height=550,
                      font=dict(color=HEX_TEXT, weight="bold"),
                      legend=dict(orientation="h", y=-0.25, title=""))
    st.plotly_chart(fig, width="stretch")

# 10. RODAPÉ DE AUTORIA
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
