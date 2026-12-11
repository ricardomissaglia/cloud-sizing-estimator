import os
import streamlit as st
from google import genai

def _get_gemini_key() -> str:
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return key
    except Exception:
        pass
    return os.getenv("GEMINI_API_KEY", "")

def gerar_parecer_arquiteto_ia(dados_projeto: dict, recursos: dict, resultados: dict, dolar: float) -> tuple[bool, str]:
    """Gera uma análise técnica de Arquitetura Cloud e FinOps usando o Google Gemini."""
    api_key = _get_gemini_key()
    if not api_key or api_key == "cole_sua_chave_gemini_aqui":
        return False, "Chave GEMINI_API_KEY não configurada no arquivo secrets.toml."

    fator_ha = 2 if recursos["alta_disponibilidade"] else 1
    total_vcpu = recursos["vcpu"] * fator_ha
    total_ram = recursos["ram"] * fator_ha

    gcp_brl = resultados["Google Cloud"]["Total mensal"] * dolar
    azure_brl = resultados["Microsoft Azure"]["Total mensal"] * dolar

    prompt = f"""
    Atue como um Arquiteto Sênior de Cloud e Especialista FinOps com 25 anos de experiência.
    Analise o cenário de pré-vendas abaixo e escreva um parecer executivo direto, técnico e persuasivo em Português (Brasil) para apoiar a proposta comercial.

    DADOS DO PROJETO:
    - Cliente: {dados_projeto['cliente']} | Projeto: {dados_projeto['projeto']}
    - Ambiente: {dados_projeto['ambiente']} | Provedor Preferencial: {dados_projeto['provedor']}
    - Regime de Operação: {dados_projeto['regime_label']} ({recursos['horas_mes']}h/mês)
    - Alta Disponibilidade (Multi-AZ 2x): {'Sim' if recursos['alta_disponibilidade'] else 'Não'}
    - Usuários Simultâneos: {dados_projeto['usuarios']}
    - Topologia Total: {dados_projeto['servidores'] * fator_ha} servidores, {total_vcpu} vCPUs, {total_ram} GB RAM
    - Sistema Operacional: {recursos['so']} | Banco de Dados: {recursos['sgbd']}
    - Armazenamento: {recursos['storage'] * fator_ha} GB Storage + {recursos['banco'] * fator_ha} GB Banco + {recursos['backup']} GB Backup
    - Rede Egress: {recursos['rede']} GB/mês | Crescimento Anual: {dados_projeto['crescimento']}%
    - Investimento Mensal Estimado (Câmbio R$ {dolar:.4f}): Google Cloud = R$ {gcp_brl:,.2f} | Microsoft Azure = R$ {azure_brl:,.2f}

    ESTRUTURE SUA RESPOSTA EM 3 TÓPICOS CURTOS E OBJETIVOS (use bullet points):
    1. **Diagnóstico de Dimensionamento (Capacity Planning):** Avalie se vCPU, RAM e armazenamento estão adequados para {dados_projeto['usuarios']} usuários simultâneos ou se há risco de gargalo/ociosidade.
    2. **Oportunidades de Otimização FinOps:** Indique até 3 ações práticas para reduzir custos (ex: instâncias reservadas/CUDs, licenciamento BYOL, ajuste de regime de horas ou tiers de storage).
    3. **Recomendações de Arquitetura & Governança:** Aponte cuidados críticos de resiliência, backup ou segurança para este ambiente ({dados_projeto['ambiente']}).
    """

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
        )
        return True, response.text
    except Exception as e:
        return False, f"Não foi possível gerar a análise de IA no momento: {e}"
