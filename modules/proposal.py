from datetime import datetime

def gerar_proposta_markdown(dados_projeto: dict, recursos: dict, resultados: dict, dolar: float) -> str:
    data_atual = datetime.now().strftime("%d/%m/%Y")
    gcp_brl = resultados["Google Cloud"]["Total mensal"] * dolar
    azure_brl = resultados["Microsoft Azure"]["Total mensal"] * dolar
    ha_texto = "Ativada (Multi-AZ / Redundância)" if recursos["alta_disponibilidade"] else "Instância Única (Single-AZ)"

    return f"""# Proposta Preliminar de Arquitetura & Dimensionamento Cloud
**Data:** {data_atual} | **Elaborado por:** Ricardo Missaglia • Transformação Digital

---

## 1. Identificação do Projeto
* **Cliente:** {dados_projeto['cliente']}
* **Projeto:** {dados_projeto['projeto']}
* **Ambiente:** {dados_projeto['ambiente']}
* **Provedor de Referência:** {dados_projeto['provedor']}
* **Regime de Operação:** {dados_projeto['regime_label']}

---

## 2. Topologia & Capacidade Dimensionada
* **Usuários Simultâneos:** {dados_projeto['usuarios']}
* **Alta Disponibilidade:** {ha_texto}
* **Compute Total:** {recursos['vcpu']} vCPUs | {recursos['ram']} GB RAM ({dados_projeto['servidores']} servidor(es) base)
* **Sistema Operacional & Banco:** {recursos['so']} | {recursos['sgbd']}
* **Armazenamento:** {recursos['storage']} GB (Storage) + {recursos['banco']} GB (Banco) + {recursos['backup']} GB (Backup)
* **Tráfego de Rede (Egress):** {recursos['rede']} GB/mês
* **Crescimento Anual Projetado:** {dados_projeto['crescimento']}% ao ano

---

## 3. Estimativa Financeira Mensal (Cotação: R$ {dolar:.2f})
* **Google Cloud Platform (GCP):** R$ {gcp_brl:,.2f} / mês (US$ {resultados['Google Cloud']['Total mensal']:,.2f})
* **Microsoft Azure:** R$ {azure_brl:,.2f} / mês (US$ {resultados['Microsoft Azure']['Total mensal']:,.2f})

---

> **Nota de Governança:** Valores estimados com base em tarifas de referência para estudo de viabilidade e pré-vendas. Impostos locais, suporte corporativo e descontos de reserva (1 a 3 anos) devem ser validados na proposta comercial definitiva.
"""
