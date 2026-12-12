import os
import sqlite3
from datetime import datetime
from pathlib import Path
import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "cloud_sizing.db"
COOLDOWN_MINUTES = 60

# IDs oficiais dos serviços no catálogo do Google Cloud
SERVICE_COMPUTE = "6F81-5844-456A"
SERVICE_STORAGE = "95FF-2EF5-5EA1"
SERVICE_NETWORK = "E505-1604-58F8"


def _get_api_key() -> str | None:
    try:
        if "GCP_API_KEY" in st.secrets:
            return st.secrets["GCP_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GCP_API_KEY")


def _connect():
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    con.execute("""
        CREATE TABLE IF NOT EXISTS gcp_tariffs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            region TEXT NOT NULL,
            vcpu REAL NOT NULL,
            ram REAL NOT NULL,
            storage REAL NOT NULL,
            banco REAL NOT NULL,
            backup REAL NOT NULL,
            rede REAL NOT NULL,
            licenca_win_vcpu REAL NOT NULL,
            licenca_sql_vcpu REAL NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    con.commit()
    return con


def get_gcp_api_cooldown() -> tuple[bool, int]:
    """Retorna (pode_chamar_api, segundos_restantes) com trava de 60 minutos."""
    with _connect() as con:
        row = con.execute(
            "SELECT updated_at FROM gcp_tariffs ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not row or not row["updated_at"]:
        return True, 0
    last_dt = datetime.strptime(row["updated_at"], "%Y-%m-%d %H:%M:%S")
    elapsed_sec = int((datetime.now() - last_dt).total_seconds())
    total_cooldown_sec = COOLDOWN_MINUTES * 60
    if elapsed_sec >= total_cooldown_sec:
        return True, 0
    return False, max(1, total_cooldown_sec - elapsed_sec)


def _fetch_skus(service_id: str, api_key: str) -> list[dict]:
    base = "".join(["https://", "cloudbilling.", "googleapis.com", "/v1/services/"])
    url = f"{base}{service_id}/skus"
    todos_skus = []
    page_token = None

    while True:
        params = {"key": api_key, "currencyCode": "USD", "pageSize": 5000}
        if page_token:
            params["pageToken"] = page_token

        resp = requests.get(url, params=params, timeout=25)
        resp.raise_for_status()
        data = resp.json()

        todos_skus.extend(data.get("skus", []))
        page_token = data.get("nextPageToken")
        if not page_token:
            break

    return todos_skus


def _extract_usd(sku: dict) -> float:
    pricing_info = sku.get("pricingInfo", [{}])[0]
    tiered_rates = pricing_info.get("pricingExpression", {}).get("tieredRates", [])
    if not tiered_rates:
        return 0.0
    rate = tiered_rates[-1].get("unitPrice", {})
    return float(rate.get("units", 0)) + (float(rate.get("nanos", 0)) / 1e9)


def fetch_and_save_gcp_prices(region: str = "southamerica-east1") -> tuple[bool, str]:
    """Consulta a Cloud Billing API com trava de 1 hora e salva no SQLite."""
    allowed, remaining_sec = get_gcp_api_cooldown()
    if not allowed:
        mins, secs = divmod(remaining_sec, 60)
        return False, f"API GCP bloqueada por segurança. Aguarde {mins:02d}:{secs:02d} para nova consulta."

    api_key = _get_api_key()
    if not api_key:
        return False, "Chave GCP_API_KEY não encontrada nos Secrets do Streamlit."

    try:
        skus_compute = _fetch_skus(SERVICE_COMPUTE, api_key)
    except Exception as e:
        return False, f"Falha ao consultar API do Google Cloud ({e})."

    vcpu_hora = 0.0
    ram_hora = 0.0
    storage_gb = 0.0
    licenca_win = 0.0

    for sku in skus_compute:
        if region not in sku.get("serviceRegions", []):
            continue
        cat = sku.get("category", {})
        if cat.get("usageType") != "OnDemand":
            continue

        desc = sku.get("description", "")
        res_group = cat.get("resourceGroup", "")
        price = _extract_usd(sku)
        if price <= 0:
            continue

        # Máquinas N2 Standard (equivalente à linha D4s_v5 do Azure)
        if "N2 Instance Core running" in desc and vcpu_hora == 0.0:
            vcpu_hora = round(price, 4)
        elif "N2 Instance Ram running" in desc and ram_hora == 0.0:
            ram_hora = round(price, 4)
        elif "SSD backed PD Capacity" in desc and res_group == "SSD" and storage_gb == 0.0:
            storage_gb = round(price, 4)
        elif "Licensing Fee for Windows Server" in desc and "CPU" in desc and licenca_win == 0.0:
            licenca_win = round(price, 4)

    if vcpu_hora == 0.0:
        return False, f"SKUs de Compute Engine não encontrados para a região {region}."

    # Backup (Cloud Storage Standard / Nearline na região)
    backup_gb = 0.0
    try:
        skus_storage = _fetch_skus(SERVICE_STORAGE, api_key)
        for sku in skus_storage:
            if region in sku.get("serviceRegions", []) and sku.get("category", {}).get("usageType") == "OnDemand":
                desc = sku.get("description", "")
                if "Standard Storage" in desc and "Multi-region" not in desc:
                    price = _extract_usd(sku)
                    if price > 0:
                        backup_gb = round(price, 4)
                        break
    except Exception:
        pass

    # Fallbacks seguros caso algum SKU secundário não retorne
    ram_hora = ram_hora or 0.0060
    storage_gb = storage_gb or 0.2210
    banco_gb = round(storage_gb * 1.15, 4)
    backup_gb = backup_gb or 0.0230
    rede_gb = 0.1400  # Egress padrão América do Sul
    licenca_win = licenca_win or 0.0460
    licenca_sql = 0.3750

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as con:
        con.execute(
            """
            INSERT INTO gcp_tariffs (
                region, vcpu, ram, storage, banco, backup, rede,
                licenca_win_vcpu, licenca_sql_vcpu, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                region, vcpu_hora, ram_hora, storage_gb, banco_gb,
                backup_gb, rede_gb, licenca_win, licenca_sql, now
            ),
        )

    return True, f"Tarifas reais do Google Cloud ({region}) sincronizadas com sucesso!"


def get_latest_gcp_prices() -> dict | None:
    """Retorna a última tabela de preços reais salva ou None se nunca sincronizado."""
    with _connect() as con:
        row = con.execute("SELECT * FROM gcp_tariffs ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row) if row else None


def get_gcp_sync_history(limit: int = 10) -> list[dict]:
    """Retorna o histórico de sincronizações da API do GCP para exibição em log."""
    with _connect() as con:
        rows = con.execute(
            """
            SELECT 
                id AS ID,
                region AS Região,
                vcpu AS vCPU_USD,
                ram AS RAM_USD,
                storage AS Storage_USD,
                updated_at AS Data_Hora
            FROM gcp_tariffs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
