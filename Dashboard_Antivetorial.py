import datetime
import os
import re
import time
import traceback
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
        <span style="font-size: 11px; font-weight: 800; display: block;">Gerência de Vigilância Ambiental de Vetores e Animais Peçonhentos de Ações de Campo</span>
        <span style="font-size: 11px; font-weight: 800; display: block;">Núcleo Regional de Vigilância Ambiental do Núcleo Bandeirante</span>
    </div>
""",
    unsafe_allow_html=True,
)

# ----------------------------------------------------
# 2. CARREGAMENTO E OTIMIZAÇÃO DOS DADOS
# ----------------------------------------------------
DIRETORIO_SCRIPT = os.path.dirname(os.path.abspath(__file__))
NOME_BASE = "Planilha_Tratada_Antivetorial"

CAMINHO_PARQUET = os.path.join(DIRETORIO_SCRIPT, f"{NOME_BASE}.parquet")
CAMINHO_CSV = os.path.join(DIRETORIO_SCRIPT, f"{NOME_BASE}.csv")

def normalizar_chave(texto):
    """Remove acentos apenas para busca de chaves internas mantendo o texto original intacto."""
    if not isinstance(texto, str):
        return ""
    texto = corrigir_mojibake(texto)
    nfkd = unicodedata.normalize('NFKD', texto)
    return "".join([c for c in nfkd if not unicodedata.combining(c)]).lower().replace('\ufeff', '').strip()

def corrigir_mojibake(texto):
    """Conserta acentos quebrados nos cabeçalhos: 'MÃ©dia' -> 'Média', 'culicÃ­deos' -> 'culicídeos'."""
    if not isinstance(texto, str) or not re.search("[ÃÂ]", texto):
        return texto
    for codificacao in ("latin1", "cp1252"):
        try:
            return texto.encode(codificacao).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
    return texto


_T0 = time.time()


def _log(msg):
    """Escreve no log do servidor (Manage app) o tempo decorrido e a memória de pico."""
    try:
        import resource
        ram = f"{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB"
    except Exception:
        ram = "n/d"
    print(f"[painel] {time.time() - _T0:7.1f}s | RAM pico {ram} | {msg}", flush=True)


def chave_se(texto):
    """Chave de ordenação cronológica para 'SE n/AAAA': primeiro o ano, depois a semana."""
    m = re.match(r"\s*SE\s*(-?\d+)\s*/\s*(\d{4})", str(texto))
    return int(m.group(2)) * 100 + int(m.group(1)) if m else 10**9


def formatar_ou_traco(valor, casas=0):
    """Número no padrão brasileiro, ou '—' quando não há dados (em vez de mostrar 0)."""
    if pd.isna(valor) or np.isinf(valor):
        return "—"
    return formatar_numero_br(valor, casas=casas)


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

# Colunas numéricas: nome padrão -> possíveis nomes na planilha
COLS_NUM_ALVO = [
    ("Imov. Pos. Ae aeg.", ["Imov. Pos. Ae aeg"]),
    ("Dep. Pos. Ae aeg.", ["Dep. Pos. Ae aeg"]),
    ("Imov. PE - depósitos tratados", ["Imov. PE - depositos tratados", "Imov. PE - deposito tratado"]),
    ("Dias Trabalhados", ["Dias Trabalhados"]),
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
    ("Imov. PE", ["Imov. PE"]),
    ("Média de Imóveis Visitados / Dia", ["Media de Imoveis Visitados / Dia", "Media de Imoveis Visitados", "Media de visita por agente"]),
]

COL_MEDIA_VISITA = "Média de Imóveis Visitados / Dia"
# Colunas em que célula vazia significa "sem informação" (e não 0): ficam de fora das médias
COLUNAS_VAZIO_IGNORADO = {COL_MEDIA_VISITA, "% Pend. Agente", "Pend. Agente", "Dias Trabalhados"}

# Colunas de texto: chave interna -> possíveis nomes na planilha
COLS_TXT_ALVO = {
    "dt": ["Data do evento", "Data", "dt_evento"],
    "nurv": ["Nucleo de Vigilancia", "Nucleo", "NURV"],
    "ra": ["Regiao Administrativa", "Regiao", "RA"],
    "ativ": ["Atividade"],
    "ag": ["Agente"],
}


class ArquivoInvalido(Exception):
    """O arquivo de dados não tem o formato esperado."""


def _validar_colunas(nomes, num):
    achadas = len({c for c in num.values() if c})  # colunas DISTINTAS encontradas
    if achadas < 5:
        amostra = " | ".join(str(n) for n in list(nomes)[:6])
        if len(amostra) > 300:
            amostra = amostra[:300] + "…"
        raise ArquivoInvalido(
            f"O arquivo de dados não tem as colunas esperadas. Foram encontradas {len(nomes)} coluna(s) "
            f"no total e só {achadas} das {len(num)} colunas numéricas do painel. "
            f"Colunas do arquivo: {amostra}. "
            "O parquet provavelmente foi gerado com o separador errado (a planilha inteira virou uma "
            "coluna só). Gere o arquivo de novo com o script preparar_parquet.py."
        )


def _resolver_colunas(nomes):
    """Descobre, a partir dos nomes do arquivo, quais colunas originais serão usadas."""
    mapa_colunas = {normalizar_chave(col): col for col in nomes}

    # nomes iguais ignorando o ponto final ("Dep. Pos. Ae aeg." = "Dep. Pos. Ae aeg")
    mapa_sem_ponto = {}
    for k_norm, col_orig in mapa_colunas.items():
        mapa_sem_ponto.setdefault(k_norm.rstrip("."), col_orig)

    def buscar_col(termos):
        # 1º) nome exato (evita pegar "Total Dep. Pos. Ae aeg." no lugar de "Dep. Pos. Ae aeg.")
        for t in termos:
            t_norm = normalizar_chave(t)
            if t_norm in mapa_colunas:
                return mapa_colunas[t_norm]
            if t_norm.rstrip(".") in mapa_sem_ponto:
                return mapa_sem_ponto[t_norm.rstrip(".")]
        # 2º) só então, nome que CONTÉM o termo
        for t in termos:
            t_norm = normalizar_chave(t)
            for k_norm, col_orig in mapa_colunas.items():
                if t_norm in k_norm:
                    return col_orig
        return None

    txt = {k: buscar_col(v) for k, v in COLS_TXT_ALVO.items()}
    num = {nome_std: buscar_col(buscas) for nome_std, buscas in COLS_NUM_ALVO}
    usar = sorted({c for c in [*txt.values(), *num.values()] if c is not None}, key=str)
    return txt, num, usar


def _para_numerico(serie, manter_vazio=False):
    """Converte para número; só passa por texto quando a coluna realmente é texto.
    manter_vazio=True: célula vazia continua vazia (NaN) em vez de virar 0."""
    if pd.api.types.is_numeric_dtype(serie):
        v = pd.to_numeric(serie, errors="coerce")
    else:
        v = pd.to_numeric(
            serie.astype(str).str.replace("%", "", regex=False).str.replace(",", ".", regex=False).str.strip(),
            errors="coerce",
        )
    if manter_vazio:
        return v.astype("float64")
    v = v.fillna(0.0)
    # Se todos os valores são inteiros, guarda como int32 (metade da memória, soma exata)
    arr = v.to_numpy()
    if len(arr) and np.isfinite(arr).all() and np.abs(arr).max() < 2**31 and np.all(arr == np.floor(arr)):
        return v.astype("int32")
    return v


def _converter_data(col):
    """Converte datas em texto. Interpreta cada data DISTINTA uma só vez (muito mais rápido)
    e depois copia o resultado para todas as linhas."""
    if pd.api.types.is_datetime64_any_dtype(col):
        return col

    def _parse(valores):
        # ano com 2 dígitos significativos (26, 0026) vira 20AA; datas AAAA-MM-DD não são afetadas
        valores = valores.astype("string").str.replace(
            r"^(\s*\d{1,2}[-/.]\d{1,2}[-/.])0*(\d{1,2})(?!\d)", r"\g<1>20\g<2>", regex=True
        )
        # 1) datas no padrão AAAA-MM-DD são lidas como ISO (sem trocar dia e mês)
        try:
            iso = pd.to_datetime(valores, errors="coerce", format="ISO8601")
        except Exception:
            iso = pd.Series(pd.NaT, index=valores.index, dtype="datetime64[ns]")
        # 2) o restante (ex.: DD/MM/AAAA) é lido valor a valor, dia primeiro
        try:
            resto = pd.to_datetime(valores, errors="coerce", dayfirst=True, format="mixed")
        except Exception:
            resto = pd.to_datetime(valores, errors="coerce", dayfirst=True)
        return iso.where(iso.notna(), resto)

    if isinstance(col.dtype, pd.CategoricalDtype):
        convertidas = pd.concat(
            [pd.Series(_parse(pd.Series(col.cat.categories))), pd.Series([pd.NaT])],
            ignore_index=True,
        )
        # código -1 (nulo) aponta para o último item, que é NaT
        return convertidas.iloc[col.cat.codes.to_numpy()].reset_index(drop=True)

    unicos = pd.Series(col.dropna().unique())
    convertidas = pd.Series(_parse(unicos).values, index=unicos.values)
    return col.map(convertidas)


def _texto(serie, padrao):
    """Prepara coluna de texto mantendo o formato compacto (categoria) quando ele existir."""
    if isinstance(serie.dtype, pd.CategoricalDtype):
        if padrao is not None and serie.isna().any():
            if padrao not in serie.cat.categories:
                serie = serie.cat.add_categories([padrao])
            serie = serie.fillna(padrao)
        return serie
    if padrao is not None:
        serie = serie.fillna(padrao)
    return serie.astype(str)


ANO_VALIDO_MIN = 2015
ANO_VALIDO_MAX = datetime.date.today().year + 1


def _inicio_se1(ano):
    """SE 1 = semana (domingo a sábado) com a maior parte dos dias em janeiro: domingo em ou antes de 4/jan."""
    j4 = pd.Timestamp(year=int(ano), month=1, day=4)
    return j4 - pd.Timedelta(days=(j4.weekday() + 1) % 7)


def _semana_epidemiologica(datas):
    """'SE n/AAAA' pelo calendário oficial, a partir da data do evento. 'N/A' se não houver data válida."""
    datas = datas.where(datas.dt.year.between(ANO_VALIDO_MIN, ANO_VALIDO_MAX))
    saida = pd.Series("N/A", index=datas.index, dtype="object")
    valido = datas.notna().to_numpy()
    if not valido.any():
        return saida
    dias = datas[valido].values.astype("datetime64[D]")
    domingo = dias - ((dias.astype("int64") + 4) % 7).astype("timedelta64[D]")
    # a semana pertence ao ano em que cai a quarta-feira (dia do meio)
    ano_epi = pd.DatetimeIndex(domingo + np.timedelta64(3, "D")).year.to_numpy()
    inicios = {int(a): _inicio_se1(a) for a in np.unique(ano_epi)}
    inicio = pd.DatetimeIndex(pd.Series(ano_epi).map(inicios))
    semana = (pd.DatetimeIndex(domingo) - inicio).days // 7 + 1
    saida[valido] = ("SE " + pd.Series(semana).astype(int).astype(str).to_numpy()
                     + "/" + pd.Series(ano_epi).astype(int).astype(str).to_numpy())
    return saida


def _montar_base(obter, n, txt, num):
    """Monta a base enxuta (só as colunas usadas pelo painel), coluna por coluna."""
    idx = pd.RangeIndex(n)
    saida = {}

    if txt["dt"]:
        saida["dt_evento"] = _converter_data(obter(txt["dt"]))
    else:
        saida["dt_evento"] = pd.Series(pd.NaT, index=idx, dtype="datetime64[ns]")

    # Semana epidemiológica SEMPRE derivada da data do evento: nunca diverge do filtro de datas,
    # mesmo que a coluna do arquivo tenha semanas erradas (ex.: SE -103992/2020)
    saida["Semana epidemiológica"] = _semana_epidemiologica(saida["dt_evento"])

    for nome_final, chave in [
        ("Núcleo de Vigilância", "nurv"),
        ("Região Administrativa", "ra"),
        ("Atividade", "ativ"),
        ("Agente", "ag"),
    ]:
        if txt[chave]:
            saida[nome_final] = _texto(obter(txt[chave]), "Não Informado")
        else:
            saida[nome_final] = pd.Series("Não Informado", index=idx)

    for nome_std, c_orig in num.items():
        ignora_vazio = nome_std in COLUNAS_VAZIO_IGNORADO
        if c_orig:
            saida[nome_std] = _para_numerico(obter(c_orig), manter_vazio=ignora_vazio)
        elif ignora_vazio:
            saida[nome_std] = pd.Series(np.nan, index=idx, dtype="float64")
        else:
            saida[nome_std] = pd.Series(0, index=idx, dtype="int32")

    return pd.DataFrame(saida)


def _ler_parquet_enxuto(caminho):
    """Lê o parquet só com as colunas necessárias e textos já em formato compacto."""
    import pyarrow as pa
    import pyarrow.parquet as pq

    esquema = pq.read_schema(caminho)
    txt, num, usar = _resolver_colunas(esquema.names)
    _validar_colunas(esquema.names, num)
    _log(f"parquet: {len(esquema.names)} colunas no arquivo, {len(usar)} serão lidas")
    textos = []
    for chave, c in txt.items():
        if not c:
            continue
        tipo = esquema.field(c).type
        if pa.types.is_string(tipo) or pa.types.is_large_string(tipo):
            textos.append(c)
    tabela = pq.read_table(caminho, columns=usar or None, read_dictionary=textos or None)
    _log(f"parquet lido: {tabela.num_rows:,} linhas, {tabela.nbytes / 1e6:.0f} MB em memória (Arrow)")
    base = _montar_base(lambda nome: tabela.column(nome).to_pandas(), tabela.num_rows, txt, num)
    del tabela
    _log(f"base montada: {len(base):,} linhas, {base.memory_usage(deep=True).sum() / 1e6:.0f} MB")
    return base


# cache_resource guarda UM objeto na memória (sem copiar a cada interação do usuário)
def _diagnosticar(base):
    """Resumo no log do servidor (Manage app): mostra se as colunas-chave chegaram preenchidas."""
    _log(f"base: {len(base):,} linhas | datas válidas: {int(base['dt_evento'].notna().sum()):,} | "
         f"semanas distintas: {base['Semana epidemiológica'].nunique()}")
    for nome in ["Total Imóveis", COL_MEDIA_VISITA, "Pend. Agente", "% Pend. Agente"]:
        col = base[nome]
        _log(f"coluna '{nome}': {int(col.notna().sum()):,} de {len(col):,} preenchidas | "
             f"soma {col.sum():,.1f} | média {col.mean():.2f}")


@st.cache_resource(ttl="6h", show_spinner="Carregando dados...")
def carregar_dados():
    base = _carregar_base()
    _diagnosticar(base)
    return base


def _carregar_base():
    # 1. .parquet — caminho de baixo consumo de memória
    if os.path.exists(CAMINHO_PARQUET):
        _log("carregar_dados: iniciando leitura do parquet")
        try:
            base = _ler_parquet_enxuto(CAMINHO_PARQUET)
            if not base.empty:
                return base
        except ArquivoInvalido:
            raise
        except Exception:
            _log("ERRO na leitura enxuta (usando reserva):\n" + traceback.format_exc())
        # 1b. Reserva: leitura simples apenas das colunas necessárias
        try:
            import pyarrow.parquet as pq
            txt, num, usar = _resolver_colunas(pq.read_schema(CAMINHO_PARQUET).names)
            _validar_colunas(pq.read_schema(CAMINHO_PARQUET).names, num)
            df = pd.read_parquet(CAMINHO_PARQUET, engine="pyarrow", columns=usar or None)
            if not df.empty:
                _log(f"leitura reserva: {len(df):,} linhas")
                return _montar_base(lambda nome: df[nome], len(df), txt, num)
        except ArquivoInvalido:
            raise
        except Exception:
            _log("ERRO na leitura reserva:\n" + traceback.format_exc())

    # 2. Reserva: .csv (também lendo só as colunas necessárias)
    if os.path.exists(CAMINHO_CSV):
        for sep in [";", ","]:
            for enc in ["utf-8-sig", "latin1", "cp1252"]:
                try:
                    cab = pd.read_csv(CAMINHO_CSV, sep=sep, encoding=enc, nrows=0)
                    if len(cab.columns) <= 1:
                        continue
                    txt, num, usar = _resolver_colunas(list(cab.columns))
                    _validar_colunas(list(cab.columns), num)
                    df = pd.read_csv(CAMINHO_CSV, sep=sep, encoding=enc,
                                     usecols=usar or None, low_memory=False)
                    if not df.empty:
                        return _montar_base(lambda nome: df[nome], len(df), txt, num)
                except ArquivoInvalido:
                    raise
                except Exception:
                    continue

    raise FileNotFoundError(
        f"Não foi possível carregar o arquivo '{NOME_BASE}' (.parquet ou .csv) em: {DIRETORIO_SCRIPT}"
    )


_log("chamando carregar_dados()")
try:
    df_raw = carregar_dados()
except Exception as _erro:
    _log(f"FALHA ao carregar dados: {_erro}")
    st.error(f"❌ {_erro}")
    st.stop()
_log(f"dados prontos: {len(df_raw):,} linhas")

# Se o arquivo não carregou, para aqui (evita KeyError nas linhas seguintes)
if df_raw.empty:
    st.stop()

df = df_raw  # sem .copy(): economiza memória (df_raw nunca é alterado depois)

# ----------------------------------------------------
# 3. TÍTULO, BOTÕES DE AÇÃO E FILTROS COMPACTOS
# ----------------------------------------------------
st.title("Painel Antivetorial")

for _col in ["Dias Trabalhados", "% Pend. Agente", "Pend. Agente"]:
    if df_raw[_col].notna().sum() == 0:
        st.warning(
            f"A coluna '{_col}' não foi encontrada ou está toda vazia no arquivo de dados; "
            "os cartões que dependem dela aparecem como —. Confira a planilha e gere o parquet de novo "
            "com o preparar_parquet.py."
        )

col_b1, col_b2, col_b3 = st.columns([2, 1, 1])

with col_b2:
    if st.button("🔄 Atualizar Dados", use_container_width=True):
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

with col_b3:
    # O botão é preenchido depois dos filtros (evita gerar um CSV gigante
    # com a base inteira antes mesmo da página abrir)
    espaco_download = st.empty()

st.markdown("---")

# Filtros: ficam em "rascunho" (w_*) até clicar em Filtrar; o painel inteiro usa os valores aplicados (a_*)
try:
    from zoneinfo import ZoneInfo
    hoje = datetime.datetime.now(ZoneInfo("America/Sao_Paulo")).date()
except Exception:
    hoje = datetime.date.today()
dt_ini_padrao = hoje.replace(day=1)   # início do mês atual
dt_fim_padrao = hoje                  # dia de hoje

FILTROS_PADRAO = {"dt_ini": dt_ini_padrao, "dt_fim": dt_fim_padrao,
                  "se": [], "nurv": [], "ra": [], "ativ": [], "ag": []}

def _padrao(k):
    v = FILTROS_PADRAO[k]
    return list(v) if isinstance(v, list) else v

for k in FILTROS_PADRAO:
    st.session_state.setdefault("w_" + k, _padrao(k))
    st.session_state.setdefault("a_" + k, _padrao(k))

def aplicar_filtros():
    for k in FILTROS_PADRAO:
        v = st.session_state["w_" + k]
        st.session_state["a_" + k] = _padrao(k) if v is None else (list(v) if isinstance(v, list) else v)

def limpar_filtros():
    for k in FILTROS_PADRAO:
        st.session_state["w_" + k] = _padrao(k)
        st.session_state["a_" + k] = _padrao(k)

with st.expander("🔍 FILTROS DE PESQUISA", expanded=True):
    c1, c2, c3, c4, c5, c6 = st.columns(6)

    with c1:
        st.date_input("De (Data do Evento)", key="w_dt_ini", format="DD/MM/YYYY")
    with c2:
        st.date_input("Até (Data do Evento)", key="w_dt_fim", format="DD/MM/YYYY")
    with c3:
        opts = sorted([x for x in df_raw["Semana epidemiológica"].dropna().unique() if x != "N/A"], key=chave_se)
        st.multiselect("Semana epidemiológica", opts, key="w_se")
    with c4:
        opts = sorted([x for x in df_raw["Núcleo de Vigilância"].dropna().unique() if x != "Não Informado"])
        st.multiselect("Núcleo de Vigilância", opts, key="w_nurv")
    with c5:
        opts = sorted([x for x in df_raw["Região Administrativa"].dropna().unique() if x != "Não Informado"])
        st.multiselect("Região Administrativa", opts, key="w_ra")
    with c6:
        opts = sorted([x for x in df_raw["Atividade"].dropna().unique() if x != "Não Informado"])
        st.multiselect("Atividade", opts, key="w_ativ")

    c_ag1, c_ag2, c_ag3 = st.columns([4, 1, 1])
    with c_ag1:
        opts = sorted([x for x in df_raw["Agente"].dropna().unique() if x != "Não Informado"])
        st.multiselect("Agente", opts, key="w_ag")
    with c_ag2:
        st.markdown("<br>", unsafe_allow_html=True)
        st.button("🔎 Filtrar", on_click=aplicar_filtros, type="primary", use_container_width=True)
    with c_ag3:
        st.markdown("<br>", unsafe_allow_html=True)
        st.button("🧹 Limpar todos os filtros", on_click=limpar_filtros, use_container_width=True)

_dt_ini = st.session_state["a_dt_ini"] or dt_ini_padrao
_dt_fim = st.session_state["a_dt_fim"] or dt_fim_padrao
_pendentes = any(st.session_state["w_" + k] != st.session_state["a_" + k] for k in FILTROS_PADRAO)
st.caption(
    f"Filtro aplicado: {_dt_ini.strftime('%d/%m/%Y')} a {_dt_fim.strftime('%d/%m/%Y')}"
    + ("  |  ⚠️ há alterações ainda não aplicadas: clique em **Filtrar**." if _pendentes else "")
)

# Aplicação Otimizada dos Filtros (vale para TODO o painel: cartões, gráficos e exportação)
mask = pd.Series(True, index=df.index)
if df["dt_evento"].notna().any():
    mask &= (df["dt_evento"] >= pd.Timestamp(_dt_ini)) & (df["dt_evento"] < pd.Timestamp(_dt_fim) + pd.Timedelta(days=1))
if st.session_state["a_se"]: mask &= df["Semana epidemiológica"].isin(st.session_state["a_se"])
if st.session_state["a_nurv"]: mask &= df["Núcleo de Vigilância"].isin(st.session_state["a_nurv"])
if st.session_state["a_ra"]: mask &= df["Região Administrativa"].isin(st.session_state["a_ra"])
if st.session_state["a_ativ"]: mask &= df["Atividade"].isin(st.session_state["a_ativ"])
if st.session_state["a_ag"]: mask &= df["Agente"].isin(st.session_state["a_ag"])

df = df[mask]
_log(f"filtros aplicados: {len(df):,} linhas")

# Textos em formato compacto (categoria) viram texto comum só nas linhas filtradas,
# para os gráficos/agrupamentos se comportarem exatamente como antes
df = df.assign(**{
    _c: df[_c].astype(str)
    for _c in ["Semana epidemiológica", "Núcleo de Vigilância", "Região Administrativa", "Atividade", "Agente"]
    if isinstance(df[_c].dtype, pd.CategoricalDtype)
})

def _gerar_csv():
    return df.to_csv(index=False, sep=";", encoding="utf-8-sig")

try:
    # Versões novas do Streamlit só geram o CSV quando o usuário clica
    espaco_download.download_button(
        label="📥 Exportar Dados (CSV)",
        data=_gerar_csv,
        file_name="Dados_Filtrados_Antivetorial.csv",
        mime="text/csv",
        use_container_width=True,
    )
except Exception:
    espaco_download.download_button(
        label="📥 Exportar Dados (CSV)",
        data=_gerar_csv(),
        file_name="Dados_Filtrados_Antivetorial.csv",
        mime="text/csv",
        use_container_width=True,
    )

st.markdown("---")

# ----------------------------------------------------
# 4. SEÇÃO: ÍNDICES
# ----------------------------------------------------
st.header("ÍNDICES")
_log("seção: ÍNDICES")

col_ind_esq, col_ind_dir = st.columns([1, 2])

with col_ind_esq:
    tot_insp = df["Total Inspecionados"].sum()
    tot_pos = df["Imov. Pos. Ae aeg."].sum()
    iip_val = (tot_pos / tot_insp * 100) if tot_insp > 0 else 0.0
    
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Índice de Infestação Predial (IIP)</div>
            <div class="metric-number">{formatar_numero_br(iip_val, casas=2, eh_porcentagem=True)}</div>
            <div>{classificar_iip(iip_val)}</div>
        </div>
    """, unsafe_allow_html=True)
    
    tot_dep_pos = df["Dep. Pos. Ae aeg."].sum()
    ib_val = (tot_dep_pos / tot_insp * 100) if tot_insp > 0 else 0.0
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Índice de Breteau (IB)</div>
            <div class="metric-number">{formatar_numero_br(ib_val, casas=2, eh_porcentagem=False)}</div>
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
    
    den_itr = df["Total Dep. Pos. Ae aeg."].sum()
    itr_data = []
    for col_k, label_v in dep_cols_itr:
        val_k = df[col_k].sum()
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
# 4B. SEÇÃO: ACESSO E PENDÊNCIAS (logo abaixo de ÍNDICES)
# ----------------------------------------------------
st.header("ACESSO E PENDÊNCIAS")
_log("seção: ACESSO E PENDÊNCIAS")

# Imóveis pendentes = soma de "Pend. Agente"; Pendência de visitas (%) = pendentes ÷ Total Imóveis × 100
_tem_pend = df["Pend. Agente"].notna()
tot_pend = df.loc[_tem_pend, "Pend. Agente"].sum() if _tem_pend.any() else np.nan
_den_pend = df.loc[_tem_pend, "Total Imóveis"].sum()
pct_pend = (tot_pend / _den_pend * 100) if (_tem_pend.any() and _den_pend > 0) else np.nan

c_ap1, c_ap2, c_ap3, c_ap4, c_ap5 = st.columns(5)

with c_ap1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis fechados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Fech."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis recusados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Recus."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis recuperados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Recup."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis pendentes</div>
            <div class="metric-number">{formatar_ou_traco(tot_pend)}</div>
        </div>
    """, unsafe_allow_html=True)
with c_ap5:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Pendência de visitas (%)</div>
            <div class="metric-number">{"—" if pd.isna(pct_pend) else formatar_numero_br(pct_pend, casas=2, eh_porcentagem=True)}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 5. SEÇÃO: VISÃO GERAL
# ----------------------------------------------------
st.header("VISÃO GERAL")
_log("seção: VISÃO GERAL")

col_vg1, col_vg2 = st.columns(2)

with col_vg1:
    df_se_insp = df.groupby("Semana epidemiológica")["Total Inspecionados"].sum().reset_index()
    df_se_insp = df_se_insp.sort_values(by="Semana epidemiológica", key=lambda s: s.map(chave_se))
    fig_se1 = px.bar(
        df_se_insp, x="Semana epidemiológica", y="Total Inspecionados",
        title="Imóveis inspecionados por semana epidemiológica", color_discrete_sequence=[HEX_PRIMARY]
    )
    fig_se1.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"))
    st.plotly_chart(fig_se1, use_container_width=True)

with col_vg2:
    df_se_iip = df.groupby("Semana epidemiológica").agg({"Imov. Pos. Ae aeg.": "sum", "Total Inspecionados": "sum"}).reset_index()
    df_se_iip = df_se_iip.sort_values(by="Semana epidemiológica", key=lambda s: s.map(chave_se))
    df_se_iip["IIP"] = np.where(df_se_iip["Total Inspecionados"] > 0, (df_se_iip["Imov. Pos. Ae aeg."] / df_se_iip["Total Inspecionados"]) * 100, 0.0)
    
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
    df_sit = pd.DataFrame([{"Situação": label, "Total": df[col].sum()} for col, label in sit_map]).sort_values(by="Total", ascending=False)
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
    df_dep_insp = pd.DataFrame([{"Tipo": label, "Total": df[col].sum()} for col, label in dep_insp_ordem])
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
if len(df) > 0:
    df_ra_iip = df.groupby("Região Administrativa").agg({"Imov. Pos. Ae aeg.": "sum", "Total Inspecionados": "sum"}).reset_index()
    df_ra_iip["IIP (%)"] = np.where(df_ra_iip["Total Inspecionados"] > 0, (df_ra_iip["Imov. Pos. Ae aeg."] / df_ra_iip["Total Inspecionados"]) * 100, 0.0)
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
    
    # Ordem: Risco primeiro, depois Alerta, depois Satisfatório; dentro de cada grupo, do maior IIP para o menor
    df_ra_iip["_grupo"] = df_ra_iip["IIP (%)"].map(lambda v: 0 if v > 3.9 else (1 if v >= 1.0 else 2))
    df_ra_grid = df_ra_iip.sort_values(
        ["_grupo", "IIP (%)", "Região Administrativa"], ascending=[True, False, True]
    ).reset_index(drop=True)

    st.write("**Classificação por Região Administrativa:**")
    cols_grid = st.columns(4)
    for idx, row in df_ra_grid.iterrows():   # idx = posição já ordenada (antes usava o índice antigo e embaralhava)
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
    df_ra_insp = df.groupby("Região Administrativa")["Total Inspecionados"].sum().reset_index().sort_values(by="Total Inspecionados", ascending=False)
    df_ra_insp["Texto"] = df_ra_insp["Total Inspecionados"].apply(formatar_numero_br)
    fig_ra_insp = px.bar(
        df_ra_insp, x="Total Inspecionados", y="Região Administrativa", orientation="h", text="Texto",
        title="Imóveis Inspecionados por Região Administrativa", color_discrete_sequence=[HEX_PRIMARY]
    )
    fig_ra_insp.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_ra_insp, use_container_width=True)

with col_ra_b:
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
    df_nu_insp = df.groupby("Núcleo de Vigilância")["Total Inspecionados"].sum().reset_index().sort_values(by="Total Inspecionados", ascending=False)
    df_nu_insp["Texto"] = df_nu_insp["Total Inspecionados"].apply(formatar_numero_br)
    fig_nu_insp = px.bar(
        df_nu_insp, x="Total Inspecionados", y="Núcleo de Vigilância", orientation="h", text="Texto",
        title="Imóveis Inspecionados por Núcleo", color_discrete_sequence=[HEX_PRIMARY]
    )
    fig_nu_insp.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_nu_insp, use_container_width=True)

with col_nu_b:
    df_nu_pend = df.groupby("Núcleo de Vigilância")["Pend. Agente"].sum().reset_index().sort_values(by="Pend. Agente", ascending=False)
    df_nu_pend["Texto"] = df_nu_pend["Pend. Agente"].apply(formatar_numero_br)
    fig_nu_pend = px.bar(
        df_nu_pend, x="Pend. Agente", y="Núcleo de Vigilância", orientation="h", text="Texto",
        title="Pendências por Núcleo", color_discrete_sequence=[HEX_SECONDARY]
    )
    fig_nu_pend.update_layout(paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"), yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig_nu_pend, use_container_width=True)

# TOP 10 Agentes
def _barras_top10(dados, titulo, cor, crescente):
    """TOP 10 só com números inteiros >= 0. Empate (ex.: vários agentes com 0) fica em ordem alfabética."""
    dados = dados.copy()
    dados["Pend. Agente"] = np.rint(dados["Pend. Agente"].clip(lower=0)).astype("int64")
    dados = dados.sort_values(["Pend. Agente", "Agente"], ascending=[crescente, True]).head(10).reset_index(drop=True)
    dados["Texto"] = dados["Pend. Agente"].map(formatar_numero_br)
    maior = int(dados["Pend. Agente"].max()) if len(dados) else 0
    fig = px.bar(
        dados, x="Pend. Agente", y="Agente", orientation="h", text="Texto",
        title=titulo, color_discrete_sequence=[cor]
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_layout(
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, font=dict(color=HEX_TEXT, weight="bold"),
        # eixo começa em 0 e só mostra inteiros (nunca negativo nem 0,5)
        xaxis=dict(range=[0, max(1, maior * 1.15)], tickformat="d", dtick=1 if maior <= 10 else None),
        # a ordem da tabela (já desempatada por nome) é a ordem do gráfico, de cima para baixo
        yaxis=dict(categoryorder="array", categoryarray=list(dados["Agente"]), autorange="reversed"),
    )
    return fig

col_top1, col_top2 = st.columns(2)

if len(df) > 0:
    df_ag_pend = df[df["Agente"] != "Não Informado"].groupby("Agente")["Pend. Agente"].sum(min_count=1).dropna().reset_index()

    with col_top1:
        st.plotly_chart(_barras_top10(df_ag_pend, "TOP 10 Agentes com MENOS Pendências", HEX_PRIMARY, True), use_container_width=True)

    with col_top2:
        st.plotly_chart(_barras_top10(df_ag_pend, "TOP 10 Agentes com MAIS Pendências", HEX_SECONDARY, False), use_container_width=True)

st.markdown("---")

# ----------------------------------------------------
# 6. SEÇÃO: COBERTURA OPERACIONAL
# ----------------------------------------------------
st.header("COBERTURA OPERACIONAL")
_log("seção: COBERTURA OPERACIONAL")
c_co1, c_co2, c_co3 = st.columns(3)

with c_co1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis visitados</div>
            <div class="metric-number">{formatar_numero_br(df["Total Imóveis"].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_co2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis inspecionados</div>
            <div class="metric-number">{formatar_numero_br(df["Total Inspecionados"].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_co3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis fechados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Fech."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 7. SEÇÃO: SITUAÇÃO ENTOMOLÓGICA
# ----------------------------------------------------
st.header("SITUAÇÃO ENTOMOLÓGICA")
_log("seção: SITUAÇÃO ENTOMOLÓGICA")
c_se1, c_se2, c_se3 = st.columns(3)

with c_se1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis positivos (Ae. aegypti)</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Pos. Ae aeg."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_se2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos positivos (Ae. aegypti)</div>
            <div class="metric-number">{formatar_numero_br(df["Dep. Pos. Ae aeg."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_se3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis positivos (outros culicídeos)</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Pos. outros culicídeos"].sum())}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 8. SEÇÃO: CONTROLE VETORIAL
# ----------------------------------------------------
st.header("CONTROLE VETORIAL")
_log("seção: CONTROLE VETORIAL")
c_cv1, c_cv2, c_cv3, c_cv4 = st.columns(4)

with c_cv1:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Imóveis tratados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. Trat."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_cv2:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos tratados</div>
            <div class="metric-number">{formatar_numero_br(df["Dep. Trat."].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_cv3:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Depósitos eliminados</div>
            <div class="metric-number">{formatar_numero_br(df["Dep. Eliminados"].sum())}</div>
        </div>
    """, unsafe_allow_html=True)
with c_cv4:
    st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Pontos estratégicos tratados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. PE - depósitos tratados"].sum())}</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("---")

# ----------------------------------------------------
# 9. SEÇÃO: PRODUTIVIDADE E ESFORÇO
# ----------------------------------------------------
st.header("PRODUTIVIDADE E ESFORÇO")
_log("seção: PRODUTIVIDADE E ESFORÇO")

if len(df) > 0:
    agentes_validos = df[df["Agente"] != "Não Informado"]
    qtd_agentes = len(agentes_validos["Agente"].unique())
    # Pessoa-dia = pares distintos Agente x dia com lançamento no período filtrado.
    # ("Dias Trabalhados" é um contador acumulado por agente; somá-lo superestimaria o período.)
    pessoa_dia = agentes_validos.groupby("Agente")["dt_evento"].apply(lambda s: s.dt.normalize().nunique()).sum() if df["dt_evento"].notna().any() else 0
    
    tot_insp_prod = df["Total Inspecionados"].sum()
    insp_pessoa_dia = (tot_insp_prod / pessoa_dia) if pessoa_dia > 0 else 0.0
    
else:
    qtd_agentes = 0
    pessoa_dia = 0
    insp_pessoa_dia = 0.0

c_pe1, c_pe2, c_pe3, c_pe4 = st.columns(4)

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
            <div class="metric-label">Pontos Estratégicos visitados</div>
            <div class="metric-number">{formatar_numero_br(df["Imov. PE"].sum())}</div>
        </div>
    """, unsafe_allow_html=True)

# Diagrama de Dispersão
st.header("IMÓVEIS VISITADOS POR AGENTE/ DIA (PADRÃO: 20/DIA)")
df_disp_base = df[(df["Agente"] != "Não Informado") & df["dt_evento"].notna()]
if len(df_disp_base) > 0:
    # um ponto por agente, dentro do filtro selecionado:
    #   x = dias trabalhados no período (datas distintas com lançamento) | y = média de imóveis visitados por dia nesse período
    df_disp_ag = (
        df_disp_base.assign(Data=df_disp_base["dt_evento"].dt.normalize())
        .groupby("Agente", as_index=False)
        .agg(**{"Dias Trabalhados": ("Data", "nunique"), "Total Imóveis": ("Total Imóveis", "sum")})
    )
    df_disp_ag["Média de Imóveis Visitados / Dia"] = (df_disp_ag["Total Imóveis"] / df_disp_ag["Dias Trabalhados"]).round(1)

    fig_disp = px.scatter(
        df_disp_ag, x="Dias Trabalhados", y="Média de Imóveis Visitados / Dia",
        hover_data={"Agente": True, "Dias Trabalhados": True, "Total Imóveis": ":,.0f", "Média de Imóveis Visitados / Dia": ":.1f"},
        color_discrete_sequence=[HEX_PRIMARY],
        title="Média de imóveis visitados por agente no período filtrado"
    )
    fig_disp.update_traces(marker=dict(size=10, opacity=0.8))
    fig_disp.add_hline(
        y=20, line_dash="solid", line_color="red",
        annotation_text="média de visita/agente/dia (20)", annotation_position="top left"
    )

    max_val_y = max(df_disp_ag["Média de Imóveis Visitados / Dia"].max(), 40)
    max_dias = int(df_disp_ag["Dias Trabalhados"].max())
    fig_disp.update_layout(
        paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
        font=dict(color=HEX_TEXT, weight="bold"),
        xaxis=dict(title="Dias trabalhados no período", tickformat="d", dtick=1 if max_dias <= 31 else None, range=[0, max_dias + 1]),
        yaxis=dict(title="Média de imóveis visitados por dia", dtick=20, range=[0, max_val_y + 10]),
    )
    st.plotly_chart(fig_disp, use_container_width=True)
else:
    st.info("Sem dados para o filtro selecionado.")

st.markdown("---")

# 11. RODAPÉ DE AUTORIA
# ----------------------------------------------------
st.markdown(
    f"""
    <div style="text-align: left; color: {HEX_TEXT}; margin-top: 30px; padding: 10px; font-size: 12px; font-weight: bold;">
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

_log("página completa renderizada")
