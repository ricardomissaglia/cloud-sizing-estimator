import os
import sqlite3
from datetime import datetime
from pathlib import Path
import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "cloud_sizing.db"
COOLDOWN_MINUTES = 60

# Lê a chave do arquivo secrets.toml (local) ou do painel Secrets (Streamlit Cloud)
try:
    AWESOME_API_KEY = st.secrets.get("AWESOME_API_KEY", "")
except Exception:
    AWESOME_API_KEY = os.getenv("AWESOME_API_KEY", "")


def _connect():
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    con.execute("""
        CREATE TABLE IF NOT EXISTS exchange_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rate REAL NOT NULL,
            source TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_api_call TEXT
        )
    """)
    if con.execute("SELECT COUNT(*) FROM exchange_rates").fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        con.execute(
            "INSERT INTO exchange_rates (rate, source, updated_at, last_api_call) VALUES (?, ?, ?, NULL)",
            (5.50, "Padrão Inicial", now),
        )
    con.commit()
    return con


def get_current_exchange() -> dict:
    with _connect() as con:
        row = con.execute("SELECT * FROM exchange_rates ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row)


def has_manual_rate_today() -> bool:
    today = datetime.now().strftime("%Y-%m-%d")
    with _connect() as con:
        row = con.execute(
            "SELECT 1 FROM exchange_rates WHERE source LIKE 'Manual%' AND updated_at LIKE ? LIMIT 1",
            (f"{today}%",),
        ).fetchone()
    return row is not None


def save_manual_rate(rate: float) -> tuple[bool, str]:
    if has_manual_rate_today():
        return False, "A cotação manual de hoje já foi registrada na tabela."
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as con:
        last_api = con.execute(
            "SELECT last_api_call FROM exchange_rates ORDER BY id DESC LIMIT 1"
        ).fetchone()["last_api_call"]
        con.execute(
            "INSERT INTO exchange_rates (rate, source, updated_at, last_api_call) VALUES (?, ?, ?, ?)",
            (float(rate), "Manual (Início do Dia)", now, last_api),
        )
    return True, f"Cotação do dia (R$ {rate:.4f}) gravada com sucesso!"


def get_api_cooldown() -> tuple[bool, int]:
    """Retorna (pode_chamar_api, segundos_restantes)."""
    with _connect() as con:
        row = con.execute(
            "SELECT last_api_call FROM exchange_rates WHERE last_api_call IS NOT NULL ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not row or not row["last_api_call"]:
        return True, 0
    last_dt = datetime.strptime(row["last_api_call"], "%Y-%m-%d %H:%M:%S")
    elapsed_sec = int((datetime.now() - last_dt).total_seconds())
    total_cooldown_sec = COOLDOWN_MINUTES * 60
    if elapsed_sec >= total_cooldown_sec:
        return True, 0
    return False, max(1, total_cooldown_sec - elapsed_sec)


def _consultar_fontes_cambio() -> tuple[float, str]:
    """Tenta AwesomeAPI primeiro; se falhar ou der 403, usa Frankfurter (Banco Central Europeu)."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json",
    }

    # 1ª Tentativa: AwesomeAPI (com chave se configurada)
    url_awesome = "https://economia.awesomeapi.com.br/json/last/USD-BRL"
    if AWESOME_API_KEY and AWESOME_API_KEY != "COLE_SUA_CHAVE_AQUI":
        url_awesome += f"?token={AWESOME_API_KEY}"

    try:
        resp = requests.get(url_awesome, headers=headers, timeout=8)
        if resp.status_code == 200:
            data = resp.json()
            return float(data["USDBRL"]["bid"]), "AwesomeAPI (Ao Vivo)"
    except Exception:
        pass

    # 2ª Tentativa (Plano B automático): Frankfurter API (sem bloqueio de cloud e sem necessidade de chave)
    resp_backup = requests.get("https://frankfurter.app", timeout=8)
    resp_backup.raise_for_status()
    data_backup = resp_backup.json()
    return float(data_backup["rates"]["BRL"]), "API Câmbio Internacional (Backup)"


def fetch_and_save_api_rate() -> tuple[bool, str]:
    allowed, remaining_sec = get_api_cooldown()
    if not allowed:
        mins, secs = divmod(remaining_sec, 60)
        return False, f"API bloqueada por segurança. Aguarde {mins:02d}:{secs:02d} para nova consulta."

    try:
        rate, source_name = _consultar_fontes_cambio()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with _connect() as con:
            con.execute(
                "INSERT INTO exchange_rates (rate, source, updated_at, last_api_call) VALUES (?, ?, ?, ?)",
                (rate, source_name, now, now),
            )
        return True, f"Cotação atualizada ({source_name}): R$ {rate:.4f}"
    except Exception as e:
        return False, f"Falha na consulta: {e}"


def get_exchange_history(limit: int = 10) -> list[dict]:
    with _connect() as con:
        rows = con.execute(
            "SELECT id AS ID, rate AS Cotação, source AS Origem, updated_at AS Data_Hora FROM exchange_rates ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
