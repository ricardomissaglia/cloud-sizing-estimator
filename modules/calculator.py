PRECOS_PADRAO = {
    "Google Cloud": {
        "vcpu": 0.035,
        "ram": 0.0045,
        "storage": 0.10,
        "banco": 0.12,
        "backup": 0.025,
        "rede": 0.09,
        "licenca_win_vcpu": 0.046,
        "licenca_sql_vcpu": 0.150,
    },
    "Microsoft Azure": {
        "vcpu": 0.040,
        "ram": 0.0050,
        "storage": 0.11,
        "banco": 0.13,
        "backup": 0.030,
        "rede": 0.087,
        "licenca_win_vcpu": 0.042,
        "licenca_sql_vcpu": 0.145,
    },
}

REGIMES_HORAS = {
    "24x7 (730h/mês - Produção Crítica)": 730,
    "12x5 (260h/mês - Horário Comercial)": 260,
    "8x5 (176h/mês - Dev / Homologação)": 176,
}

def calcular_custo(recursos: dict, precos: dict) -> dict:
    fator_ha = 2.0 if recursos.get("alta_disponibilidade") else 1.0
    horas = recursos["horas_mes"]
    vcpu_total = recursos["vcpu"] * fator_ha
    ram_total = recursos["ram"] * fator_ha

    processamento = vcpu_total * precos["vcpu"] * horas
    memoria = ram_total * precos["ram"] * horas
    armazenamento = recursos["storage"] * precos["storage"] * fator_ha
    banco = recursos["banco"] * precos["banco"] * fator_ha
    backup = recursos["backup"] * precos["backup"]
    rede = recursos["rede"] * precos["rede"]

    licencas = 0.0
    if recursos.get("so") == "Windows Server":
        licencas += vcpu_total * precos["licenca_win_vcpu"] * horas
    if recursos.get("sgbd") == "SQL Server (Licenciado)":
        licencas += vcpu_total * precos["licenca_sql_vcpu"] * horas

    total = processamento + memoria + armazenamento + banco + backup + rede + licencas

    return {
        "Processamento (Compute)": processamento,
        "Memória RAM": memoria,
        "Storage Principal": armazenamento,
        "Banco de Dados": banco,
        "Backup & Retenção": backup,
        "Rede (Egress)": rede,
        "Licenciamento (SO / SGBD)": licencas,
        "Total mensal": total,
    }
