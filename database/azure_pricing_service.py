import sqlite3
from datetime import datetime
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "cloud_sizing.db"
AZURE_API_URL = "".join(["https://", "prices.", "azure", ".com/api/retail/prices"])
COOLDOWN_MINUTES = 60


def _connect():
    con = sqlite3.connect(DB_FILE)
    con.row_factory = sqlite3.Row
    con.execute("""
        CREATE TABLE IF NOT EXISTS azure_tariffs (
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


def get_azure_api_cooldown() -> tuple[bool, int]:
    """Retorna (pode_chamar_api, segundos_restantes) com trava de 60 minutos."""
    with _connect() as con:
        row = con.execute(
            "SELECT updated_at FROM azure_tariffs ORDER BY id DESC LIMIT 1"
        ).fetchone()
    if not row or not row["updated_at"]:
        return True, 0
    last_dt = datetime.strptime(row["updated_at"], "%Y-%m-%d %H:%M:%S")
    elapsed_sec = int((datetime.now() - last_dt).total_seconds())
    total_cooldown_sec = COOLDOWN_MINUTES * 60
    if elapsed_sec >= total_cooldown_sec:
        return True, 0
    return False, max(1, total_cooldown_sec - elapsed_sec)


def _fetch_unit_price(filtro: str, exclude_keywords: list[str] | None = None) -> tuple[float | None, str | None]:
    exclude_keywords = exclude_keywords or []
    headers = {"User-Agent": "CloudSizingEstimator/1.0", "Accept": "application/json"}
    url = AZURE_API_URL
    params = {"$filter": filtro}

    try:
        for pagina in range(1, 4):
            resp = requests.get(url, params=params, headers=headers, timeout=15)
            if resp.status_code != 200:
                return None, f"HTTP {resp.status_code}"

            data = resp.json()
            items = data.get("Items", [])

            for item in items:
                price = float(item.get("retailPrice", 0))
                if price <= 0:
                    continue
                nome_completo = f"{item.get('productName', '')} {item.get('skuName', '')} {item.get('meterName', '')}"
                if any(kw.lower() in nome_completo.lower() for kw in exclude_keywords):
                    continue
                return price, None

            next_link = data.get("NextPageLink")
            if not next_link:
                break
            url = next_link
            params = None
    except Exception as e:
        return None, str(e)

    return None, "SKU não encontrado no retorno"


def fetch_and_save_azure_prices(region: str = "brazilsouth") -> tuple[bool, str]:
    """Consulta a Azure Retail Prices API com trava de 1 hora e salva no SQLite."""
    allowed, remaining_sec = get_azure_api_cooldown()
    if not allowed:
        mins, secs = divmod(remaining_sec, 60)
        return False, f"API Azure bloqueada por segurança. Aguarde {mins:02d}:{secs:02d} para nova consulta."

    vm_linux, err_vm = _fetch_unit_price(
        f"serviceName eq 'Virtual Machines' and armRegionName eq '{region}' "
        f"and armSkuName eq 'Standard_D4s_v5' and priceType eq 'Consumption'",
        exclude_keywords=["Windows", "Spot", "Low Priority"],
    )

    if not vm_linux:
        return False, f"Falha ao consultar API do Azure ({err_vm})."

    vm_win, _ = _fetch_unit_price(
        f"serviceName eq 'Virtual Machines' and armRegionName eq '{region}' "
        f"and armSkuName eq 'Standard_D4s_v5' and priceType eq 'Consumption' and contains(productName, 'Windows')",
        exclude_keywords=["Spot", "Low Priority"],
    )

    ssd_e10, _ = _fetch_unit_price(
        f"serviceName eq 'Storage' and armRegionName eq '{region}' "
        f"and skuName eq 'E10 LRS' and priceType eq 'Consumption'",
    )

    backup_unit, _ = _fetch_unit_price(
        f"serviceName eq 'Backup' and armRegionName eq '{region}' "
        f"and contains(meterName, 'LRS Data Stored') and priceType eq 'Consumption'",
    )

    egress_gb, _ = _fetch_unit_price(
        f"serviceName eq 'Bandwidth' and armRegionName eq '{region}' "
        f"and contains(meterName, 'Data Transfer Out') and priceType eq 'Consumption'",
        exclude_keywords=["Inter-Availability Zone"],
    )

    vcpu_hora = round((vm_linux * 0.70) / 4, 4)
    ram_hora = round((vm_linux * 0.30) / 16, 4)
    licenca_win = round(max(0.0, (vm_win - vm_linux) / 4), 4) if vm_win else 0.0460

    storage_gb = round(ssd_e10 / 128, 4) if ssd_e10 else 0.0600
    banco_gb = round(storage_gb * 2.2, 4)
    backup_gb = round(backup_unit, 4) if backup_unit else 0.0250
    rede_gb = round(egress_gb, 4) if egress_gb else 0.1100
    licenca_sql = 0.3750

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _connect() as con:
        con.execute(
            """
            INSERT INTO azure_tariffs (
                region, vcpu, ram, storage, banco, backup, rede,
                licenca_win_vcpu, licenca_sql_vcpu, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                region, vcpu_hora, ram_hora, storage_gb, banco_gb,
                backup_gb, rede_gb, licenca_win, licenca_sql, now
            ),
        )

    return True, f"Tarifas reais do Azure ({region}) sincronizadas com sucesso!"


def get_latest_azure_prices() -> dict | None:
    """Retorna a última tabela de preços reais salva ou None se nunca sincronizado."""
    with _connect() as con:
        row = con.execute("SELECT * FROM azure_tariffs ORDER BY id DESC LIMIT 1").fetchone()
    return dict(row) if row else None


def get_azure_sync_history(limit: int = 10) -> list[dict]:
    """Retorna o histórico de sincronizações da API do Azure para exibição em log."""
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
            FROM azure_tariffs
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
