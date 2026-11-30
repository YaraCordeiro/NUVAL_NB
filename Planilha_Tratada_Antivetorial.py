import io
import unicodedata
import os
import urllib.parse
import urllib.request
import pandas
import pandas as pd
import re
from datetime import datetime
from collections import Counter

# PASSO 1 - UNIFICAR PLANILHAS EM UM ÚNICO CSV
print("\n Iniciando o passo 1...")

# 1. Lista de planilhas com seus respectivos anos e IDs do Google Sheets
print("\n Pegando as planilhas do Google Sheets e unificando em um único CSV...")
planilhas_info = [
    {"ano": "2020", "id": "1vo8ZDAXkG-6ETVVD7v6vTVAkxMxhlYh8io97bv_OERI"},
    {"ano": "2021", "id": "1aWb1zxtt4ZlEpOu-_UC6HS2H74PEEQIIWnXQttY_NUY"},
    {"ano": "2022", "id": "1cSvD2_CC34xtHI3jD9_u1ndIlQZHK7_qvkJL0m-ttTg"},
    {"ano": "2022-2023", "id": "1OMLpTmWLAtdQpxGts_fkOjX8bTI9_DAhIOfc37aaDKE"},
    {"ano": "2024-2025 (1)", "id": "1-ZU-sBE93CTavE7qdVrh926RKQd9Z5-Jts5n3Hu8RFM"},
    {"ano": "2024-2025 (2)", "id": "1BWHxY9cDEN6funSeke3OB7MOB9biaNUu99dstoEaFiI"},
    {"ano": "2025-2026", "id": "10pn83oIdyvsXpz7EttUD88-MZAfeo2d4xTNyNyCRJ0Y"},
    {"ano": "2026-2027", "id": "15o23Qn6ksLCCEZdUlMRFNXl0inxNVSwkTp9KmxBFddM"},
]

renomear_variacoes = {
    "Imov Resid.": "Imov. Residencial",
    "Imov Coml.": "Imov. Comercial",
    "Imov. PE - depósito tratado": "Imov. PE - depósitos tratados",
}

# 2. Lista de colunas principais a serem mantidas na ordem desejada
colunas_principais = [
    "Data do evento",
    "Núcleo de Vigilância",
    "Agente",
    "Função",
    "Atividade",
    "Zona",
    "Região Administrativa",
    "Tipo de visita domiciliar",
    "Imov. Residencial",
    "Imov. Comercial",
    "Imov. TB",
    "Imov. PE",
    "Imov. Outros",
    "Imov. Fech.",
    "Imov. Recus.",
    "Imov. Recup.",
    "Imov. Trat.",
    "Dep. Trat.",
    "Larvicida",
    "Qtd larvicida",
    "Adulticida",
    "Qtd adulticida",
    "Dep. Insp.",
    "Dep. A1 Insp.",
    "Dep. A2 Insp.",
    "Dep. B Insp.",
    "Dep. C Insp.",
    "Dep. D1 Insp.",
    "Dep. D2 Insp.",
    "Dep. E Insp.",
    "Dep. Eliminados",
    "Dep. com Amostras Colet.",
    "Imov. Pos. Ae aeg.",
    "Dep. Pos. Ae aeg.",
    "Dep. A1 Pos. Ae aeg.",
    "Dep. A2 Pos. Ae aeg.",
    "Dep. B Pos. Ae aeg.",
    "Dep. C Pos. Ae aeg.",
    "Dep. D1 Pos. Ae aeg.",
    "Dep. D2 Pos. Ae aeg.",
    "Dep. E Pos. Ae aeg.",
    "Imov. Pos. outros culicídeos",
    "Dep. Pos. outros culicídeos",
    "Quantidade de ovitrampas instaladas:",
    "Quantidade de EDLs instaladas:",
]

# 3. Leitura e filtragem das planilhas, mantendo apenas as colunas principais
print("\n Filtrando colunas...")
lista_dfs = []
for idx, info in enumerate(planilhas_info, start=1):
    doc_id = info["id"]
    ano = info["ano"]

    abas = (
        ["Respostas ao formulário 1"]
        if idx == 8
        else ["1ª Aba"]
    )

    for aba in abas:
        if idx == 8:
            url_csv = f"https://docs.google.com/spreadsheets/d/{doc_id}/gviz/tq?tqx=out:csv&sheet={urllib.parse.quote(aba)}"
        else:
            url_csv = f"https://docs.google.com/spreadsheets/d/{doc_id}/export?format=csv"

        try:
            req = urllib.request.Request(
                url_csv, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req) as resp:
                df = pd.read_csv(
                    io.BytesIO(resp.read()), dtype=str, low_memory=False
                )

            if len(df) > 0 and not df.empty:
                df.columns = df.columns.astype(str).str.strip()
                df = df.rename(columns=renomear_variacoes)

                for col in colunas_principais:
                    if col not in df.columns:
                        df[col] = ""

                df = df[colunas_principais].copy()
                lista_dfs.append(df)
                print(
                    f"✓ Planilha {idx} ({ano}) | Aba '{aba}': {len(df)} linhas."
                )
        except Exception as e:
            print(f"✗ Erro na planilha {idx} ({ano}): {e}")

df_consolidado = pd.concat(lista_dfs, axis=0, ignore_index=True)

# 4. Criação e formatação das colunas calculadas
def to_num(series):
    return pd.to_numeric(
        series.astype(str)
        .str.replace(",", ".")
        .str.extract(r"(\d+\.?\d*)")[0],
        errors="coerce",
    ).fillna(0)

# 4.1. Total Imóveis (Inteiro)
cols_tot_imov = [
    "Imov. Residencial",
    "Imov. Comercial",
    "Imov. TB",
    "Imov. PE",
    "Imov. Outros",
    "Imov. Fech.",
    "Imov. Recus.",
    "Imov. Recup.",
    "Imov. Trat.",
]
tot_imov = sum(to_num(df_consolidado[c]) for c in cols_tot_imov)
df_consolidado["Total Imóveis"] = tot_imov.astype(int).astype(str)

# 4.2. Total Inspecionados (Inteiro)
cols_tot_insp = [
    "Imov. Residencial",
    "Imov. Comercial",
    "Imov. TB",
    "Imov. PE",
    "Imov. Outros",
    "Imov. Recup.",
    "Imov. Trat.",
]
tot_insp = sum(to_num(df_consolidado[c]) for c in cols_tot_insp)
df_consolidado["Total Inspecionados"] = tot_insp.astype(int).astype(str)

# 4.3. Pend. Agente (Inteiro)
soma_recup_insp = to_num(df_consolidado["Imov. Recup."]) + tot_insp
pend_agente = tot_imov - soma_recup_insp
df_consolidado["Pend. Agente"] = pend_agente.astype(int).astype(str)

# 4.4. % Pend. Agente (Decimal / Porcentagem)
pct_pend = (pend_agente / tot_imov).fillna(0)
pct_pend = pct_pend.replace([float("inf"), float("-inf")], 0)
df_consolidado["% Pend. Agente"] = (
    (pct_pend * 100)
    .round(2)
    .apply(lambda x: f"{x:.2f}%".replace(".", ","))
)

# 4.5. Total Dep. Pos. Ae aeg. (Inteiro)
cols_dep_pos = [
    "Dep. A1 Pos. Ae aeg.",
    "Dep. A2 Pos. Ae aeg.",
    "Dep. B Pos. Ae aeg.",
    "Dep. C Pos. Ae aeg.",
    "Dep. D1 Pos. Ae aeg.",
    "Dep. D2 Pos. Ae aeg.",
    "Dep. E Pos. Ae aeg.",
]
tot_dep_pos = sum(to_num(df_consolidado[c]) for c in cols_dep_pos)
df_consolidado["Total Dep. Pos. Ae aeg."] = tot_dep_pos.astype(int).astype(str)

# 4.6. Total Imov. PE Trat. (Inteiro)
tot_pe_trat = to_num(df_consolidado["Imov. PE"]) + to_num(
    df_consolidado["Imov. Trat."]
)
df_consolidado["Total Imov. PE Trat."] = tot_pe_trat.astype(int).astype(str)

# 4.7. Imóveis Positivos (Soma todas as colunas que começam com "Imov. Pos.")
cols_imov_pos = [c for c in df_consolidado.columns if c.startswith("Imov. Pos.")]
tot_imov_pos = sum(to_num(df_consolidado[c]) for c in cols_imov_pos)
df_consolidado["Imóveis Positivos"] = tot_imov_pos.astype(int).astype(str)

# 4.8. Depósitos Positivos (Soma todas as colunas que começam com "Dep. Pos.")
cols_dep_pos_todos = [c for c in df_consolidado.columns if c.startswith("Dep. Pos.")]
tot_dep_pos_todos = sum(to_num(df_consolidado[c]) for c in cols_dep_pos_todos)
df_consolidado["Depósitos Positivos"] = tot_dep_pos_todos.astype(int).astype(str)

# 2.2 CÁLCULO DA COLUNA "Semana epidemiológica" (CONFORME CALENDÁRIOS OFICIAIS SINAN 2020-2026)
def calcular_semana_epidemiologica(df):
  # Inícios das Semanas Epidemiológicas 1 (Domingo de início) de cada ano conforme os PDFs oficiais
  inicios_se1 = {
      2020: pd.Timestamp("2019-12-29"),
      2021: pd.Timestamp("2021-01-03"),
      2022: pd.Timestamp("2022-01-02"),
      2023: pd.Timestamp("2023-01-01"),
      2024: pd.Timestamp("2023-12-31"),
      2025: pd.Timestamp("2024-12-29"),
      2026: pd.Timestamp("2026-01-04"),
      2027: pd.Timestamp("2027-01-03"),
  }

  def obter_se(dt):
    if pd.isna(dt):
      return ""

    # Calcula o domingo da semana correspondente
    # No pandas dt.weekday: 0=segunda-feira ... 6=domingo
    offset_domingo = (dt.weekday() + 1) % 7
    domingo = dt - pd.Timedelta(days=offset_domingo)

    # Identifica o ano epidemiológico correspondente
    ano_epidemio = 2020
    for ano in sorted(inicios_se1.keys(), reverse=True):
      if domingo >= inicios_se1[ano]:
        ano_epidemio = ano
        break

    inicio_se1 = inicios_se1[ano_epidemio]
    num_semana = int((domingo - inicio_se1).days // 7) + 1
    return f"SE {num_semana}/{ano_epidemio}"

  texto_datas = df["Data do evento"].astype("string").str.strip()
  formato_ano_primeiro = texto_datas.str.match(
      r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}", na=False
  )
  datas_ano_primeiro = pd.to_datetime(
      texto_datas.where(formato_ano_primeiro), format="mixed", errors="coerce"
  )
  datas_dia_primeiro = pd.to_datetime(
      texto_datas.where(~formato_ano_primeiro),
      format="mixed",
      dayfirst=True,
      errors="coerce",
  )
  datas = datas_ano_primeiro.fillna(datas_dia_primeiro)
  df["Semana epidemiológica"] = datas.apply(obter_se)
  return df

df_consolidado = calcular_semana_epidemiologica(df_consolidado)

colunas_calculadas = [
    "Semana epidemiológica",
    "Total Imóveis",
    "Total Inspecionados",
    "Pend. Agente",
    "% Pend. Agente",
    "Total Dep. Pos. Ae aeg.",
    "Total Imov. PE Trat.",
    "Imóveis Positivos",
    "Depósitos Positivos",
]

# 1. Função simples para corrigir codificação e manter a acentuação perfeita
def corrigir_acentos(texto):
    if not isinstance(texto, str):
        return texto
    # Garante a forma NFC (combina letra + acento em um único caractere correto)
    # Remove também o caractere invisível BOM (\ufeff) do Excel e espaços extras
    texto_limpo = unicodedata.normalize('NFC', texto).replace('\ufeff', '').strip()
    return texto_limpo

# 2. Leitura resiliente testando as codificações do Excel no Windows (sem perder acentos)
caminho_csv = 'Planilha_Tratada_Demandas.csv'

try:
    # Tenta UTF-8-SIG (padrão do Excel moderno com acentos)
    df = pd.read_csv(caminho_csv, sep=';', encoding='utf-8-sig', dtype=str)
except (UnicodeDecodeError, Exception):
    # Fallback para Latin1 / CP1252 (padrão do Excel em português no Windows)
    df = pd.read_csv(caminho_csv, sep=';', encoding='latin1', dtype=str)

# 3. Corrige o cabeçalho mantendo a acentuação oficial
df.columns = [corrigir_acentos(col) for col in df.columns]

# 4. Corrige o texto dentro das colunas mantendo a acentuação
for col in df.select_dtypes(include=['object']).columns:
    df[col] = df[col].apply(corrigir_acentos)

# 5. Exportação do arquivo final consolidado com as colunas na ordem desejada
print("\n Exportando o arquivo final com as colunas calculadas...")
ordem_estrita = colunas_principais + colunas_calculadas
df_final = df_consolidado[ordem_estrita].fillna("")

nome_arquivo = "Planilha_Tratada_Antivetorial.csv"
caminho_saida = "Planilha_Tratada_Antivetorial.csv"
    
    # 3. Salva o arquivo CSV
try:
    # 1. Garante que o diretório existe
    diretorio = os.path.dirname(caminho_saida)
    if diretorio and not os.path.exists(diretorio):
        os.makedirs(diretorio, exist_ok=True)

    # 2. Converte valores problemáticos antes de exportar
    df_export = df_final.copy()
    
    # 3. Salva o arquivo CSV
    df_export.to_csv(
        str(caminho_saida),
        index=False,
        sep=";",
        encoding="utf-8-sig",
        errors="replace"  # Substitui caracteres inválidos sem quebrar o código
    )
    print(f"✅ Sucesso! Arquivo salvo em: {os.path.abspath(caminho_saida)}")

except Exception as e:
    print("\n❌ ERRO DETALHADO AO SALVAR:")
    print(f"Tipo do Erro: {type(e).__name__}")
    print(f"Mensagem: {e}")

print(f"✅ Sucesso! Arquivo salvo em: {os.path.abspath(caminho_saida)}")
print(f"• Arquivo final sobrescrito: '{caminho_saida}'")
print("\n--- PASSO 1 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 2 - REMOVER LINHAS DUPLICADAS
print("\n Iniciando o passo 2...")
caminho_saida = "Planilha_Tratada_Antivetorial.csv"

# 1. Carrega o arquivo gerado no Passo 1
df = pd.read_csv(
    caminho_saida,
    dtype=str,
    low_memory=False,
    sep=";",
    encoding="utf-8-sig"
)

linhas_iniciais = len(df)

# 2. Limpa espaços soltos nas extremidades das células para comparar de forma precisa
df = df.apply(lambda col: col.str.strip() if col.dtype == "object" else col)

# 3. Identifica e remove linhas onde TODAS as colunas são totalmente idênticas
df_sem_duplicadas = df.drop_duplicates(keep="first")

linhas_finais = len(df_sem_duplicadas)
duplicadas_removidas = linhas_iniciais - linhas_finais

# 4. Sobrescreve o arquivo com os dados limpos
df_sem_duplicadas.to_csv(caminho_saida, index=False, encoding="utf-8-sig")

print(f"• Linhas totalmente duplicadas apagadas: {duplicadas_removidas}")
print(f"• Linhas únicas mantidas: {linhas_finais}")
print("\n--- PASSO 2 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 3 - ARRUMAR DATAS DA COLUNA "DATA DO EVENTO"
print("\n Iniciando o passo 3...")
caminho_saida = "Planilha_Tratada_Antivetorial.csv"

def limpar_data_intervalo(valor, contem_hora=False):
    val_str = str(valor).strip()

    # 1. Nulos, lixos textuais e repetição de cabeçalho viram campo em branco ""
    if val_str.lower() in [
        "nan",
        "none",
        "",
        "0",
        "null",
        "data do evento",
        "#error!",
    ]:
        return ""

    # Preserva o horário se houver na string
    hora_str = ""
    if " " in val_str and len(val_str.split()) == 2:
        partes_espaco = val_str.split()
        data_parte = partes_espaco[0]
        hora_str = " " + partes_espaco[1]
    else:
        data_parte = val_str

    # 2. Formato contínuo de 8 dígitos sem barra (ex: 27082021 -> 27/08/2021)
    if re.match(r"^\d{8}$", data_parte):
        dia, mes, ano = data_parte[:2], data_parte[2:4], data_parte[4:]
        data_parte = f"{dia}/{mes}/{ano}"

    # 3. Falta de barra entre Mês e Ano (ex: 04/022022 -> 04/02/2022)
    elif re.match(r"^\d{1,2}/\d{6}$", data_parte):
        partes = data_parte.split("/")
        dia = partes[0].zfill(2)
        mes = partes[1][:2]
        ano = partes[1][2:]
        data_parte = f"{dia}/{mes}/{ano}"

    # 4. Formato ISO (YYYY-MM-DD)
    if re.match(r"^\d{4}-\d{2}-\d{2}", data_parte):
        partes = data_parte.split("-")
        ano, mes, dia = partes[0], partes[1], partes[2]
        data_parte = f"{dia.zfill(2)}/{mes.zfill(2)}/{ano}"

    # Padroniza separadores para '/'
    txt_limpo = re.sub(r"[.\s]+", "/", data_parte).strip("/.")
    partes = txt_limpo.split("/")

    if len(partes) != 3:
        return ""  # Descarta códigos inválidos

    dia = partes[0].zfill(2)
    mes = partes[1].zfill(2)
    ano_bruto = partes[2]

    ano = ano_bruto

    # 5. Correção de anos para a série temporal (2020 até HOJE)
    if ano_bruto in ["0201", "2001"]:
        ano = "2021"
    elif ano_bruto in ["0219", "2019"]:
        ano = "2020"
    elif len(ano_bruto) == 4 and ano_bruto.startswith("02"):
        ano = "20" + ano_bruto[2:]
    elif len(ano_bruto) == 4 and ano_bruto.startswith("00"):
        ano = "20" + ano_bruto[2:]
    elif len(ano_bruto) == 5:
        if ano_bruto.startswith("2020"):
            ano = "202" + ano_bruto[-1]
        elif ano_bruto.startswith("200"):
            ano = "20" + ano_bruto[3:]
        else:
            match = re.search(r"202[0-9]", ano_bruto)
            if match:
                ano = match.group(0)

    limite_maximo = datetime.now()

    # 6. Validação final no intervalo [2020 até HOJE]
    try:
        dt = datetime(int(ano), int(mes), int(dia))
        if 2020 <= dt.year <= limite_maximo.year and dt <= limite_maximo:
            return f"{dia}/{mes}/{ano}" + (hora_str if contem_hora else "")
        else:
            return ""
    except ValueError:
        return ""

# 3. Sobrescreve o arquivo CSV consolidado
caminho_saida = str(caminho_saida)

if isinstance(df_final, pd.DataFrame) and not df_final.empty:
    df_final.to_csv(caminho_saida, index=False, sep=";", encoding="utf-8-sig")
    print(f"✅ Arquivo salvo com sucesso em: {caminho_saida}")
else:
    print("⚠️ O DataFrame df_final está vazio ou não foi inicializado corretamente.")

print("\n--- PASSO 3 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 4 - ARRUMAR NÚCLEOS DE VIGILÂNCIA
print("\n Iniciando o passo 4...")

# 4. Qualificação da Coluna "Núcleo de Vigilância"
def limpar_coluna_nucleo_vigilancia(
    df: pd.DataFrame, coluna: str = "Núcleo de Vigilância"
) -> pd.DataFrame:
  s = df[coluna].astype(str).str.strip()

  invalidos = [
      "0",
      "-",
      "g",
      "",
      "nan",
      "none",
      "(vazio)",
      "núcleo de vigilância",
  ]
  mascara_validos = ~s.str.lower().isin(invalidos)

  df_limpo = df[mascara_validos].copy()

  def padronizar_nome(val):
    val_clean = str(val).strip()

    if "bombeiros" in val_clean.lower():
      return "Bombeiros"

    padrao = r"^(Nurval|Nurva|Nuva)\s*(.*)$"
    match = re.match(padrao, val_clean, re.IGNORECASE)

    if match:
      sufixo = match.group(2).strip()
      if sufixo:
        sufixo = sufixo[0].upper() + sufixo[1:]
        return f"Nuval {sufixo}"
      else:
        return "Nuval"

    return val_clean

  df_limpo[coluna] = df_limpo[coluna].apply(padronizar_nome)
  return df_limpo


print("\n Limpando e padronizando a coluna 'Núcleo de Vigilância'...")
df_consolidado = limpar_coluna_nucleo_vigilancia(
    df_consolidado, "Núcleo de Vigilância"
)

print("\n--- PASSO 4 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 5 - BOTAR NO CSV AS ALTERAÇÕES DE DATAS E NÚCLEOS DE VIGILÂNCIA
print("\n Iniciando o passo 5...")

if "Data do evento" in df.columns:
    df["Data do evento"] = df["Data do evento"].apply(
        lambda v: limpar_data_intervalo(v, contem_hora=False)
    )

if "Carimbo de data/hora" in df.columns:
    df["Carimbo de data/hora"] = df["Carimbo de data/hora"].apply(
        lambda v: limpar_data_intervalo(v, contem_hora=True)
    )

# Sobrescreve o arquivo com as correções já aplicadas ao DataFrame
if "Núcleo de Vigilância" in df.columns:
    df = limpar_coluna_nucleo_vigilancia(df, "Núcleo de Vigilância")

df.to_csv(caminho_saida, index=False, encoding="utf-8-sig")

print(f"• Arquivo sobrescrito: '{caminho_saida}'")
print("\n--- PASSO 5 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 6 - PADRONIZAR AGENTES
print("\n Iniciando o passo 6...")
def remover_acentos(texto):
    if not isinstance(texto, str):
        return texto
    # Decompõe os caracteres (NFD) e remove a categoria de acentos ('Mn')
    nfd = unicodedata.normalize("NFD", texto)
    texto_sem_acento = "".join([c for c in nfd if unicodedata.category(c) != "Mn"])
    # Garante a substituição de 'ç' / 'Ç' caso a decomposição não pegue
    return texto_sem_acento.replace("ç", "c").replace("Ç", "C")

palavras_remover = [
    r"nuval[a-z]*",
    r"nurva[a-z]*",
    r"agrs",
    r"avas?",
    r"asp",
    r"mot(\.|\s+of)?",
    r"ag(\.|\s+vig)?",
    r"gevac",
    r"aisipoa",
    r"cei",
    r"sob",
    r"n\.?ban",
    r"nb",
    r"brz",
    r"s\.?maria",
    r"sm",
    r"re",
    r"gua",
    r"sam",
    r"tag",
    r"par",
]
termo_institucional_regex = re.compile(
    r"\b(" + "|".join(palavras_remover) + r")\b", re.IGNORECASE
)

termo_linha_inteira_ignorar = {
    "acao interinstitucional",
    "acao interinstitucional",
    "manejo",
    "visita",
    "equipe",
    "lab",
    "ace",
    "acs",
}

def limpar_nome_agente(valor):
    if pd.isna(valor):
        return ""

    # Remove acentos antes de qualquer validação
    val_str = remover_acentos(str(valor).strip())

    if (
        not val_str
        or val_str.lower()
        in ["nan", "none", "0", "null", "#error!", "agente", "agentes"]
    ):
        return ""

    if val_str.lower() in termo_linha_inteira_ignorar:
        return ""

    # 1. Separar hífen se houver matrícula numérica (ex: Silva - 17223016 -> Silva)
    if "-" in val_str:
        partes_hifen = val_str.split("-")
        if len(partes_hifen) > 1 and re.search(r"\d+", partes_hifen[1]):
            val_str = partes_hifen[0]

    # 2. Se houver vírgula, considera o nome antes da vírgula
    partes_virgula = val_str.split(",")
    val_str = partes_virgula[0]

    # 3. Remove sufixos/termos institucionais (ex: Nuvalsob, Nuval, Nurva)
    val_str = termo_institucional_regex.sub("", val_str)

    # 4. Remove números e pontuações, mantendo apenas letras de A-Z e espaços
    val_str = re.sub(r"\d+", "", val_str)
    val_str = re.sub(r"[^a-zA-Z\s]", " ", val_str)

    palavras = val_str.split()
    if not palavras:
        return ""

    conectivos = {"de", "da", "do", "dos", "das", "e"}

    resultado = []
    for i, w in enumerate(palavras):
        w_lower = w.lower()
        if i > 0 and w_lower in conectivos:
            resultado.append(w_lower)
        else:
            # Primeira letra em Maiúscula, restante minúscula
            resultado.append(w.capitalize())

    res_final = " ".join(resultado)

    if res_final.lower() in termo_linha_inteira_ignorar or len(res_final) < 2:
        return ""

    return res_final

caminho_saida = "Planilha_Tratada_Antivetorial.csv"
df = pd.read_csv(caminho_saida, dtype=str, low_memory=False)

coluna_alvo = "Agente"

if coluna_alvo in df.columns:
    alteracoes = []
    novos_valores = []

    for idx, valor_orig in enumerate(df[coluna_alvo]):
        valor_limpo = limpar_nome_agente(valor_orig)
        novos_valores.append(valor_limpo)

        if str(valor_orig).strip() != str(valor_limpo).strip():
            alteracoes.append((idx + 2, valor_orig, valor_limpo))

    df[coluna_alvo] = novos_valores

    # Sobrescreve o arquivo CSV consolidado
    df.to_csv(caminho_saida, index=False, encoding="utf-8-sig")
    unicos_finais = [v for v in df[coluna_alvo].unique() if v != ""]

# 2. Dicionário de mapeamento: 'Nome Errado/Abreviado': 'Nome Correto'
mapeamento_nomes = {
    'Adailton Tolentino L Filho': 'Adailton Tolentino Leite Filho',
    'Adilson Texeira de Souza': 'Adilson Teixeira de Souza',
    'Alessandra Elias B Trindade': 'Alessandra Elias Batista Trindade',
    'Amanda Kelly Sousa do Nascineto': 'Amanda Kelly Sousa do Nascimento',
    'Ana Celia de Azevedo Barros': 'Ana Célia Azevedo Barros de Sousa',
    'Ana Lucia Alves Braga': 'Ana Lucia Alves Braga Neradil',
    'Ana Maria Dantas da Silva': 'Ana Maria Dantas da Silva Araujo',
    'Ana Paula Oliveira R de Carvalho': 'Ana Paula Oliveira Rod de Carvalho Souza',
    'Ana Paula Oliveira R de Cavalho': 'Ana Paula Oliveira Rod de Carvalho Souza',
    'Anderson S G Nascimento': 'Anderson Soares Galvao do Nascimento',
    'Anderson Soares Galvao Nascimento': 'Anderson Soares Galvao do Nascimento',
    'Angela Cristina': 'Angela Cristina Cruz da Costa Barros',
    'Angela Cristina C da Costa Barros': 'Angela Cristina Cruz da Costa Barros',
    'Antonio Carlos Mota': 'Antonio Carlos Motta',
    'Aparecida I de O Rodrigues': 'Aparecida Imaculada de Oliveira Rodrigues',
    'Aquiles Aroldo B Alencar': 'Aquiles Aroldo Barreto Alencar',
    'Audenia Vieira de Araujo': 'Audenir Vieira de Araujo',
    'Awdo Glayderson Carvalho': 'Awdo Glayderson Carvalho de Sousa da Silva Martins',
    'Awdo Glayderson Carvalho de Sousa Silva Martins': 'Awdo Glayderson Carvalho de Sousa da Silva Martins',
    'Bombeiro': 'Bombeiros',
    'Bombeiros Exemplo': 'Bombeiros',
    'Breno Lemos Melo': 'Breno Lemos de Melo',
    'Bruna Fonteneles de Melo Mat': 'Bruna Fonteneles de Melo',
    'Bruna Lima Mouhamad de Lima': 'Bruna Livia Mouhamad de Lima',
    'Caio Quintanilha Samapaio': 'Caio Quintalha Sampaio',
    'Camila Martins Silva': 'Camilla Martins Silva',
    'Carlos Eduardo da S Leao': 'Carlos Eduardo da Silva Leao',
    'Carlos Eduardo de M Freitas': 'Carlos Eduardo Maia de Freitas',
    'Carmelita Amorim de M Justiniano': 'Carmelita Amorim Macedo Justiniano',
    'Christiane Ferreira Woiciechoski Mat': 'Christiane Ferreira Woiciechkosi',
    'Claudia Soares Fernandes': 'Claudia Soares Fernandes Mendes',
    'Daniel Rogerio de Oliveira': 'Daniel Rogerio Oliveira',
    'Diana C M B Pereira': 'Diana Cristina Melo de Brito Pereira',
    'Divno Fernandes Curado': 'Divino Fernandes Curado',
    'Doris Arlete P de Lacerda': 'Doris Arlete Pereira de Lacerda',
    'Doris Pereira de Lacerda': 'Doris Arlete Pereira de Lacerda',
    'Ediete Alves Ramos': 'Edierte Alves Ramos',
    'Edilma Souza Araujo Lima Visit San': 'Edilma Souza Araujo Lima',
    'Elaine Cristina Goncalves': 'Elaine Cristina Goncalves Nogueira',
    'Elenilce Borges Aragao': 'Elenilce Borges Aragao Cruz',
    'Elizabete Cardoso dos Santos Aosd': 'Elizabete Cardoso dos Santos',
    'Elza Helena Brandao': 'Elza Helena Brandao Ribeiro',
    'Elza Maria Azevedo de Freitas': 'Elza Maria Azevedo Freitas',
    'Elza Maria Azevedo Defreitas': 'Elza Maria Azevedo Freitas',
    'Esmeralda de Melo Haraguchi': 'Esmeralda de Sousa Melo Haraguchi',
    'Ester Rocha Pacheco Cavalcante': 'Ester Rocha Pacheco Cavalcanti',
    'Euder Vieira': 'Euder Vieira da Silva',
    'Evanil B Nascimento': 'Evanil Bastos Nascimento',
    'Fabiana Fideles dos Santos': 'Fabiana Fidelis dos Santos',
    'Fabio Freitas Torre': 'Fabio Freitas Torres',
    'Fabio Ramos da Silva': 'Fabio Ramos Silva',
    'Fabricio da Silva': 'Fabricio da Silva Medeiros',
    'Fernanda Lima Gomes': 'Fernanda Lima Gomes Silva',
    'Fernanda Tofoli': 'Fernanda Tofoli Fernandes',
    'Flavia Almeida de Sousa': 'Flavia Almeida de Sousa Faria',
    'Flavio Fonseca Bonfim': 'Flavio Fonseca Bomfim',
    'Flavio Fonseca Bomfim Junior Mat': 'Flavio Fonseca Bomfim Junior',
    'Franscico Sales Alve do Nascimento': 'Francisco Sales Alves do Nascimento',
    'Franscisco das Chagas de O Martins': 'Francisco das Chagas de O Martins',
    'Gabriel de Jesus do Nascimento': 'Gabriel de Jesus Nascimento',
    'Gabriela Elise Silva Cavalcente': 'Gabriela Elise Silva Cavalcante',
    'Generoso Almeida Oliveira': 'Generoso Almeida de Oliveira',
    'Genia Maria Soares Amorim': 'Genia Maria Soares de Amorim',
    'Geny Pereira Sales': 'Geny Pereira de Sales',
    'Gianny Kelly F Dias': 'Gianny Kelly Fernandes Dias',
    'Gil Enderson Menezes de Souza': 'Gil Enderson Menezes de Sousa',
    'Giselle da Souza W dos Santos': 'Giselle de Souza Wencelewski dos Santos',
    'Giselle de Souza Wencelewiski dos Santos': 'Giselle de Souza Wencelewski dos Santos',
    'Giselle de Souza Wencelwski dos Santos': 'Giselle de Souza Wencelewski dos Santos',
    'Glaucia Pereira de Araujo': 'Glaucia Pereira de Araujo Morais',
    'Glauco Tavares dos Santos': 'Glaucio Tavares dos Santos',
    'Hayeska Yasmin Inacio de Paiva': 'Hayesca Yasmin Inacio de Paiva',
    'Herbeth Warley Araujo Cardoso': 'Herberth Warley Araujo Cardoso',
    'Herica Cristina Marques P Bassani': 'Herica Cristina Marques Pereira Bassani',
    'Hirlla Vanessa S de Assis': 'Hirlla Vanessa Santana de Assis Botelho',
    'Hugo de Oliveira': 'Hugo de Oliveira Almeida',
    'Hugo de Oliveira Almeida Mat': 'Hugo de Oliveira Almeida',
    'Inara Zugno Reis Mat': 'Inara Zugno Reis',
    'Isabella Eduarda da Siilva Ribeiro': 'Isabella Eduarda da Silva Ribeiro',
    'Ivan Gomes Alcancao': 'Ivan Gomes de Alarcao',
    'Ivianne Gorete Guerreiro Pinheiro': 'Ivianne Gorette Guerreiro Pinheiro',
    'Izabel Oliveira': 'Izabel Pereira Oliveira',
    'Izabel Pereira de Oliveira': 'Izabel Pereira Oliveira',
    'Izilma Caludiano dos Santos': 'Izilma Claudino dos Santos Oliveira',
    'Izilma Claudino Santos Oliveira': 'Izilma Claudino dos Santos Oliveira',
    'Jandira dos Santos S Miranda Vieira': 'Jandira dos Santos Souza Miranda Vieira',
    'Jandira dos Santos Souza M Vieira': 'Jandira dos Santos Souza Miranda Vieira',
    'Janne Cristina Monteiro Martins': 'Jane Cristina Monteiro Martins',
    'Janne Rosa de Jesus Gomes': 'Jane Rosa de Jesus Gomes',
    'Jaqueline Maria de Oliveira da Silva': 'Jaqueline Maria Oliveira da Silva',
    'Jesica dos Santos Bruno': 'Jessica dos Santos Bruno',
    'Jessica Livia de Souza Dias': 'Jessica Livia de Sousa Dias',
    'Joao Batista Ferreira Sousa': 'Joao Batista Ferreira de Sousa',
    'Joao Vitor Basiilio Ibiapina': 'Joao Vitor Basilio Ibiapina',
    'Jose Alberto T do Amaral': 'Jose Alberto Teixeira do Amaral',
    'Jose Aparecido Miranda de Oliveira': 'Jose Aparecido Miranda Oliveira',
    'Jose Luis': 'Jose Luiz da Silva Pacheco',
    'Jose Luiz da Silva': 'Jose Luiz da Silva Pacheco',
    'Jose Rodrigues da Silva Aosd': 'Jose Rodrigues da Silva',
    'Jose Silvio V Santos': 'Jose Silvio Valerio Santos Junior',
    'Jose William Angelo de Godoi': 'Jose Willian Angelo de Godoi',
    'Joyce Limhares da Silva': 'Joyce Linhares da Silva',
    'Juarez Sidney Araruna': 'Juarez Sidney de Almeida Araruna',
    'Jucimario Ribeiro da Costa': 'Jucimario Ribeiro Costa',
    'Julia Gabriela Bitencourt da Silva': 'Julia Gabriela Bitencourt da Silveira',
    'Juliana Rodrigues de Almeida': 'Juliana Rodrigues de Almeida Macedo',
    'Julio Alves de Oliveira Neto': 'Julio Alves Oliveira Neto',
    'Karla Chisthine Rosa': 'Karla Christine Rosa Fonseca',
    'Karla Chistine Rosa': 'Karla Christine Rosa Fonseca',
    'Keila Neiva Farias': 'Keila Neiva Farias de Oliveira',
    'Laci Ribero Lino': 'Laci Ribeiro Lino',
    'Leandro Almeida V de Sa': 'Leandro Almeida Vieira Sa',
    'Leilah Mayara F Ribeiro': 'Leilah Mayara Fonseca Ribeiro',
    'Lelia de Souza Dutra': 'Lelia de Souza Dutra Soares',
    'Lidia Escorcia Pereira': 'Lidia Escocia Pereira',
    'Lilian Rosa da Silva': 'Lilian Rosa da Silva Menezes',
    'Lindinalva da Silva': 'Lindinalva da Silva Moreira',
    'Lindomar P dos Santos': 'Lindomar Pereira dos Santos',
    'Lorena Bottentuit Cardoso Penha Mat X': 'Lorena Bottentuit Cardoso Penha',
    'Lorena Bottentuit Cardoso Penha X': 'Lorena Bottentuit Cardoso Penha',
    'Lourena Bottetuit Cardoso Penha': 'Lorena Bottentuit Cardoso Penha',
    'Luan Valentim Gomes Furtado Mat': 'Luan Valetim Gomes Furtado',
    'Lucas Henrique P Mesquita': 'Lucas Henrique Pinto Mesquita',
    'Lucia Angelica Coelho da S Santos': 'Lucia Angelica Coelho da Silva Santos',
    'Luciana Alves Dearaujo': 'Luciana Alves de Araujo',
    'Luciano Falluh Teixeira X': 'Luciano Falluh Teixeira',
    'Luciene Alves dos Santos Correia': 'Luciene Alves dos Santos Correa',
    'Luciene de Oliveira Machado': 'Luciene Oliveira Machado',
    'Lucilene Martins do Santos Ono': 'Lucilene Martins dos Santos Ono',
    'Lueji Bernardo Tolledo Dias Mat': 'Lueji Bernardo Tolledo Dias',
    'Luiz Carlos Bitencourt': 'Luiz Carlos Bittencourt',
    'Marcela Cosmo Batista': 'Marcela Cosmo Batista Mat X',
    'Marcia Cristina Almeida': 'Marcia Cristina Almeida da Silva',
    'Marcia Rejanne Olimpio Golveia': 'Marcia Rejane Olimpio Golveia',
    'Maria Aparecida Santos Souza': 'Maria Aparecida dos Santos Souza',
    'Maria do Rosario de Souza': 'Maria do Rosario Souza',
    'Maria Gilmar A D de Freitas': 'Maria Gilmar Araujo Dias de Freitas',
    'Maria Inacia C Mascarenhas': 'Maria Inacia Cardoso Mascarenhas Ferro',
    'Maria Katarine Costa L Gontijo': 'Maria Katarine Costa Lucas Gontijo',
    'Maria Lucia Cesario da Silva': 'Maria Lucia Cezario da Silva',
    'Mariana de Magalhaes Vilela': 'Mariana de Magalhaes Vilela Melo',
    'Mariana de Vasconcelos D Estrada': 'Mariana de Vasconcellos Duque Estrada',
    'Marineide Rocha B de Oliveira': 'Marineide Rocha Batista de Oliveira',
    'Marineide Rocha Batista': 'Marineide Rocha Batista de Oliveira',
    'Maristela Correa': 'Maristela Correa Reis de Arruda',
    'Maykon Mendes Paiva Mat X': 'Maykon Mendes Paiva',
    'Moacir Custodio': 'Moacir Custodio da Silva Filho',
    'Nadir Dias Costa': 'Nadir Dias da Costa',
    'Naindra Ribeiro Natividade Palheta Mat': 'Naindra Ribeiro Natividade Palheta',
    'Natercio Sousa da Silva': 'Natercio Souza da Silva',
    'Nelson Carlos da Silva Junios': 'Nelson Carlos da Silva Junior',
    'Nicoly Luiza M Melo': 'Nicoly Luiza Moreira de Melo',
    'Nivaldo Bezerra da Silva': 'Nivaldo Bezerra Silva',
    'Outros Colaboradores de Outras Instituicoes': 'Outros Colaboradores',
    'Paola de Fatima Deus': 'Paola de Fatima Deus Tadeu de Paula e Silva',
    'Pedro Jr Esteves de Melo': 'Pedro Junior Esteves de Melo',
    'Queila Cristina Barbosa Mendes': 'Queila Cristina Barbosa Mendes de Jesus',
    'Raimunda Cecilias Antunes': 'Raimunda Cecilia Serra Antunes',
    'Raimundo Rodrigue da Silva': 'Raimundo Rodrigues da Silva',
    'Ranny Ketlyn de Oliveira': 'Ranny Keatlyn de Oliveira',
    'Raquel V Dias Santos': 'Raquel Viviane Dias dos Santos',
    'Raquel Viviane D Santos': 'Raquel Viviane Dias dos Santos',
    'Raquel Viviane Dias Santos': 'Raquel Viviane Dias dos Santos',
    'Rayla de Araujo': 'Rayla de Araujo Coelho',
    'Rita de Cassia Batista Oliveira': 'Rita de Cassia Batista de Oliveira',
    'Rodger Marques S Oliveira': 'Rodger Marques Soares de Oliveira',
    'Rodrigo Sena Oliveira': 'Rodrigo Sena de Oliveira',
    'Rosa Maria da Silva': 'Rosa Maria da Silva Lima',
    'Rosangela Eligenia dos Reis Goncalves': 'Rosangela Efigenia dos Reis Goncalves',
    'Rosejanne Faleiro dos Santos': 'Rosejane Faleiro dos Santos',
    'Roseni dos S M Mendonca': 'Roseni dos Santos Miranda Mendonca',
    'Samanta Fernandes da Cunha da Abadia': 'Samanta Fernandes da Cunha Lemes da Abadia',
    'Sandra Valcacio de Souza': 'Sandra Valcacio de Sousa',
    'Sarah Martins de Albuquerque': 'Sarah Martins de Alburquerque',
    'Sheila Brecia I dos Santos': 'Sheila Breciani dos Santos',
    'Shela Camem Alves Barbosa': 'Sheila Carmem Alves Barbosa',
    'Silas Mendes de Oliveira No Gam': 'Silas Mendes de Oliveira',
    'Silonei Galvao de Mendes': 'Silonei Galvao de Meneses',
    'Silvia Leticia Goncalves Nogueira': 'Silvia Leticia Goncalves Nogueira Arcanjo',
    'Sirlania Bramantede Abreu': 'Sirlania Bramante de Abreu',
    'Suelem de Souza da Silva': 'Suelen de Sousa da Silva',
    'Suelene da Silva Montalvao': 'Suelene da Silva Montalvao Andrade',
    'Suely Silva de Sousa': 'Suely Silva de Souza',
    'Tania Carlos Veriato Rodrigues': 'Tania Carlos Viriato Rodrigues',
    'Telcio Torres da Silveira': 'Telcio Torres da Silva',
    'Thais Gelatti Boryoly': 'Thais Gelatti Bortoly',
    'Thaiz Rodirgues Magalhaes': 'Thaiz Rodrigues Magalhaes',
    'Thaysa Guiliana Souza da Silva': 'Thaysa Giuliana Souza da Silva',
    'Thigo Fernandes Jesus': 'Thiago Fernandes de Jesus',
    'Valteria Martins Fonseca': 'Valteria Martins Fonseca Dias',
    'Vanderley dos Reis Silva': 'Vanderlei dos Reis Silva',
    'Vera Lucia Santana Lima': 'Vera Lucia Santana Lima dos Santos',
    'Victor Albuquerque Lima Moraes': 'Victor Albuquerque Lima de Moraes',
    'Victor de Souza Ribas Mat': 'Victor de Souza Ribas',
    'Waleria Pamella da Silveira Calassio': 'Waleria Pamela da Silveira Calassio',
    'Wanessa Cristina de Jesus Gomes': 'Wanessa Cristina de Jesus Gomes da Silva',
    'Wanesssa Moreira de Araujo': 'Wanessa Moreira de Araujo',
    'Wellington Tarvares de Sousa Junior': 'Wellington Tavares de Sousa Junior',
    'William Kelvin Albuquerque': 'Willian Kelvin Albuquerque Santos',
    'Winicius Isaque S Guimaraes': 'Winicius Isaqui dos Santos'
}

# 3. Substituir os nomes da coluna 'Agente' usando o mapeamento
# O pandas itera internamente sobre todas as chaves do dicionário de forma otimizada
df['Agente'] = df['Agente'].replace(mapeamento_nomes)

# 4. Filtrar o DataFrame excluindo as linhas onde Agente é "Teste Teste"
df_limpo = df[df['Agente'] != 'Teste Teste']

# 5. Remover espaços nas pontas e padronizar a capitalização
df['Agente'] = df['Agente'].str.strip()

# 6. Salvar o arquivo limpo em um novo CSV
df.to_csv('Planilha_Tratada_Antivetorial.csv', index=False)

print("\n--- PASSO 6 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 7 - ARRUMAR "FUNÇÃO"
print("\n Iniciando o passo 7...")
nome_arquivo = "Planilha_Tratada_Antivetorial.csv"
# 1. Garante a leitura limpa do arquivo existente
df = pd.read_csv(nome_arquivo, dtype=str, low_memory=False)

def remover_acentos(texto):
    if not isinstance(texto, str):
        return texto
    nfd = unicodedata.normalize("NFD", texto)
    texto_sem_acento = "".join([c for c in nfd if unicodedata.category(c) != "Mn"])
    return texto_sem_acento.replace("ç", "c").replace("Ç", "C")

def limpar_funcao_definitivo(valor):
    if pd.isna(valor):
        return ""

    # Limpa caracteres invisíveis de sistema (\xa0, \n, \t)
    val_limpo = " ".join(str(valor).split()).strip()
    val_lower = remover_acentos(val_limpo).lower()

    ignorar = [
        "",
        "nan",
        "none",
        "0",
        "null",
        "(vazio)",
        "funcao",
        "d",
        "outros",
        "nao se aplica - manejo ambiental",
        "nao se aplica",
    ]
    if val_lower in ignorar:
        return ""

    # FORÇA a unificação de qualquer texto que contenha "superv"
    if "superv" in val_lower:
        return "Supervisor"
    elif "biologo" in val_lower:
        return "Biologo"
    elif "laboratorio" in val_lower:
        return "Laboratorio"
    elif "motorista" in val_lower:
        return "Motorista"
    elif "perifocal" in val_lower:
        return "Perifocal"
    elif "tratamento" in val_lower:
        return "Tratamento"
    elif "apoio" in val_lower:
        return "Apoio"
    elif "campo" in val_lower:
        return "Campo"
    elif "chefe" in val_lower:
        return "Chefe"
    elif "especial" in val_lower:
        return "Especial"

    return remover_acentos(val_limpo).capitalize()

if "Função" in df.columns:
    # Aplica a limpeza
    df["Função"] = df["Função"].apply(limpar_funcao_definitivo)

    # Segunda camada por Expressão Regular para garantir que nada passe
    df["Função"] = df["Função"].replace(
        r"(?i)^.*superv.*$", "Supervisor", regex=True
    )

    # SOBRESCREVE O ARQUIVO PRINCIPAL
    df.to_csv('Planilha_Tratada_Antivetorial.csv', index=False)
    print(f"• Arquivo principal atualizado: '{nome_arquivo}'")

print("\n--- PASSO 7 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 8 - ARRUMAR "ATIVIDADE"
print("\n Iniciando o passo 8...")
nome_arquivo = "Planilha_Tratada_Antivetorial.csv"
df = pd.read_csv(nome_arquivo, dtype=str, low_memory=False)

# 1. Remoção de acentos para comparação flexível
def remover_acentos(texto):
    if not isinstance(texto, str):
        return texto
    nfd = unicodedata.normalize("NFD", texto)
    texto_sem = "".join([c for c in nfd if unicodedata.category(c) != "Mn"])
    return texto_sem.replace("ç", "c").replace("Ç", "C")

# 2. Função de limpeza e padronização da coluna Atividade
def limpar_atividade(valor):
    if pd.isna(valor):
        return ""

    # Normaliza espaços em branco e remove caracteres invisíveis
    val_limpo = " ".join(str(valor).split()).strip()
    val_lower = remover_acentos(val_limpo).lower()

    # 1. EXCLUSÃO DE LINHAS: Atestado, Férias, REUNIÃO, Sem atividade
    termos_excluir = ["atestado", "ferias", "reuniao", "sem atividade"]
    if any(t in val_lower for t in termos_excluir):
        return "__EXCLUIR_LINHA__"

    # 2. ESPAÇOS EM BRANCO OU VALORES NULOS -> ""
    if not val_limpo or val_lower in ["", "nan", "none", "null", "0", "(vazio)"]:
        return ""

    # 3. REGRA DE NÚMEROS: Se contiver QUALQUER dígito/número -> Deixar em branco ("")
    if re.search(r"\d", val_limpo):
        return ""

    # 4. PADRONIZAÇÃO DAS CATEGORIAS VÁLIDAS
    if "lira" in val_lower:
        return "LIRAa"
    elif "lit" in val_lower:
        return "LIT"
    elif val_lower == "lia":
        return "LIA"
    elif val_lower == "li":
        return "LI"
    elif "armadilha" in val_lower or "disseminador" in val_lower:
        return "Instalação de armadilhas e estações disseminadoras"
    elif "outr" in val_lower and "nurva" in val_lower:
        return "Ação em outra Nurva"
    elif "vacinac" in val_lower:
        return "Vacinação antirrábica"
    elif "tratam" in val_lower:
        return "Tratamento"
    elif "ocorrencia" in val_lower or "chuva" in val_lower:
        return "Ocorrência de chuva"
    elif "manejo" in val_lower:
        return "Manejo ambiental"
    elif "mobilizac" in val_lower:
        return "Mobilização social"
    elif "drone" in val_lower or "vant" in val_lower:
        return "Drone (VANT)"
    elif "investigac" in val_lower:
        return "Investigação de caso"
    elif "reconhecimento" in val_lower:
        return "Reconhecimento geográfico"
    elif "bloqueio" in val_lower:
        return "Bloqueio"
    elif "perifocal" in val_lower:
        return "Perifocal"
    elif "sanear" in val_lower:
        return "Sanear"
    elif "atividade" in val_lower:
        return "Atividade"
    elif "outros" in val_lower:
        return "Outros"
    elif val_lower == "pe":
        return "PE"
    elif val_lower == "pve":
        return "PVE"

    return val_limpo

# 3. Processamento no DataFrame e Exclusão de Linhas
coluna_alvo = "Atividade"

if coluna_alvo in df.columns:
    linhas_antes = len(df)

    # Aplica o tratamento
    df[coluna_alvo] = df[coluna_alvo].apply(limpar_atividade)

    # Exclui as linhas de ausência marcadas
    df = df[df[coluna_alvo] != "__EXCLUIR_LINHA__"].copy()

    linhas_depois = len(df)

    # Sobrescreve o arquivo CSV consolidado
    df.to_csv('Planilha_Tratada_Antivetorial.csv', index=False)

    print(f"• Linhas mantidas no CSV final: {linhas_depois}")

print("\n--- PASSO 8 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 9 - ARRUMAR "REGIÃO ADMINISTRATIVA"
print("\n Iniciando o passo 9...")
nome_arquivo = "Planilha_Tratada_Antivetorial.csv"
df = pd.read_csv(nome_arquivo, dtype=str, low_memory=False)

# 1. Função para remover acentos na comparação
def remover_acentos(texto):
    if not isinstance(texto, str):
        return texto
    nfd = unicodedata.normalize("NFD", texto)
    texto_sem = "".join([c for c in nfd if unicodedata.category(c) != "Mn"])
    return texto_sem.replace("ç", "c").replace("Ç", "C")

# 2. Função de identificação e padronização da Região Administrativa
def identificar_ra(val):
    if pd.isna(val):
        return ""

    val_limpo = " ".join(str(val).split()).strip()
    val_lower = remover_acentos(val_limpo).lower()

    # Nulos, FALSE, Nulo ou vazios viram ""
    if not val_limpo or val_lower in [
        "",
        "nan",
        "none",
        "null",
        "false",
        "nulo",
        "0",
        "(vazio)",
    ]:
        return ""

    # Se contiver números (e não for a RA '26 de Setembro') -> ""
    if re.search(r"\d", val_limpo) and "26 de setembro" not in val_lower:
        return ""

    # Regras de Mapeamento das 37 RAs Oficiais
    if (
        "plano piloto" in val_lower
        or "asa norte" in val_lower
        or "asa sul" in val_lower
    ):
        return "Plano Piloto"
    elif "arniqueira" in val_lower or "arniqueia" in val_lower:
        return "Arniqueira"
    elif "arapoanga" in val_lower:
        return "Arapoanga"
    elif "agua quente" in val_lower:
        return "Água Quente"
    elif "aguas claras" in val_lower:
        return "Águas Claras"
    elif "brazlandia" in val_lower:
        return "Brazlândia"
    elif "candangolandia" in val_lower:
        return "Candangolândia"
    elif (
        "sol nascente" in val_lower
        or "por do sol" in val_lower
        or "pordosol" in val_lower
    ):
        return "Sol Nascente/Pôr do Sol"
    elif "ceilandia" in val_lower or "ceiandia" in val_lower:
        return "Ceilândia"
    elif "cruzeiro" in val_lower:
        return "Cruzeiro"
    elif "fercal" in val_lower:
        return "Fercal"
    elif "gama" in val_lower:
        return "Gama"
    elif "guara" in val_lower:
        return "Guará"
    elif "itapoa" in val_lower:
        return "Itapoã"
    elif (
        "jardim botanico" in val_lower
        or "jardin botanico" in val_lower
        or "jadim botanico" in val_lower
    ):
        return "Jardim Botânico"
    elif "lago norte" in val_lower:
        return "Lago Norte"
    elif "lago sul" in val_lower:
        return "Lago Sul"
    elif "nucleo bandeirante" in val_lower:
        return "Núcleo Bandeirante"
    elif "paranoa" in val_lower:
        return "Paranoá"
    elif "park way" in val_lower:
        return "Park Way"
    elif "planaltina" in val_lower:
        return "Planaltina"
    elif "recanto das emas" in val_lower:
        return "Recanto das Emas"
    elif "riacho fundo ii" in val_lower or "riacho fundo 2" in val_lower:
        return "Riacho Fundo II"
    elif "riacho fundo" in val_lower or "riacho fundo i" in val_lower:
        return "Riacho Fundo"
    elif "samambaia" in val_lower:
        return "Samambaia"
    elif "santa maria" in val_lower:
        return "Santa Maria"
    elif (
        "sebastiao" in val_lower
        or "sebatiao" in val_lower
        or "sao seb" in val_lower
    ):
        return "São Sebastião"
    elif "sobradinho ii" in val_lower or "sobradinho 2" in val_lower:
        return "Sobradinho II"
    elif "sobradinho" in val_lower:
        return "Sobradinho"
    elif "sudoeste" in val_lower or "octogonal" in val_lower:
        return "Sudoeste/Octogonal"
    elif "taguatinga" in val_lower:
        return "Taguatinga"
    elif "varjao" in val_lower:
        return "Varjão"
    elif "vicente pires" in val_lower:
        return "Vicente Pires"
    elif "estrutural" in val_lower or "scia" in val_lower:
        return "SCIA/Estrutural"
    elif "sia" in val_lower:
        return "SIA"
    elif "26 de setembro" in val_lower:
        return "26 de Setembro"
    elif "ponte alta" in val_lower:
        return "Ponte Alta"

    return ""

# 3. Processamento em Loop
if "Região Administrativa" in df.columns:
    novas_ras = []
    recuperadas_da_zona = 0

    for idx in range(len(df)):
        val_ra = df.at[idx, "Região Administrativa"]
        ra_classificada = identificar_ra(val_ra)

        # Se não encontrou na coluna "Região Administrativa", busca na coluna "Zona"
        if not ra_classificada and "Zona" in df.columns:
            val_zona = df.at[idx, "Zona"]
            ra_classificada = identificar_ra(val_zona)
            if ra_classificada:
                recuperadas_da_zona += 1

        novas_ras.append(ra_classificada)

    df["Região Administrativa"] = novas_ras

    # Sobrescreve o CSV consolidado
    df.to_csv('Planilha_Tratada_Antivetorial.csv', index=False)
    print(f"• Total de RAs recuperadas a partir da coluna 'Zona': {recuperadas_da_zona}")

print("\n--- PASSO 9 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")

# PASSO 10 - ARRUMAR "REGIÃO ADMINISTRATIVA"
print("\n Iniciando o passo 10...")
separador_decimal = ","
nome_arquivo = "Planilha_Tratada_Antivetorial.csv"
df = pd.read_csv(nome_arquivo, dtype=str, low_memory=False)

# 1. Função de Padronização Numérica
def limpar_quantidade_padrao(val, dec_sep=","):
    if pd.isna(val):
        return ""

    val_str = " ".join(str(val).split()).strip()

    # Textos, cabeçalhos ou termos não numéricos viram ""
    ignorar = [
        "",
        "nan",
        "none",
        "null",
        "false",
        "nulo",
        "(vazio)",
        "na",
        "não",
        "nao",
        "não tratado",
        "nao tratado",
        "espinosade (natular)",
        "qtd larvicida",
        "qtd adulticida",
        "g",
        "n",
    ]
    if val_str.lower() in ignorar:
        return ""

    # Trata erros de digitação conhecidos no preenchimento
    val_limpo = val_str.replace(",,", ".").replace("O,", "0.").replace("o,", "0.")

    # Se for uma string incorreta ou estouro de caracteres
    if len(val_limpo) > 20:
        return ""

    # Extrai o valor numérico (com ou sem decimais)
    match = re.search(r"\d+(?:[.,]\d+)?", val_limpo)
    if not match:
        return ""

    num_str = match.group(0).replace(",", ".")
    try:
        num = float(num_str)
        # Se for número inteiro exato (ex: 10.0 ou 0.0), salva como inteiro puro
        if num.is_integer():
            return str(int(num))
        else:
            # Formata decimal mantendo apenas os dígitos significativos
            s_num = f"{num:.4f}".rstrip("0").rstrip(".")
            return s_num.replace(".", dec_sep)
    except Exception:
        return ""

# 2. Aplicação nas duas colunas
colunas_alvo = ["Qtd larvicida", "Qtd adulticida"]

for col in colunas_alvo:
    if col in df.columns:
        df[col] = df[col].apply(
            lambda x: limpar_quantidade_padrao(x, dec_sep=separador_decimal)
        )
        unicos = [v for v in df[col].unique() if v != ""]
    else:
        print(f"⚠️ A coluna '{col}' não foi encontrada no arquivo CSV.")

# 3. Sobrescreve o arquivo CSV consolidado
df.to_csv('Planilha_Tratada_Antivetorial.csv', index=False)

print("\n--- PASSO 10 CONCLUÍDO COM SUCESSO! ---")
print("\n------------------------------------------------")