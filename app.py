"""
Auditoria Contábil-Financeira ERP Protheus — app.py monolítico
Conciliação SE5 × CT2 (Lote 008850)
Compatível com Streamlit Cloud — zero imports de subpacotes
"""
import sys
import os
import warnings
import importlib
import pandas as pd
import numpy as np
import streamlit as st

warnings.filterwarnings("ignore")

import hashlib

# ══════════════════════════════════════════════════════════════════
# AUTENTICAÇÃO — Login com senha via st.secrets
# O código do app só é executado após autenticação bem-sucedida.
# A senha é configurada nos Secrets do Streamlit Cloud (nunca no código).
# ══════════════════════════════════════════════════════════════════

def _check_password() -> bool:
    """
    Verifica a senha digitada contra o hash armazenado nos Secrets.
    Retorna True se autenticado, False caso contrário.
    Usa st.session_state para manter a sessão ativa.
    """
    # Se já autenticou nesta sessão, libera direto
    if st.session_state.get("_autenticado"):
        return True

    # Tela de login
    st.markdown("""
    <style>
        .login-box {
            max-width: 420px; margin: 80px auto 0 auto;
            background: #161B22; border: 1px solid #30363D;
            border-radius: 12px; padding: 40px 36px 32px;
        }
        .login-title {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 22px; font-weight: 700; color: #E6EDF3;
            text-align: center; margin-bottom: 6px;
            letter-spacing: -0.5px;
        }
        .login-sub {
            font-size: 13px; color: #8B949E;
            text-align: center; margin-bottom: 28px;
        }
        .login-footer {
            font-size: 11px; color: #484F58;
            text-align: center; margin-top: 24px;
        }
    </style>
    <div class="login-box">
        <div class="login-title">🔍 Protheus Audit</div>
        <div class="login-sub">Acesso restrito — insira a senha de acesso</div>
    </div>
    """, unsafe_allow_html=True)

    # Centraliza o formulário
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        with st.form("login_form", clear_on_submit=True):
            senha_digitada = st.text_input(
                "Senha",
                type="password",
                placeholder="••••••••",
                label_visibility="collapsed"
            )
            submitted = st.form_submit_button(
                "Entrar →",
                use_container_width=True,
                type="primary"
            )

        if submitted:
            # Hash SHA-256 da senha digitada
            h = hashlib.sha256(senha_digitada.encode()).hexdigest()
            
            # Busca senhas válidas nos Secrets
            try:
                senhas_validas = list(st.secrets.get("auth", {}).values())
            except Exception:
                # Fallback para desenvolvimento local sem secrets
                senhas_validas = []

            if h in senhas_validas:
                st.session_state["_autenticado"] = True
                st.rerun()
            else:
                st.error("Senha incorreta. Tente novamente.")

        st.markdown(
            "<div class='login-footer'>Conciliação Contábil-Financeira · Lote 008850</div>",
            unsafe_allow_html=True
        )

    return False


# Executa verificação de autenticação ANTES de qualquer conteúdo do app
if not _check_password():
    st.stop()

# ── A partir daqui só entra quem autenticou ──────────────────────

st.set_page_config(
    page_title="Auditoria Protheus",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }
    .stApp { background-color: #0D1117; }
    section[data-testid="stSidebar"] { background: #161B22; border-right: 1px solid #30363D; }
    .sidebar-title { font-family: 'IBM Plex Mono', monospace; font-size: 13px; color: #58A6FF;
        letter-spacing: 2px; text-transform: uppercase; padding: 8px 0 4px 0; }
    h1, h2, h3 { color: #E6EDF3 !important; }
    .stDataFrame { background: #161B22 !important; }
    div[data-testid="stMetric"] { background: #161B22; border-radius: 8px; padding: 12px; border: 1px solid #30363D; }
    div[data-testid="stMetric"] label { color: #8B949E !important; font-family: 'IBM Plex Mono', monospace; }
    div[data-testid="stMetric"] div  { color: #E6EDF3 !important; }
    .stAlert { background: #161B22 !important; border-radius: 8px; }
    .stTabs [data-baseweb="tab"] { color: #8B949E; font-family: 'IBM Plex Mono', monospace; font-size: 13px; }
    .stTabs [aria-selected="true"] { color: #58A6FF !important; }
    div[data-testid="stFileUploader"] { background: #161B22 !important; border: 1px dashed #30363D; border-radius: 8px; }
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════
# ENGINE — Motor de conciliação
# ══════════════════════════════════════════════════════════════════
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")


# ══════════════════════════════════════════════════════════════
# CONSTANTES
# ══════════════════════════════════════════════════════════════

LOTE_ALVO = "008850"

TIPOS_EXPURGO = {"BA", "JR", "MT", "DC", "CM", "D2", "J2", "M2", "V2", "TL", "CP", "C2"}
MOTIVOS_EXPURGO = {"DEV", "DAC", "MPR"}

SED_COL_MAP = {
    "Codigo":       "ED_CODIGO",
    "Descricao":    "ED_DESCR",
    "Contabiliza":  "ED_XCTB",
    "CTB Baixa":    "ED_XBAIXA",
    "CTB Provisao": "ED_XPROVIS",
    "Cta Debito":   "ED_DEBITO",
    "Cta Credito":  "ED_CREDIT",
    "Cta.Contabil": "ED_CONTA",
    "Perm Mov Bco": "ED_PERM_BANCO",
    "Banco?":       "ED_BANCO_FLAG",
    "Tipo Naturez": "ED_TIPONAT",
}


# ══════════════════════════════════════════════════════════════
# UTILITÁRIOS DE NORMALIZAÇÃO
# ══════════════════════════════════════════════════════════════

def safe_zfill(val: object, n: int) -> str:
    """
    Aplica zero-fill apenas em campos não-vazios.
    Campos em branco ou nulos são preservados como estão.
    """
    s = str(val).strip()
    if s in ("", "nan", "None"):
        return str(val)
    return s.zfill(n)


def clean(val: object) -> str:
    return str(val).strip() if pd.notna(val) else ""


def normalize_se5(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza campos SE5 conforme regras de padding Protheus."""
    df = df.copy()
    df["E5_NUMERO_9"]  = df["E5_NUMERO"].apply(lambda v: safe_zfill(v, 9))
    df["E5_CLIFOR_6"]  = df["E5_CLIFOR"].apply(lambda v: safe_zfill(v, 6))
    df["E5_LOJA_2"]    = df["E5_LOJA"].apply(lambda v: safe_zfill(v, 2))
    df["E5_SEQ_2"]     = df["E5_SEQ"].apply(lambda v: safe_zfill(v, 2))
    df["E5_PARCELA_2"] = df["E5_PARCELA"].apply(lambda v: safe_zfill(v, 2))
    df["E5_FILIAL_2"]  = df["E5_FILIAL"].apply(lambda v: safe_zfill(v, 2))
    df["E5_TIPODOC_C"] = df["E5_TIPODOC"].astype(str).str.strip()
    df["E5_MOTBX_C"]   = df["E5_MOTBX"].astype(str).str.strip()
    df["E5_NATUREZ_C"] = df["E5_NATUREZ"].astype(str).str.strip()
    return df


def normalize_se1(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["E1_NUM"]      = df["E1_NUM"].apply(lambda v: safe_zfill(v, 9))
    df["E1_CLIENTE"]  = df["E1_CLIENTE"].apply(lambda v: safe_zfill(v, 6))
    df["E1_LOJA"]     = df["E1_LOJA"].apply(lambda v: safe_zfill(v, 2))
    df["E1_PARCELA"]  = df["E1_PARCELA"].apply(lambda v: safe_zfill(v, 2))
    return df


def normalize_se2(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["E2_NUM"]     = df["E2_NUM"].apply(lambda v: safe_zfill(v, 9))
    df["E2_FORNECE"] = df["E2_FORNECE"].apply(lambda v: safe_zfill(v, 6))
    df["E2_LOJA"]    = df["E2_LOJA"].apply(lambda v: safe_zfill(v, 2))
    df["E2_PARCELA"] = df["E2_PARCELA"].apply(lambda v: safe_zfill(v, 2))
    return df


def normalize_ct2(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["CT2_LOTE_STR"]  = df["CT2_LOTE"].apply(lambda v: safe_zfill(v, 6))
    df["CT2_HIST_C"]    = df["CT2_HIST"].astype(str).str.strip()
    df["CT2_KEY_C"]     = df["CT2_KEY"].astype(str).str.strip()
    df["CT2_DEBITO_C"]  = df["CT2_DEBITO"].astype(str).str.strip()
    df["CT2_CREDIT_C"]  = df["CT2_CREDIT"].astype(str).str.strip()
    return df


# ══════════════════════════════════════════════════════════════
# LEITURA DOS ARQUIVOS
# ══════════════════════════════════════════════════════════════

def load_file(uploaded_file) -> pd.DataFrame:
    """
    Lê .xlsx, .xls ou .csv para DataFrame.
    Estratégia em cascata:
      1. Excel xlsx (openpyxl)
      2. Excel xls legado (xlrd)
      3. CSV: testa latin-1/cp1252/utf-8 × sep ;/,/tab — ignora linhas ruins
    """
    import io as _io, csv as _csv

    if uploaded_file is None:
        return pd.DataFrame()

    # Carregar tudo em BytesIO para seek completo
    uploaded_file.seek(0)
    raw = uploaded_file.read()
    buf = _io.BytesIO(raw)

    # 1. Tentar xlsx (openpyxl)
    try:
        buf.seek(0)
        return pd.read_excel(buf, engine="openpyxl")
    except Exception:
        pass

    # 2. Tentar xls legado (xlrd)
    try:
        buf.seek(0)
        return pd.read_excel(buf, engine="xlrd")
    except Exception:
        pass

    # 3. CSV — encodings e separadores comuns em exports Protheus
    # Protheus exporta geralmente latin-1 com sep=;
    for enc in ("latin-1", "cp1252", "utf-8-sig", "utf-8"):
        for sep in (";", ",", "\t", "|"):
            try:
                buf.seek(0)
                df = pd.read_csv(
                    buf, dtype=str, encoding=enc, sep=sep,
                    on_bad_lines="skip",    # ignora linhas com campos extras
                    quoting=_csv.QUOTE_NONE,
                    escapechar="\\",
                )
                if len(df.columns) > 1:     # sep correto → mais de 1 coluna
                    return df
            except Exception:
                continue

    # 4. Fallback: latin-1 sep=; sem QUOTE_NONE
    buf.seek(0)
    return pd.read_csv(buf, dtype=str, encoding="latin-1",
                       sep=";", on_bad_lines="skip")


def load_sed(uploaded_file) -> pd.DataFrame:
    """
    Carrega SED (Naturezas Financeiras).
    - xlsx: detecta header dinamicamente procurando linha com 'Codigo' ou 'ED_'
    - csv: usa load_file e depois renomeia colunas pelo SED_COL_MAP
    """
    import io as _io, csv as _csv

    if uploaded_file is None:
        return pd.DataFrame()

    uploaded_file.seek(0)
    raw = uploaded_file.read()
    buf = _io.BytesIO(raw)

    # Verificar se é Excel tentando abrir com openpyxl
    is_excel = False
    try:
        buf.seek(0)
        pd.read_excel(buf, engine="openpyxl", nrows=1)
        is_excel = True
    except Exception:
        pass
    if not is_excel:
        try:
            buf.seek(0)
            pd.read_excel(buf, engine="xlrd", nrows=1)
            is_excel = True
        except Exception:
            pass

    if is_excel:
        # Localiza linha do cabeçalho com 'Codigo' ou 'ED_'
        buf.seek(0)
        df_raw = pd.read_excel(buf, header=None, engine="openpyxl")
        header_idx = 2
        for i in range(min(10, len(df_raw))):
            row_vals = [str(v) for v in df_raw.iloc[i].tolist()
                        if v is not None and str(v) != "nan"]
            if any("Codigo" in v or "ED_" in v for v in row_vals):
                header_idx = i
                break
        buf.seek(0)
        df = pd.read_excel(buf, header=header_idx, engine="openpyxl")
    else:
        # CSV: usar load_file genérico
        class _Wrap:
            def __init__(self, b): self._b = b
            def read(self, n=-1): return self._b.read(n)
            def seek(self, *a): return self._b.seek(*a)
        buf.seek(0)
        df = load_file(_Wrap(buf))

    # Renomear colunas pelo mapa SED
    df = df.rename(columns={k: v for k, v in SED_COL_MAP.items() if k in df.columns})
    
    # Mapear nomes alternativos do CSV (ex: ED_DESCRIC → ED_DESCR, ED_CODIGO já correto)
    csv_alt_map = {
        "ED_DESCRIC": "ED_DESCR",
        "ED_CONTAB":  "ED_XCTB",
        "ED_CTBBX":   "ED_XBAIXA",
        "ED_CTBPRO":  "ED_XPROVIS",
        "ED_CRDEB":   "ED_DEBITO",
        "ED_CRCRED":  "ED_CREDIT",
        "ED_CTACTL":  "ED_CONTA",
        "ED_MVBCO":   "ED_PERM_BANCO",
    }
    df = df.rename(columns={k: v for k, v in csv_alt_map.items() if k in df.columns})

    keep = [v for v in SED_COL_MAP.values() if v in df.columns]
    
    # Garantir ao menos ED_CODIGO e ED_DESCR
    if "ED_CODIGO" not in df.columns:
        # Tentar coluna Codigo diretamente
        for c in df.columns:
            if "CODIGO" in c.upper() or "COD" in c.upper():
                df = df.rename(columns={c: "ED_CODIGO"})
                break
    
    keep = [v for v in SED_COL_MAP.values() if v in df.columns]
    if keep:
        df = df[keep].copy()
    
    if "ED_CODIGO" in df.columns:
        df["ED_CODIGO"] = df["ED_CODIGO"].astype(str).str.strip()
        df = df[df["ED_CODIGO"].notna() & (df["ED_CODIGO"] != "nan")]
    
    return df





# ══════════════════════════════════════════════════════════════
# FILTROS
# ══════════════════════════════════════════════════════════════

def filter_lote_ct2(ct2: pd.DataFrame) -> pd.DataFrame:
    """Retorna apenas registros CT2 do Lote 008850."""
    ct2 = normalize_ct2(ct2)
    return ct2[ct2["CT2_LOTE_STR"] == LOTE_ALVO].copy()


def filter_expurgo_se5(se5: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Retorna (se5_bancario, se5_expurgado).
    Remove tipos e motivos não-bancários conforme regras de auditoria.
    """
    se5 = normalize_se5(se5)
    mask = (
        se5["E5_TIPODOC_C"].isin(TIPOS_EXPURGO) |
        se5["E5_MOTBX_C"].isin(MOTIVOS_EXPURGO)
    )
    return se5[~mask].copy(), se5[mask].copy()


# ══════════════════════════════════════════════════════════════
# CONSTRUÇÃO DE CHAVE CTL (Nível 1)
# ══════════════════════════════════════════════════════════════

def build_se5_ctl_key(row: pd.Series) -> str:
    """
    Reconstrói a chave técnica SE5 conforme CTL ORDER=2:
    E5_FILIAL + E5_TIPODOC + E5_PREFIXO + E5_NUMERO + E5_PARCELA +
    E5_TIPO + DTOS(E5_DATA) + E5_CLIFOR + E5_LOJA + E5_SEQ
    """
    return "".join([
        safe_zfill(str(row.get("E5_FILIAL", "")).strip(), 2),
        str(row.get("E5_TIPODOC", "")).strip().ljust(2)[:2],
        str(row.get("E5_PREFIXO", "")).strip().ljust(3)[:3],
        safe_zfill(str(row.get("E5_NUMERO", "")).strip(), 9),
        safe_zfill(str(row.get("E5_PARCELA", "")).strip(), 2),
        str(row.get("E5_TIPO", "")).strip().ljust(3)[:3],
        str(row.get("E5_DATA", "")).strip(),
        safe_zfill(str(row.get("E5_CLIFOR", "")).strip(), 6),
        safe_zfill(str(row.get("E5_LOJA", "")).strip(), 2),
        safe_zfill(str(row.get("E5_SEQ", "")).strip(), 2),
    ])


# ══════════════════════════════════════════════════════════════
# CONCILIAÇÃO PRINCIPAL
# ══════════════════════════════════════════════════════════════

def run_conciliacao(
    se5_banc: pd.DataFrame,
    ct2_850: pd.DataFrame,
    contas_bancarias: set = None,
) -> dict:
    """
    Executa a hierarquia de match SE5 × CT2 em 3 níveis:

      N1 → KEY_CTL vs CT2_KEY  (chave técnica exata)
      N2 → E5_NUMERO (9 dígitos) contido em CT2_HIST  (match por número do título)
      N3 → E5_DTDISPO + E5_VALOR em CT2 bancário  (para TR/TE/DH/PA/ES/CH/RA
           que não possuem número de título único)

    Regra de Data: usa E5_DTDISPO como data de referência (ignora E5_DATA).

    Retorna dict com:
      - gaps: SE5 sem par CT2 em nenhum nível
      - matches_n1: conciliados via chave técnica
      - matches_n2: conciliados via histórico CT2
      - matches_n3: conciliados via DATA+VALOR (movimentos bancários sem número)
      - divergencias_data: matches N2 com DTDISPO ≠ CT2_DATA
      - divergencias_valor: matches N2 com valor diferente
    """
    # Tipos de TIPODOC que NÃO possuem número de título e precisam do N3
    TIPODOC_SEM_NUM = {"TR", "TE", "DH", "PA", "ES", "CH", "RA"}

    ct2_key_set = set(ct2_850["CT2_KEY_C"].tolist())
    ct2_hist    = ct2_850["CT2_HIST_C"]

    # ── Montar subset CT2 bancário para N3 ─────────────────────
    if contas_bancarias:
        ct2_banc = ct2_850[
            ct2_850["CT2_DEBITO_C"].isin(contas_bancarias) |
            ct2_850["CT2_CREDIT_C"].isin(contas_bancarias)
        ].copy()
    else:
        ct2_banc = ct2_850.copy()
    ct2_banc["CHAVE_DV"] = (
        ct2_banc["CT2_DATA"].astype(str).str.strip() + "_" +
        ct2_banc["CT2_VALOR"].astype(str).str.strip()
    )
    ct2_banc_keys = set(ct2_banc["CHAVE_DV"].tolist())

    # ── N1: Chave CTL ──────────────────────────────────────────
    se5_banc = se5_banc.copy()
    se5_banc["KEY_CTL"] = se5_banc.apply(build_se5_ctl_key, axis=1)
    se5_banc["MATCH_N1"] = se5_banc["KEY_CTL"].apply(
        lambda k: any(k in ck for ck in ct2_key_set) if k.strip() else False
    )
    matches_n1 = se5_banc[se5_banc["MATCH_N1"]].copy()

    # ── N2: E5_NUMERO em CT2_HIST ──────────────────────────────
    se5_after_n1 = se5_banc[~se5_banc["MATCH_N1"]].copy()

    def _has_hit_n2(num9):
        n = str(num9).strip().zfill(9)
        if not n.strip("0"):
            return False
        if ct2_hist.str.contains(n, na=False, regex=False).any():
            return True
        return ct2_hist.str.contains(n[-6:], na=False, regex=False).any()

    se5_after_n1["HAS_N2"] = se5_after_n1["E5_NUMERO_9"].apply(_has_hit_n2)

    match_rows_n2 = []
    for _, row in se5_after_n1[se5_after_n1["HAS_N2"]].iterrows():
        num  = str(row["E5_NUMERO_9"]).strip().zfill(9)
        hits = ct2_850[ct2_850["CT2_HIST_C"].str.contains(num, na=False, regex=False)]
        if len(hits) == 0:
            hits = ct2_850[ct2_850["CT2_HIST_C"].str.contains(num[-6:], na=False, regex=False)]
        for _, cr in hits.iterrows():
            dtd  = str(row["E5_DTDISPO"]).strip()
            ct2d = str(cr["CT2_DATA"]).strip()
            match_rows_n2.append({
                "E5_NUMERO":   row["E5_NUMERO"],
                "E5_CLIFOR":   row.get("E5_CLIFOR_6", ""),
                "E5_TIPODOC":  row["E5_TIPODOC_C"],
                "E5_BANCO":    str(row.get("E5_BANCO", "")).strip(),
                "E5_VALOR":    row["E5_VALOR"],
                "E5_NATUREZA": row["E5_NATUREZ_C"],
                "E5_DTDISPO":  dtd,
                "CT2_DATA":    ct2d,
                "CT2_DEBITO":  cr["CT2_DEBITO_C"],
                "CT2_CREDIT":  cr["CT2_CREDIT_C"],
                "CT2_VALOR":   cr["CT2_VALOR"],
                "CT2_HIST":    cr["CT2_HIST_C"][:60],
                "DATA_OK":     "OK" if dtd == ct2d else "⚠ DIVERGE",
                "DIF_VALOR":   round(float(row["E5_VALOR"]) - float(cr["CT2_VALOR"]), 2),
                "MATCH_TYPE":  "N2_HIST",
            })

    df_n2 = pd.DataFrame(match_rows_n2)

    # ── N3: DATA + VALOR para TIPODOC sem número ───────────────
    # Aplica somente nos registros que não foram conciliados em N1 ou N2
    se5_after_n2 = se5_after_n1[~se5_after_n1["HAS_N2"]].copy()
    se5_n3_cand  = se5_after_n2[se5_after_n2["E5_TIPODOC_C"].isin(TIPODOC_SEM_NUM)].copy()

    se5_n3_cand["CHAVE_DV"] = (
        se5_n3_cand["E5_DTDISPO"].astype(str).str.strip() + "_" +
        se5_n3_cand["E5_VALOR"].astype(str).str.strip()
    )
    se5_n3_cand["HAS_N3"] = se5_n3_cand["CHAVE_DV"].isin(ct2_banc_keys)

    match_rows_n3 = []
    for _, row in se5_n3_cand[se5_n3_cand["HAS_N3"]].iterrows():
        chave = row["CHAVE_DV"]
        for _, cr in ct2_banc[ct2_banc["CHAVE_DV"] == chave].iterrows():
            match_rows_n3.append({
                "E5_TIPODOC":  row["E5_TIPODOC_C"],
                "E5_BANCO":    str(row.get("E5_BANCO", "")).strip(),
                "E5_VALOR":    row["E5_VALOR"],
                "E5_DTDISPO":  str(row["E5_DTDISPO"]).strip(),
                "E5_NATUREZA": row["E5_NATUREZ_C"],
                "CT2_DATA":    str(cr["CT2_DATA"]).strip(),
                "CT2_DEBITO":  cr["CT2_DEBITO_C"],
                "CT2_CREDIT":  cr["CT2_CREDIT_C"],
                "CT2_VALOR":   cr["CT2_VALOR"],
                "CT2_HIST":    cr["CT2_HIST_C"][:60],
                "CHAVE_MATCH": chave,
                "MATCH_TYPE":  "N3_DATA_VALOR",
            })

    df_n3 = pd.DataFrame(match_rows_n3)

    # Registros N3 não encontrados + outros TIPODOC sem N1/N2
    idx_n3_matched = se5_n3_cand[se5_n3_cand["HAS_N3"]].index
    se5_after_n3   = se5_after_n2[~se5_after_n2.index.isin(idx_n3_matched)].copy()

    # ── GAPS FINAIS ─────────────────────────────────────────────
    gaps = se5_after_n3.copy()

    total_matched = (
        len(matches_n1) +
        len(se5_after_n1[se5_after_n1["HAS_N2"]]) +
        len(se5_n3_cand[se5_n3_cand["HAS_N3"]])
    )

    return {
        "gaps":               gaps,
        "matches_n1":         matches_n1,
        "matches_n2":         df_n2,
        "matches_n3":         df_n3,
        "divergencias_data":  df_n2[df_n2["DATA_OK"] != "OK"] if len(df_n2) > 0 else pd.DataFrame(),
        "divergencias_valor": df_n2[df_n2["DIF_VALOR"] != 0]  if len(df_n2) > 0 else pd.DataFrame(),
        "total_bancarios":    len(se5_banc),
        "total_matched":      total_matched,
        "total_gaps":         len(gaps),
        "valor_gaps":         float(gaps["E5_VALOR"].sum()) if len(gaps) > 0 else 0.0,
        "total_n1":           len(matches_n1),
        "total_n2":           len(se5_after_n1[se5_after_n1["HAS_N2"]]),
        "total_n3":           len(se5_n3_cand[se5_n3_cand["HAS_N3"]]),
    }


# ══════════════════════════════════════════════════════════════
# COMPLIANCE DE CONTAS (ZC1 / SA6)
# ══════════════════════════════════════════════════════════════

def run_compliance_contas(
    ct2_850: pd.DataFrame,
    sa6: pd.DataFrame,
    zc1: pd.DataFrame,
) -> dict:
    """
    Valida contrapartidas contábeis de BX.REC e BX.PAG
    contra ZC1 (IDs 001/002) e contas bancárias SA6.
    """
    sa6_act = sa6[sa6.get("D_E_L_E_T_", " ") != "*"] if "D_E_L_E_T_" in sa6.columns else sa6
    contas_bancarias = set(sa6_act["A6_CONTA"].astype(str).str.strip()) - {"", "nan"}

    def _get_zc1(id_):
        row = zc1[zc1["ZC1_ID"] == id_]
        return str(row["ZC1_CONTA"].values[0]).strip() if len(row) > 0 else ""

    conta_clientes   = _get_zc1(1)   # 10103001
    conta_fornecedor = _get_zc1(2)   # 20101002

    ct2_rec = ct2_850[ct2_850["CT2_HIST_C"].str.startswith("BX.REC", na=False)].copy()
    ct2_pag = ct2_850[ct2_850["CT2_HIST_C"].str.startswith("BX.PAG", na=False)].copy()

    rec_div = ct2_rec[
        (ct2_rec["CT2_CREDIT_C"] != "") &
        (~ct2_rec["CT2_CREDIT_C"].isin([conta_clientes])) &
        (~ct2_rec["CT2_CREDIT_C"].isin(contas_bancarias))
    ].copy()
    rec_div["TIPO"] = "BX.REC"
    rec_div["DIVERGENCIA"] = f"Crédito divergente (ZC1 esperado: {conta_clientes})"

    pag_div = ct2_pag[
        (ct2_pag["CT2_DEBITO_C"] != "") &
        (~ct2_pag["CT2_DEBITO_C"].isin([conta_fornecedor])) &
        (~ct2_pag["CT2_DEBITO_C"].isin(contas_bancarias))
    ].copy()
    pag_div["TIPO"] = "BX.PAG"
    pag_div["DIVERGENCIA"] = f"Débito divergente (ZC1 esperado: {conta_fornecedor})"

    divergencias = pd.concat(
        [
            rec_div[["CT2_DATA","CT2_DEBITO_C","CT2_CREDIT_C","CT2_VALOR","CT2_HIST_C","TIPO","DIVERGENCIA"]],
            pag_div[["CT2_DATA","CT2_DEBITO_C","CT2_CREDIT_C","CT2_VALOR","CT2_HIST_C","TIPO","DIVERGENCIA"]],
        ],
        ignore_index=True,
    )
    divergencias.columns = ["DATA","DEBITO","CREDITO","VALOR","HIST","TIPO","DIVERGENCIA"]

    return {
        "divergencias":       divergencias,
        "conta_clientes":     conta_clientes,
        "conta_fornecedor":   conta_fornecedor,
        "contas_bancarias":   contas_bancarias,
        "total_bx_rec":       len(ct2_rec),
        "total_bx_pag":       len(ct2_pag),
        "total_rec_div":      len(rec_div),
        "total_pag_div":      len(pag_div),
    }


# ══════════════════════════════════════════════════════════════
# AUDITORIA SED — NATUREZAS
# ══════════════════════════════════════════════════════════════

def run_auditoria_sed(
    sed: pd.DataFrame,
    naturezas_banco: set,
) -> pd.DataFrame:
    """
    Audita cadastro SED conforme regras de compliance:
      - Natureza bancária com ED_XCTB inválido → CRÍTICO
      - ED_XPROVIS=Natureza sem ED_DEBITO/CREDIT  → ALTO
      - ED_XPROVIS=Normal + banco sem ED_CONTA    → ALTO
      - ED_XBAIXA=Débito sem ED_DEBITO            → MÉDIO
      - ED_XBAIXA=Crédito sem ED_CREDIT           → MÉDIO
    """
    erros = []

    for _, row in sed.iterrows():
        cod     = clean(row.get("ED_CODIGO", ""))
        desc    = clean(row.get("ED_DESCR", ""))
        xctb    = clean(row.get("ED_XCTB", ""))
        xbaixa  = clean(row.get("ED_XBAIXA", ""))
        xprovis = clean(row.get("ED_XPROVIS", ""))
        debito  = clean(row.get("ED_DEBITO", ""))
        credit  = clean(row.get("ED_CREDIT", ""))
        conta   = clean(row.get("ED_CONTA", ""))
        mob     = cod in naturezas_banco

        def _add(campo, val, regra, sev):
            erros.append({
                "ED_CODIGO":  cod,
                "ED_DESCR":   desc,
                "ED_XCTB":    xctb,
                "ED_XBAIXA":  xbaixa,
                "ED_XPROVIS": xprovis,
                "CAMPO_ERRO": campo,
                "VALOR_ATUAL":val or "(vazio)",
                "REGRA":      regra,
                "SEVERIDADE": sev,
                "MOV_BANCO":  "Sim" if mob else "Não",
            })

        # Regra 1 — ED_XCTB inválido para natureza bancária
        if mob and xctb in ("Nao", "Não", "N", "Provisao", "Provisão", "P"):
            _add("ED_XCTB", xctb,
                 "Natureza bancária NÃO pode ter XCTB=Não/Provisão", "CRÍTICO")

        # Regra 2 — ED_XPROVIS=Natureza exige ED_DEBITO e ED_CREDIT
        if xprovis == "Natureza":
            if not debito:
                _add("ED_DEBITO", debito,
                     "ED_XPROVIS=Natureza exige ED_DEBITO preenchido", "ALTO")
            if not credit:
                _add("ED_CREDIT", credit,
                     "ED_XPROVIS=Natureza exige ED_CREDIT preenchido", "ALTO")

        # Regra 3 — ED_XPROVIS=Normal + banco → ED_CONTA obrigatório
        if xprovis == "Normal" and mob and not conta:
            _add("ED_CONTA", conta,
                 "ED_XPROVIS=Normal + movimenta banco → ED_CONTA obrigatório", "ALTO")

        # Regra 4 — ED_XBAIXA=Débito → ED_DEBITO obrigatório
        if xbaixa in ("Debito", "Débito") and not debito:
            _add("ED_DEBITO", debito,
                 "ED_XBAIXA=Débito exige ED_DEBITO preenchido", "MÉDIO")

        # Regra 5 — ED_XBAIXA=Crédito → ED_CREDIT obrigatório
        if xbaixa in ("Credito", "Crédito") and not credit:
            _add("ED_CREDIT", credit,
                 "ED_XBAIXA=Crédito exige ED_CREDIT preenchido", "MÉDIO")

    return pd.DataFrame(erros)


# ══════════════════════════════════════════════════════════════
# EXPORTAÇÃO XLSX
# ══════════════════════════════════════════════════════════════

def export_xlsx(results: dict) -> bytes:
    """Gera o arquivo Excel final com todas as abas de auditoria."""
    import io
    from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    buf = io.BytesIO()

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        results.get("resumo",         pd.DataFrame()).to_excel(writer, sheet_name="0_Resumo",           index=False)
        results.get("gaps",           pd.DataFrame()).to_excel(writer, sheet_name="1_Gaps_SE5",          index=False)
        results.get("compliance",     pd.DataFrame()).to_excel(writer, sheet_name="2_Compliance_Contas", index=False)
        results.get("erros_sed",      pd.DataFrame()).to_excel(writer, sheet_name="3_Naturezas_SED",     index=False)
        results.get("matches_n2",     pd.DataFrame()).to_excel(writer, sheet_name="4_Matches_N2_Hist",   index=False)
        results.get("matches_n3",     pd.DataFrame()).to_excel(writer, sheet_name="4b_Matches_N3_DtVal", index=False)
        results.get("expurgos",       pd.DataFrame()).to_excel(writer, sheet_name="5_Expurgos",          index=False)

        # Formatação básica
        wb = writer.book
        AZUL = PatternFill("solid", fgColor="1F3864")
        ZEBRA = PatternFill("solid", fgColor="DCE6F1")
        F_H = Font(name="Arial", bold=True, color="FFFFFF", size=10)
        F_B = Font(name="Arial", size=9)
        THIN = Side(style="thin", color="D9D9D9")
        BRD = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
        AC = Alignment(horizontal="center", vertical="center")
        AL = Alignment(horizontal="left", vertical="center")

        for ws in wb.worksheets:
            ws.freeze_panes = "A2"
            for i, row in enumerate(ws.iter_rows(), 1):
                for cell in row:
                    cell.border = BRD
                    if i == 1:
                        cell.fill = AZUL; cell.font = F_H; cell.alignment = AC
                    else:
                        cell.font = F_B; cell.alignment = AL
                        cell.fill = ZEBRA if i % 2 == 0 else PatternFill("solid", fgColor="FFFFFF")
            for col in ws.columns:
                mx = max((len(str(c.value or "")) for c in col), default=8)
                ws.column_dimensions[get_column_letter(col[0].column)].width = min(mx + 3, 50)
            ws.row_dimensions[1].height = 22

    buf.seek(0)
    return buf.read()


# ══════════════════════════════════════════════════════════════════
# STATE — Gerenciador de sessão (usa st importado acima)
# ══════════════════════════════════════════════════════════════════
KEYS = [
    "se5", "se1", "se2", "ct2", "ct2_850",
    "sa6", "zc1", "sed", "ct5", "ctl",
    "se5_banc", "se5_expurgo",
    "conciliacao_result",
    "compliance_result",
    "erros_sed",
    "naturezas_banco",
    "arquivos_carregados",
]


def init_state():
    for k in KEYS:
        if k not in st.session_state:
            st.session_state[k] = None
    if "arquivos_carregados" not in st.session_state:
        st.session_state["arquivos_carregados"] = False


def get(key):
    return st.session_state.get(key)


def set_(key, value):
    st.session_state[key] = value


def clear():
    for k in KEYS:
        st.session_state[k] = None
    st.session_state["arquivos_carregados"] = False


def is_ready() -> bool:
    """Verifica se os arquivos mínimos foram carregados."""
    return (
        st.session_state.get("se5") is not None and
        st.session_state.get("ct2_850") is not None
    )


def has_sed() -> bool:
    return st.session_state.get("sed") is not None


def has_sa6() -> bool:
    return st.session_state.get("sa6") is not None


def has_zc1() -> bool:
    return st.session_state.get("zc1") is not None


# ══════════════════════════════════════════════════════════════════
# PÁGINAS
# ══════════════════════════════════════════════════════════════════

# ── UPLOAD ────────────────────────────────────────────────────
def page_upload():
    init_state()

    st.markdown("## 📂 Upload de Arquivos")
    st.markdown(
        "Carregue os arquivos exportados do ERP Protheus. "
        "Os formatos aceitos são **`.xlsx`** e **`.csv`**."
    )

    # ── Área de Upload ─────────────────────────────────────────
    st.markdown("### Arquivos Obrigatórios")
    col1, col2, col3 = st.columns(3)
    with col1:
        f_se5 = st.file_uploader("SE5 — Movimentos Bancários", type=["xlsx","csv"], key="up_se5")
        f_ct2 = st.file_uploader("CT2 — Lançamentos Contábeis", type=["xlsx","csv"], key="up_ct2")
    with col2:
        f_sed = st.file_uploader("SED — Naturezas Financeiras", type=["xlsx","csv"], key="up_sed")
        f_sa6 = st.file_uploader("SA6 — Cadastro de Bancos",   type=["xlsx","csv"], key="up_sa6")
    with col3:
        f_zc1 = st.file_uploader("ZC1 — Amarrações Contábeis", type=["xlsx","csv"], key="up_zc1")
        f_ctl = st.file_uploader("CTL — Chaves de Lançamento", type=["xlsx","csv"], key="up_ctl")

    st.markdown("### Arquivos Complementares")
    col4, col5, col6 = st.columns(3)
    with col4:
        f_se1 = st.file_uploader("SE1 — Contas a Receber", type=["xlsx","csv"], key="up_se1")
    with col5:
        f_se2 = st.file_uploader("SE2 — Contas a Pagar",   type=["xlsx","csv"], key="up_se2")
    with col6:
        f_ct5 = st.file_uploader("CT5 — Lançamentos Padrão", type=["xlsx","csv"], key="up_ct5")

    # ── Botão Processar ────────────────────────────────────────
    st.markdown("---")
    col_btn, col_status = st.columns([1, 3])
    with col_btn:
        processar = st.button("🚀 Processar Arquivos", type="primary", use_container_width=True)

    if processar:
        if f_se5 is None or f_ct2 is None:
            st.error("❌ **SE5** e **CT2** são obrigatórios para iniciar a conciliação.")
            return

        with st.spinner("Carregando e processando arquivos..."):
            progress = st.progress(0, text="Lendo SE5...")

            # SE5
            se5_raw = load_file(f_se5)
            se5_banc, se5_exp = filter_expurgo_se5(se5_raw)
            set_("se5", se5_raw)
            set_("se5_banc", se5_banc)
            set_("se5_expurgo", se5_exp)
            progress.progress(15, text="Lendo CT2...")

            # CT2
            ct2_raw = load_file(f_ct2)
            ct2_850 = filter_lote_ct2(ct2_raw)
            set_("ct2", ct2_raw)
            set_("ct2_850", ct2_850)
            progress.progress(30, text="Lendo arquivos de suporte...")

            # SED
            if f_sed:
                sed = load_sed(f_sed)
                set_("sed", sed)
            progress.progress(45, text="Lendo SA6...")

            # SA6
            if f_sa6:
                sa6 = load_file(f_sa6)
                set_("sa6", sa6)

            # ZC1
            if f_zc1:
                zc1 = load_file(f_zc1)
                set_("zc1", zc1)
            progress.progress(60, text="Executando conciliação SE5×CT2...")

            # ── CONCILIAÇÃO (N1 + N2 + N3) ─────────────────────
            # N3 usa contas bancárias SA6 para filtrar CT2 por DATA+VALOR
            contas_bancarias_n3 = set()
            sa6_tmp = get("sa6")
            if sa6_tmp is not None:
                sa6_act_tmp = sa6_tmp[sa6_tmp["D_E_L_E_T_"] != "*"] if "D_E_L_E_T_" in sa6_tmp.columns else sa6_tmp
                contas_bancarias_n3 = set(sa6_act_tmp["A6_CONTA"].astype(str).str.strip()) - {"", "nan"}

            conc = run_conciliacao(se5_banc, ct2_850, contas_bancarias_n3)
            set_("conciliacao_result", conc)
            progress.progress(75, text="Validando contas e compliance...")

            # ── COMPLIANCE ─────────────────────────────────────
            if f_sa6 and f_zc1:
                comp = run_compliance_contas(
                    ct2_850,
                    get("sa6"),
                    get("zc1"),
                )
                set_("compliance_result", comp)
            progress.progress(88, text="Auditando naturezas SED...")

            # ── SED NATUREZAS ──────────────────────────────────
            if f_sed:
                naturezas_banco = set(se5_banc["E5_NATUREZ_C"].astype(str).str.strip().tolist())
                set_("naturezas_banco", naturezas_banco)
                erros = run_auditoria_sed(get("sed"), naturezas_banco)
                set_("erros_sed", erros)

            # Complementares
            if f_se1: set_("se1", load_file(f_se1))
            if f_se2: set_("se2", load_file(f_se2))
            if f_ct5: set_("ct5", load_file(f_ct5))
            if f_ctl: set_("ctl", load_file(f_ctl))

            set_("arquivos_carregados", True)
            progress.progress(100, text="✅ Processamento concluído!")

        st.success("✅ Todos os arquivos foram processados com sucesso!")
        _show_summary()

    elif get("arquivos_carregados"):
        st.info("ℹ️ Arquivos já carregados nesta sessão. Navegue pelas abas para ver os resultados.")
        _show_summary()


def _show_summary():
    """Exibe resumo rápido dos arquivos carregados."""
    conc = get("conciliacao_result")
    if not conc:
        return

    st.markdown("---")
    st.markdown("### 📊 Visão Rápida")
    c1, c2, c3, c4 = st.columns(4)

    with c1:
        ct2_850 = get("ct2_850")
        n = len(ct2_850) if ct2_850 is not None else 0
        st.metric("CT2 Lote 008850", f"{n:,}")

    with c2:
        se5_banc = get("se5_banc")
        n = len(se5_banc) if se5_banc is not None else 0
        st.metric("SE5 Bancários", f"{n:,}")

    with c3:
        st.metric("SE5 Gaps ⚠", f"{conc['total_gaps']:,}",
                  delta=f"R$ {conc['valor_gaps']:,.2f}", delta_color="inverse")

    with c4:
        erros = get("erros_sed")
        n = len(erros) if erros is not None else 0
        st.metric("Erros SED", f"{n:,}", delta_color="inverse")

# ── CONCILIACAO ────────────────────────────────────────────────────
def page_conciliacao():
    init_state()
    st.markdown("## 🔍 Conciliação SE5 × CT2 — Lote 008850")

    if not is_ready():
        st.warning("⚠️ Carregue os arquivos na aba **Upload** primeiro.")
        return

    conc = get("conciliacao_result")
    se5_banc = get("se5_banc")
    se5_exp  = get("se5_expurgo")
    ct2_850  = get("ct2_850")

    # ── KPIs ──────────────────────────────────────────────────
    st.markdown("### Indicadores de Conciliação")
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.metric("CT2 Lote 008850", f"{len(ct2_850):,}")
    with c2:
        st.metric("SE5 Total", f"{len(get('se5')):,}")
    with c3:
        st.metric("SE5 Expurgados", f"{len(se5_exp):,}",
                  help="Tipos: BA, JR, MT, DC, CM, D2, J2, M2, V2, TL, CP, C2 | Motivos: DEV, DAC, MPR")
    with c4:
        st.metric("SE5 Bancários", f"{len(se5_banc):,}")
    with c5:
        gap_pct = conc["total_gaps"] / max(len(se5_banc), 1) * 100
        st.metric("Gaps ⚠", f"{conc['total_gaps']:,}",
                  delta=f"{gap_pct:.1f}% sem CT2", delta_color="inverse")

    # Barra de breakdown dos níveis de match
    st.markdown("---")
    st.markdown("### Breakdown por Nível de Match")
    cm1, cm2, cm3, cm4 = st.columns(4)
    with cm1:
        st.metric("N1 — Chave CTL",       f"{conc.get('total_n1', 0):,}",
                  help="Match exato via KEY_CTL reconstruída (CTL ORDER=2)")
    with cm2:
        st.metric("N2 — Número no HIST",  f"{conc.get('total_n2', 0):,}",
                  help="E5_NUMERO (9 dígitos) encontrado dentro de CT2_HIST")
    with cm3:
        st.metric("N3 — Data + Valor",    f"{conc.get('total_n3', 0):,}",
                  help="Para TR/TE/DH/PA/ES/CH/RA: E5_DTDISPO + E5_VALOR em CT2 bancário")
    with cm4:
        st.metric("⚠ Gaps Reais",         f"{conc['total_gaps']:,}",
                  help=f"R$ {conc['valor_gaps']:,.2f}", delta_color="inverse")

    st.markdown("---")

    # ── Abas detalhadas ────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs([
        f"🔴 Gaps ({conc['total_gaps']:,})",
        f"🟢 N1 — Chave CTL ({conc.get('total_n1',0):,})",
        f"🔵 N2 — Histórico ({len(conc['matches_n2']):,})",
        f"🟡 N3 — Data+Valor ({conc.get('total_n3',0):,})",
    ])

    with tab1:
        gaps = conc["gaps"]
        if len(gaps) == 0:
            st.success("✅ Nenhum gap encontrado!")
        else:
            st.markdown(
                f"**{len(gaps):,} movimentos SE5** com baixa bancária **sem lançamento CT2** no Lote 008850.  \n"
                f"💰 Valor total em aberto: **R$ {conc['valor_gaps']:,.2f}**"
            )
            cols_show = [c for c in [
                "E5_DATA","E5_TIPODOC_C","E5_PREFIXO","E5_NUMERO","E5_PARCELA_2",
                "E5_CLIFOR_6","E5_BANCO_C","E5_VALOR","E5_DTDISPO","E5_NATUREZ_C","E5_MOTBX_C"
            ] if c in gaps.columns]
            st.dataframe(
                gaps[cols_show].rename(columns={
                    "E5_DATA":"DATA","E5_TIPODOC_C":"TIPODOC","E5_PREFIXO":"PREFIXO",
                    "E5_NUMERO":"NÚMERO","E5_PARCELA_2":"PARCELA","E5_CLIFOR_6":"CLIFOR",
                    "E5_BANCO_C":"BANCO","E5_VALOR":"VALOR","E5_DTDISPO":"DTDISPO",
                    "E5_NATUREZ_C":"NATUREZA","E5_MOTBX_C":"MOTIVO",
                }),
                use_container_width=True, height=420,
            )
            st.download_button(
                "⬇️ Exportar Gaps (CSV)",
                data=gaps[cols_show].to_csv(index=False, sep=";", decimal=","),
                file_name="gaps_se5_ct2.csv",
                mime="text/csv",
            )

    with tab2:
        m1 = conc["matches_n1"]
        if len(m1) == 0:
            st.info("Nenhum match via chave CTL encontrado.")
        else:
            st.success(f"✅ {len(m1):,} registros conciliados via **KEY_CTL** (Nível 1 — máxima precisão).")
            cols_show = [c for c in [
                "E5_DATA","E5_NUMERO","E5_CLIFOR_6","E5_VALOR","E5_DTDISPO","KEY_CTL"
            ] if c in m1.columns]
            st.dataframe(m1[cols_show].head(500), use_container_width=True, height=380)

    with tab3:
        m2 = conc["matches_n2"]
        if len(m2) == 0:
            st.info("Nenhum match via histórico.")
        else:
            div_data  = conc["divergencias_data"]
            div_valor = conc["divergencias_valor"]
            col_a, col_b = st.columns(2)
            with col_a:
                st.metric("Total Matches N2", f"{len(m2):,}")
                st.metric("⚠ DTDISPO ≠ CT2_DATA", f"{len(div_data):,}")
            with col_b:
                st.metric("⚠ Divergência de Valor", f"{len(div_valor):,}")

            filtro = st.selectbox(
                "Filtrar",
                ["Todos", "Apenas divergências de data", "Apenas divergências de valor"]
            )
            df_show = m2
            if filtro == "Apenas divergências de data":
                df_show = div_data
            elif filtro == "Apenas divergências de valor":
                df_show = div_valor

            st.dataframe(df_show, use_container_width=True, height=420)

    with tab4:
        m3 = conc.get("matches_n3", pd.DataFrame())
        if len(m3) == 0:
            st.info("Nenhum match N3 encontrado.")
        else:
            st.info(
                "**Nível 3 — Data + Valor:** Aplicado para tipos `TR, TE, DH, PA, ES, CH, RA` "
                "que não possuem número de título único. "
                "A chave de match é `E5_DTDISPO + E5_VALOR` contra lançamentos CT2 com contas bancárias (SA6)."
            )
            st.success(f"✅ **{conc.get('total_n3',0):,} movimentos SE5** conciliados via Data + Valor.")

            # Filtros
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                tipos_n3 = sorted(m3["E5_TIPODOC"].unique().tolist()) if "E5_TIPODOC" in m3.columns else []
                tipo_sel = st.multiselect("TIPODOC", tipos_n3, default=tipos_n3, key="n3_tipo")
            with col_f2:
                bancos_n3 = sorted(m3["E5_BANCO"].astype(str).unique().tolist()) if "E5_BANCO" in m3.columns else []
                banco_sel = st.multiselect("Banco", bancos_n3, default=bancos_n3, key="n3_banco")

            df_show = m3
            if tipo_sel:
                df_show = df_show[df_show["E5_TIPODOC"].isin(tipo_sel)]
            if banco_sel:
                df_show = df_show[df_show["E5_BANCO"].astype(str).isin(banco_sel)]

            st.dataframe(df_show, use_container_width=True, height=420)
            st.download_button(
                "⬇️ Exportar Matches N3 (CSV)",
                data=df_show.to_csv(index=False, sep=";", decimal=","),
                file_name="matches_n3_data_valor.csv",
                mime="text/csv",
            )

# ── COMPLIANCE ────────────────────────────────────────────────────
def page_compliance():
    init_state()
    st.markdown("## ⚖️ Compliance de Contas — ZC1 / SA6")

    if not is_ready():
        st.warning("⚠️ Carregue os arquivos na aba **Upload** primeiro.")
        return

    comp = get("compliance_result")
    if comp is None:
        st.warning("⚠️ SA6 e ZC1 não foram carregados. Recarregue com esses arquivos.")
        return

    # KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("BX.REC Total",         f"{comp['total_bx_rec']:,}")
    with c2: st.metric("⚠ BX.REC Divergentes", f"{comp['total_rec_div']:,}", delta_color="inverse")
    with c3: st.metric("BX.PAG Total",          f"{comp['total_bx_pag']:,}")
    with c4: st.metric("⚠ BX.PAG Divergentes", f"{comp['total_pag_div']:,}", delta_color="inverse")

    st.markdown("---")
    st.markdown(
        f"**Conta Clientes esperada (ZC1 ID=1):** `{comp['conta_clientes']}`  \n"
        f"**Conta Fornecedores esperada (ZC1 ID=2):** `{comp['conta_fornecedor']}`  \n"
        f"**Contas Bancárias (SA6):** `{', '.join(sorted(comp['contas_bancarias']))}`"
    )

    st.markdown("---")
    div = comp["divergencias"]
    if len(div) == 0:
        st.success("✅ Nenhuma divergência de conta encontrada!")
        return

    tipo_filtro = st.radio("Tipo de lançamento", ["Todos", "BX.REC", "BX.PAG"], horizontal=True)
    df_show = div if tipo_filtro == "Todos" else div[div["TIPO"] == tipo_filtro]

    st.markdown(f"**{len(df_show):,} divergências** encontradas")
    st.dataframe(df_show, use_container_width=True, height=450)

    st.download_button(
        "⬇️ Exportar Divergências (CSV)",
        data=df_show.to_csv(index=False, sep=";", decimal=","),
        file_name="compliance_contas.csv",
        mime="text/csv",
    )

# ── NATUREZAS ────────────────────────────────────────────────────
SEV_ORDER = {"CRÍTICO": 0, "ALTO": 1, "MÉDIO": 2}
SEV_COLOR = {"CRÍTICO": "🔴", "ALTO": "🟠", "MÉDIO": "🟡"}


def page_naturezas():
    init_state()
    st.markdown("## 📋 Naturezas SED — Auditoria de Cadastro")

    if not is_ready():
        st.warning("⚠️ Carregue os arquivos na aba **Upload** primeiro.")
        return

    erros = get("erros_sed")
    if erros is None or len(erros) == 0:
        if not has_sed():
            st.warning("⚠️ Arquivo SED não foi carregado.")
        else:
            st.success("✅ Nenhum erro cadastral encontrado nas naturezas SED!")
        return

    # KPIs por severidade
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Total de Erros", f"{len(erros):,}", delta_color="inverse")
    with c2:
        n = int((erros["SEVERIDADE"] == "CRÍTICO").sum())
        st.metric("🔴 Crítico",  f"{n:,}", delta_color="inverse")
    with c3:
        n = int((erros["SEVERIDADE"] == "ALTO").sum())
        st.metric("🟠 Alto", f"{n:,}", delta_color="inverse")
    with c4:
        n = int((erros["SEVERIDADE"] == "MÉDIO").sum())
        st.metric("🟡 Médio", f"{n:,}")

    st.markdown("---")

    # Filtros
    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        sev_filtro = st.multiselect(
            "Severidade", ["CRÍTICO","ALTO","MÉDIO"],
            default=["CRÍTICO","ALTO","MÉDIO"]
        )
    with col_f2:
        mob_filtro = st.radio("Movimenta banco", ["Todos","Sim","Não"], horizontal=True)
    with col_f3:
        campo_filtro = st.multiselect(
            "Campo com erro",
            erros["CAMPO_ERRO"].unique().tolist(),
            default=erros["CAMPO_ERRO"].unique().tolist()
        )

    df = erros[erros["SEVERIDADE"].isin(sev_filtro) & erros["CAMPO_ERRO"].isin(campo_filtro)]
    if mob_filtro != "Todos":
        df = df[df["MOV_BANCO"] == mob_filtro]

    st.markdown(f"**{len(df):,} erros** após filtros")

    # Exibição com ícones
    df_show = df.copy()
    df_show.insert(0, "●", df_show["SEVERIDADE"].map(SEV_COLOR))
    st.dataframe(df_show, use_container_width=True, height=480)

    st.download_button(
        "⬇️ Exportar Erros SED (CSV)",
        data=df.to_csv(index=False, sep=";", decimal=","),
        file_name="erros_naturezas_sed.csv",
        mime="text/csv",
    )

    # Tabela resumo por regra
    st.markdown("---")
    st.markdown("#### Resumo por Regra")
    resumo_regra = (
        erros.groupby(["CAMPO_ERRO","REGRA","SEVERIDADE"])
        .size()
        .reset_index(name="QTD")
        .sort_values("QTD", ascending=False)
    )
    st.dataframe(resumo_regra, use_container_width=True)

# ── MATCHES ────────────────────────────────────────────────────
def page_matches():
    init_state()
    st.markdown("## 🔗 Matches por Aproximação")

    if not is_ready():
        st.warning("⚠️ Carregue os arquivos na aba **Upload** primeiro.")
        return

    conc = get("conciliacao_result")
    if not conc:
        st.warning("⚠️ Execute o processamento na aba **Upload** primeiro.")
        return

    m2        = conc.get("matches_n2", pd.DataFrame())
    m3        = conc.get("matches_n3", pd.DataFrame())
    div_data  = conc.get("divergencias_data",  pd.DataFrame())
    div_valor = conc.get("divergencias_valor", pd.DataFrame())

    # ── KPIs gerais ───────────────────────────────────────────
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("N2 — Número em HIST", f"{conc.get('total_n2', 0):,}",
                  help="E5_NUMERO (9 dígitos) encontrado dentro de CT2_HIST")
    with c2:
        st.metric("N3 — Data + Valor", f"{conc.get('total_n3', 0):,}",
                  help="Para TR/TE/DH/PA/ES/CH/RA sem número de título")
    with c3:
        st.metric("⚠ DTDISPO ≠ CT2_DATA", f"{len(div_data):,}",
                  help="CT2_DATA deve = E5_DTDISPO para baixas bancárias",
                  delta_color="inverse")
    with c4:
        st.metric("⚠ Divergência de Valor", f"{len(div_valor):,}", delta_color="inverse")

    st.markdown("---")

    tab_n2, tab_n3 = st.tabs([
        f"🔵 N2 — Número em CT2_HIST  ({len(m2):,} linhas)",
        f"🟡 N3 — Data + Valor  ({conc.get('total_n3', 0):,} SE5 conciliados)",
    ])

    # ── TAB N2 ────────────────────────────────────────────────
    with tab_n2:
        if len(m2) == 0:
            st.info("Nenhum match N2 encontrado.")
        else:
            st.info(
                "**Nível 2:** E5_NUMERO (9 dígitos) localizado dentro de `CT2_HIST`.  \n"
                "**Regra de Data:** `CT2_DATA` deve ser igual a `E5_DTDISPO` — "
                "diferenças indicam possível lançamento fora de competência."
            )
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                filtro_n2 = st.selectbox("Filtrar registros", [
                    "Todos os matches",
                    "Apenas divergências de data",
                    "Apenas divergências de valor",
                    "Data E valor divergentes",
                ], key="n2_filtro")
            with col_f2:
                banco_filtro = st.text_input("Filtrar por banco (E5_BANCO)", "", key="n2_banco")

            df_show = m2.copy()
            if filtro_n2 == "Apenas divergências de data":
                df_show = div_data
            elif filtro_n2 == "Apenas divergências de valor":
                df_show = div_valor
            elif filtro_n2 == "Data E valor divergentes":
                df_show = m2[(m2["DATA_OK"] != "OK") & (m2["DIF_VALOR"] != 0)]

            if banco_filtro.strip():
                df_show = df_show[
                    df_show["E5_BANCO"].astype(str).str.contains(banco_filtro.strip(), case=False, na=False)
                ]

            st.markdown(f"**{len(df_show):,} registros**")
            st.dataframe(df_show, use_container_width=True, height=420)
            st.download_button("⬇️ Exportar N2 (CSV)",
                data=df_show.to_csv(index=False, sep=";", decimal=","),
                file_name="matches_n2_hist.csv", mime="text/csv", key="dl_n2")

    # ── TAB N3 ────────────────────────────────────────────────
    with tab_n3:
        if len(m3) == 0:
            st.info("Nenhum match N3 encontrado.\n\nVerifique se SA6 foi carregado "
                    "(necessário para identificar contas bancárias no CT2).")
        else:
            st.info(
                "**Nível 3:** Aplicado para `TR, TE, DH, PA, ES, CH, RA` — "
                "tipos que **não possuem número de título** único.  \n"
                "Chave: `E5_DTDISPO + E5_VALOR` contra CT2 com contas bancárias (SA6)."
            )
            kc1, kc2, kc3 = st.columns(3)
            with kc1:
                tipos_n3 = m3["E5_TIPODOC"].value_counts().to_dict() if "E5_TIPODOC" in m3.columns else {}
                st.metric("Tipos conciliados", f"{len(tipos_n3)}")
                for tp, qt in tipos_n3.items():
                    st.caption(f"  {tp}: {qt:,}")
            with kc2:
                val_n3 = m3["E5_VALOR"].sum() if "E5_VALOR" in m3.columns else 0
                st.metric("Valor total conciliado", f"R$ {val_n3:,.2f}")
            with kc3:
                st.metric("Linhas CT2 relacionadas", f"{len(m3):,}")

            st.markdown("---")
            col_f1, col_f2 = st.columns(2)
            with col_f1:
                tipos_disp = sorted(m3["E5_TIPODOC"].astype(str).unique().tolist()) if "E5_TIPODOC" in m3.columns else []
                tipo_sel = st.multiselect("TIPODOC", tipos_disp, default=tipos_disp, key="n3_tipo")
            with col_f2:
                bancos_disp = sorted(m3["E5_BANCO"].astype(str).unique().tolist()) if "E5_BANCO" in m3.columns else []
                banco_sel = st.multiselect("Banco", bancos_disp, default=bancos_disp, key="n3_banco")

            df_n3 = m3.copy()
            if tipo_sel and "E5_TIPODOC" in df_n3.columns:
                df_n3 = df_n3[df_n3["E5_TIPODOC"].isin(tipo_sel)]
            if banco_sel and "E5_BANCO" in df_n3.columns:
                df_n3 = df_n3[df_n3["E5_BANCO"].astype(str).isin(banco_sel)]

            st.markdown(f"**{len(df_n3):,} linhas** após filtros")
            st.dataframe(df_n3, use_container_width=True, height=420)
            st.download_button("⬇️ Exportar N3 (CSV)",
                data=df_n3.to_csv(index=False, sep=";", decimal=","),
                file_name="matches_n3_data_valor.csv", mime="text/csv", key="dl_n3")

# ── EXPURGOS ────────────────────────────────────────────────────
def page_expurgos():
    init_state()
    st.markdown("## 🚫 Expurgos SE5 — Registros Não Bancários")

    if not is_ready():
        st.warning("⚠️ Carregue os arquivos na aba **Upload** primeiro.")
        return

    se5_exp = get("se5_expurgo")
    if se5_exp is None or len(se5_exp) == 0:
        st.success("✅ Nenhum registro expurgado.")
        return

    st.info(
        "**Tipos expurgados:** `BA, JR, MT, DC, CM, D2, J2, M2, V2, TL, CP, C2`  \n"
        "**Motivos expurgados:** `DEV, DAC, MPR`  \n"
        "Estes registros não movimentam banco real e foram removidos da base de conciliação."
    )

    # KPIs por tipo
    tipos_count = se5_exp["E5_TIPODOC_C"].value_counts()
    st.markdown("#### Distribuição por Tipo")
    cols = st.columns(min(len(tipos_count), 6))
    for i, (tipo, qtd) in enumerate(tipos_count.items()):
        if i < len(cols):
            with cols[i]:
                st.metric(f"Tipo {tipo}", qtd)

    st.markdown("---")

    cols_show = [c for c in [
        "E5_DATA","E5_TIPODOC_C","E5_PREFIXO","E5_NUMERO",
        "E5_CLIFOR","E5_VALOR","E5_NATUREZ_C","E5_MOTBX_C"
    ] if c in se5_exp.columns]

    st.dataframe(
        se5_exp[cols_show].rename(columns={
            "E5_TIPODOC_C":"TIPODOC","E5_NATUREZ_C":"NATUREZA","E5_MOTBX_C":"MOTBX"
        }),
        use_container_width=True, height=420
    )

    st.download_button(
        "⬇️ Exportar Expurgos (CSV)",
        data=se5_exp[cols_show].to_csv(index=False, sep=";", decimal=","),
        file_name="se5_expurgos.csv",
        mime="text/csv",
    )

# ── RELATORIO ────────────────────────────────────────────────────
def page_relatorio():
    init_state()
    st.markdown("## 📊 Relatório Final — Auditoria Protheus Lote 008850")

    if not is_ready():
        st.warning("⚠️ Carregue os arquivos na aba **Upload** primeiro.")
        return

    conc    = get("conciliacao_result")
    comp    = get("compliance_result")
    erros   = get("erros_sed")
    se5_banc= get("se5_banc")
    se5_exp = get("se5_expurgo")
    ct2_850 = get("ct2_850")

    # ── Painel de Resultados ───────────────────────────────────
    st.markdown("### 🔵 Escopo")
    c1, c2, c3 = st.columns(3)
    with c1: st.metric("CT2 Lote 008850", f"{len(ct2_850):,}" if ct2_850 is not None else "—")
    with c2: st.metric("SE5 Base Bancária", f"{len(se5_banc):,}" if se5_banc is not None else "—")
    with c3: st.metric("SE5 Expurgos",      f"{len(se5_exp):,}"  if se5_exp  is not None else "—")

    st.markdown("---")
    st.markdown("### 🔴 Gaps de Lançamento")
    if conc:
        c1, c2 = st.columns(2)
        with c1: st.metric("SE5 sem CT2 (Gaps)", f"{conc['total_gaps']:,}", delta_color="inverse")
        with c2: st.metric("Valor Total em Aberto",
                           f"R$ {conc['valor_gaps']:,.2f}", delta_color="inverse")
        with st.expander("Ver gaps"):
            st.dataframe(conc["gaps"], use_container_width=True, height=300)

    st.markdown("---")
    st.markdown("### 🟠 Compliance de Contas")
    if comp:
        c1, c2 = st.columns(2)
        with c1: st.metric("BX.REC Divergentes", f"{comp['total_rec_div']:,}", delta_color="inverse")
        with c2: st.metric("BX.PAG Divergentes", f"{comp['total_pag_div']:,}", delta_color="inverse")
        with st.expander("Ver divergências"):
            st.dataframe(comp["divergencias"], use_container_width=True, height=300)

    st.markdown("---")
    st.markdown("### 📋 Naturezas SED")
    if erros is not None and len(erros) > 0:
        c1, c2, c3 = st.columns(3)
        with c1: st.metric("Total Erros", f"{len(erros):,}", delta_color="inverse")
        with c2: st.metric("Crítico",     f"{int((erros['SEVERIDADE']=='CRÍTICO').sum()):,}", delta_color="inverse")
        with c3: st.metric("Alto",        f"{int((erros['SEVERIDADE']=='ALTO').sum()):,}",    delta_color="inverse")
        with st.expander("Ver erros"):
            st.dataframe(erros, use_container_width=True, height=300)
    elif erros is not None:
        st.success("✅ Nenhum erro nas naturezas SED.")

    st.markdown("---")
    st.markdown("### 🔗 Matches por Nível")
    if conc:
        m2 = conc.get("matches_n2", pd.DataFrame())
        m3 = conc.get("matches_n3", pd.DataFrame())
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("N1 — Chave CTL",        f"{conc.get('total_n1',0):,}")
        with c2: st.metric("N2 — Número em HIST",   f"{conc.get('total_n2',0):,}")
        with c3: st.metric("N3 — Data+Valor",        f"{conc.get('total_n3',0):,}",
                           help="TR/TE/DH/PA/ES/CH/RA sem número de título")
        with c4:
            st.metric("⚠ Divergência Data/Valor",
                      f"{len(conc['divergencias_data']):,} / {len(conc['divergencias_valor']):,}",
                      delta_color="inverse")

    # ── Exportação XLSX ────────────────────────────────────────
    st.markdown("---")
    st.markdown("### ⬇️ Exportar Relatório Completo")

    if st.button("🗂️ Gerar Arquivo Excel (.xlsx)", type="primary"):
        with st.spinner("Gerando relatório..."):
            # Monta resumo
            resumo_data = [
                {"INDICADOR": "CT2 Lote 008850 — Registros",            "VALOR": len(ct2_850) if ct2_850 is not None else 0},
                {"INDICADOR": "SE5 Bancários (base conciliação)",        "VALOR": len(se5_banc) if se5_banc is not None else 0},
                {"INDICADOR": "SE5 Expurgados (não bancários)",          "VALOR": len(se5_exp)  if se5_exp  is not None else 0},
                {"INDICADOR": "SE5 GAPS REAIS (sem CT2) ⚠",             "VALOR": conc["total_gaps"]   if conc else 0},
                {"INDICADOR": "SE5 Valor Total Gaps (R$) ⚠",            "VALOR": f"R$ {conc['valor_gaps']:,.2f}" if conc else 0},
                {"INDICADOR": "N1 — Matches Chave CTL",                  "VALOR": conc.get("total_n1",0) if conc else 0},
                {"INDICADOR": "N2 — Matches Número em HIST",             "VALOR": conc.get("total_n2",0) if conc else 0},
                {"INDICADOR": "N3 — Matches Data+Valor (TR/TE/DH…) ★",  "VALOR": conc.get("total_n3",0) if conc else 0},
                {"INDICADOR": "BX.REC Divergentes ⚠",                   "VALOR": comp["total_rec_div"] if comp else "—"},
                {"INDICADOR": "BX.PAG Divergentes ⚠",                   "VALOR": comp["total_pag_div"] if comp else "—"},
                {"INDICADOR": "Erros SED ⚠",                            "VALOR": len(erros) if erros is not None else "—"},
                {"INDICADOR": "Divergências Data (DTDISPO≠CT2_DATA)",   "VALOR": len(conc["divergencias_data"])  if conc else 0},
                {"INDICADOR": "Divergências Valor",                      "VALOR": len(conc["divergencias_valor"]) if conc else 0},
            ]

            m3 = conc.get("matches_n3", pd.DataFrame()) if conc else pd.DataFrame()
            results = {
                "resumo":     pd.DataFrame(resumo_data),
                "gaps":       conc["gaps"]             if conc else pd.DataFrame(),
                "compliance": comp["divergencias"]     if comp else pd.DataFrame(),
                "erros_sed":  erros                    if erros is not None else pd.DataFrame(),
                "matches_n2": conc["matches_n2"]       if conc else pd.DataFrame(),
                "matches_n3": m3,
                "expurgos":   se5_exp[["E5_DATA","E5_TIPODOC_C","E5_NUMERO","E5_CLIFOR","E5_VALOR","E5_NATUREZ_C","E5_MOTBX_C"]]
                              if se5_exp is not None and len(se5_exp) > 0 else pd.DataFrame(),
            }

            xlsx_bytes = export_xlsx(results)

        st.download_button(
            label="📥 Baixar Relatório Excel",
            data=xlsx_bytes,
            file_name="auditoria_protheus_lote008850.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.success("✅ Relatório gerado com sucesso!")


# ══════════════════════════════════════════════════════════════════
# ROTEAMENTO
# ══════════════════════════════════════════════════════════════════
PAGES = {
    "📂 Upload de Arquivos":      page_upload,
    "🔍 Conciliação SE5×CT2":    page_conciliacao,
    "⚖️  Compliance de Contas":   page_compliance,
    "📋 Naturezas SED":           page_naturezas,
    "🔗 Matches por Aproximação": page_matches,
    "🚫 Expurgos SE5":            page_expurgos,
    "📊 Relatório Final":         page_relatorio,
}

with st.sidebar:
    st.markdown('<p class="sidebar-title">⬡ Protheus Audit</p>', unsafe_allow_html=True)
    st.markdown("---")
    st.caption("LOTE AUDITADO")
    st.code("008850", language=None)
    st.markdown("---")
    st.caption("HIERARQUIA DE MATCH")
    st.markdown("""
<div style="font-family:'IBM Plex Mono',monospace;font-size:11px;color:#8B949E;line-height:1.8;">
  N1 · Chave CTL<br>
  N2 · Número em HIST<br>
  N3 · Data + Valor ★
</div>
""", unsafe_allow_html=True)
    st.markdown("---")
    page_names = list(PAGES.keys())
    selection  = st.radio("Navegação", page_names, label_visibility="collapsed")
    st.markdown("---")
    st.caption("v1.1.0 · Jul/2025")

active = selection if selection in PAGES else page_names[0]
PAGES[active]()
