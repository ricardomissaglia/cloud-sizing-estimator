import streamlit as st
import pandas as pd
import plotly.express as px
from modules.calculator import PRECOS_PADRAO, REGIMES_HORAS, calcular_custo
from modules.proposal import gerar_proposta_markdown
from database.exchange_service import (
    get_current_exchange,
    has_manual_rate_today,
    save_manual_rate,
    get_api_cooldown,
    fetch_and_save_api_rate,
    get_exchange_history,
)

st.set_page_config(
    page_title="Cloud Sizing & Cost Estimator",
    page_icon="☁️",
    layout="wide",
)

st.markdown(
    """
    <style>
        .block-container { padding-top: 3.2rem; padding-bottom: 2rem; }
        .cs-header {
            background: linear-gradient(135deg, #0F172A 0%, #142941 100%);
            border: 1px solid rgba(0, 212, 255, 0.30);
            border-radius: 18px;
            padding: 22px 28px;
            margin-bottom: 24px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 14px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
        }
        .cs-title { font-size: 26px; font-weight: 800; color: #00D4FF; letter-spacing: 0.4px; }
        .cs-sub { font-size: 13px; color: #94A3B8; font-weight: 600; text-transform: uppercase; letter-spacing: 0.8px; margin-top: 4px; }
        .cs-brand { font-size: 15px; font-weight: 700; color: #F8FAFC; background: rgba(5, 8, 22, 0.5); padding: 8px 16px; border-radius: 20px; border: 1px solid rgba(255,255,255,0.08); }
        .prov-card {
            background: linear-gradient(145deg, #0F172A, #162238);
            border: 1px solid rgba(0, 212, 255, 0.25);
            border-radius: 16px;
            padding: 22px;
            margin-bottom: 14px;
        }
        .prov-title { font-size: 18px; font-weight: 700; color: #9FDCFF; margin-bottom: 8px; }
        .prov-val { font-size: 32px; font-weight: 800; color: #FFFFFF; }
        .prov-sub { font-size: 14px; color: #94A3B8; margin-top: 6px; }
    </style>
    <div class="cs-header">
        <div>
            <div class="cs-title">☁️ CLOUD SIZING &amp; COST ESTIMATOR</div>
            <div class="cs-sub">🚀 Arquitetura Cloud • FinOps • Dimensionamento Técnico de Pré-Vendas</div>
        </div>
        <div class="cs-brand">
            Missaglia's ® <span style="color:#F06B7B;">❤</span> <span style="color:#E7BD65;">🔑</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

@st.fragment(run_every="1s")
def render_api_timer():
    pode_api, segs_restantes = get_api_cooldown()
    if pode_api:
        if st.button("🌐 Atualizar Cotação via AwesomeAPI", use_container_width=True, key="btn_awesome_api"):
            ok, msg = fetch_and_save_api_rate()
            if ok:
                st.success(msg)
                st.rerun(scope="app")
            else:
                st.error(msg)
    else:
        mins, segs = divmod(segs_restantes, 60)
        st.button(
            f"⏳ API bloqueada ({mins:02d}:{segs:02d})",
            disabled=True,
            use_container_width=True,
            key="btn_awesome_locked",
        )

st.sidebar.markdown("## 💱 Câmbio do Dia (USD → BRL)")
fx_info = get_current_exchange()
dolar = float(fx_info["rate"])

st.sidebar.metric("Cotação Ativa na Tabela", f"R$ {dolar:.4f}")
st.sidebar.caption(f"Origem: {fx_info['source']}\nAtualizado em: {fx_info['updated_at']}")

with st.sidebar.expander("📝 Informar Cotação Manual do Dia"):
    if has_manual_rate_today():
        st.info("✅ A cotação manual de hoje já está registrada na tabela.")
    else:
        novo_dolar = st.number_input("Valor do Dólar (R$)", min_value=0.01, value=dolar, step=0.01, format="%.4f")
        if st.button("💾 Gravar Cotação do Dia", use_container_width=True):
            ok, msg = save_manual_rate(novo_dolar)
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.warning(msg)

with st.sidebar:
    render_api_timer()

with st.sidebar.expander("📜 Histórico da Tabela de Câmbio"):
    hist = get_exchange_history(10)
    if hist:
        st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)

st.sidebar.divider()

st.sidebar.markdown("## ⚙️ Tarifas Unitárias (USD)")
precos = {}
nomes_tarifas = {
    "vcpu": "🖥️ vCPU / hora",
    "ram": "🧠 RAM GB / hora",
    "storage": "💾 Storage GB / mês",
    "banco": "🗄️ Banco GB / mês",
    "backup": "🛡️ Backup GB / mês",
    "rede": "🌐 Rede Egress GB / mês",
    "licenca_win_vcpu": "🪟 Licença Windows (vCPU/h)",
    "licenca_sql_vcpu": "📊 Licença SQL Server (vCPU/h)",
}

for provedor in PRECOS_PADRAO:
    icone_prov = "🔵" if "Google" in provedor else "🔷"
    with st.sidebar.expander(f"{icone_prov} Tarifas — {provedor}"):
        precos[provedor] = {}
        for recurso, valor in PRECOS_PADRAO[provedor].items():
            precos[provedor][recurso] = st.number_input(
                nomes_tarifas[recurso],
                min_value=0.0,
                value=valor,
                step=0.001,
                format="%.4f",
                key=f"{provedor}_{recurso}",
            )

with st.form("form_cloud"):
    st.markdown("### 🏢 1. Identificação & Governança do Projeto")
    c1, c2, c3 = st.columns(3)
    with c1:
        cliente = st.text_input("🏛️ Nome do Cliente *", placeholder="Ex: Banco XPTO")
        projeto = st.text_input("📁 Nome do Projeto *", placeholder="Ex: Migração ERP Cloud")
    with c2:
        ambiente = st.selectbox("🌱 Ambiente", ["Produção", "Homologação", "Desenvolvimento"])
        provedor_ref = st.selectbox("☁️ Provedor de Referência", ["Google Cloud", "Microsoft Azure"])
    with c3:
        regime_label = st.selectbox("⏱️ Regime de Funcionamento", list(REGIMES_HORAS.keys()))
        alta_disponibilidade = st.checkbox("🛡️ Alta Disponibilidade (Multi-AZ / Redundância 2x)", value=False)

    st.divider()
    st.markdown("### 🖥️ 2. Levantamento de Infraestrutura & Licenciamento")
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        usuarios = st.number_input("👥 Usuários Simultâneos", min_value=1, value=150)
    with col2:
        servidores = st.number_input("🖧 Qtd. Servidores Base", min_value=1, value=2)
    with col3:
        vcpu = st.number_input("⚙️ vCPU por Servidor", min_value=1, value=8)
    with col4:
        ram = st.number_input("🧠 RAM por Servidor (GB)", min_value=1, value=32)

    col_s1, col_s2, col_s3, col_s4 = st.columns(4)
    with col_s1:
        so = st.selectbox("💿 Sistema Operacional", ["Linux (Open Source)", "Windows Server"])
    with col_s2:
        sgbd = st.selectbox("🗄️ Banco de Dados (SGBD)", ["PostgreSQL / MySQL", "SQL Server (Licenciado)"])
    with col_s3:
        storage = st.number_input("💾 Storage Principal (GB)", min_value=1, value=2000)
    with col_s4:
        banco = st.number_input("📦 Tamanho do Banco (GB)", min_value=1, value=500)

    col_r1, col_r2, col_r3 = st.columns(3)
    with col_r1:
        backup = st.number_input("🔄 Backup & Retenção (GB)", min_value=1, value=1000)
    with col_r2:
        rede = st.number_input("🌐 Transferência de Saída (GB)", min_value=0, value=2000)
    with col_r3:
        crescimento = st.slider("📈 Crescimento Anual Esperado (%)", min_value=0, max_value=100, value=25, step=5)

    calcular = st.form_submit_button("✨ Calcular Dimensionamento & Gerar Comparativo", type="primary", use_container_width=True)

if calcular:
    if not cliente.strip() or not projeto.strip():
        st.error("⚠️ Informe o nome do cliente e o nome do projeto para gerar o dimensionamento.")
    else:
        fator_ha = 2 if alta_disponibilidade else 1
        total_vcpu = servidores * vcpu * fator_ha
        total_ram = servidores * ram * fator_ha
        horas_mes = REGIMES_HORAS[regime_label]

        recursos = {
            "vcpu": servidores * vcpu,
            "ram": servidores * ram,
            "storage": storage,
            "banco": banco,
            "backup": backup,
            "rede": rede,
            "horas_mes": horas_mes,
            "alta_disponibilidade": alta_disponibilidade,
            "so": so,
            "sgbd": sgbd,
        }

        taxa = crescimento / 100
        st.success(f"✅ Simulação concluída com sucesso para **{cliente}** — Projeto: **{projeto}** ({ambiente}) | Câmbio base: **R$ {dolar:.4f}**")

        st.markdown("### 📊 3. Resumo da Topologia Dimensionada")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("👥 Usuários Simultâneos", f"{usuarios:,}".replace(",", "."))
        m2.metric("⚙️ vCPUs Totais", f"{total_vcpu} vCPUs")
        m3.metric("🧠 Memória RAM Total", f"{total_ram} GB")
        m4.metric("💾 Storage + Banco + Backup", f"{(storage * fator_ha) + (banco * fator_ha) + backup:,} GB".replace(",", "."))

        resultados = {nome: calcular_custo(recursos, precos[nome]) for nome in PRECOS_PADRAO}

        st.divider()
        st.markdown("### 💳 4. Estimativa Mensal por Provedor")
        c_gcp, c_az = st.columns(2)
        for col_box, prov, icone, cor_borda in [
            (c_gcp, "Google Cloud", "🔵", "#00D4FF"),
            (c_az, "Microsoft Azure", "🔷", "#6C63FF"),
        ]:
            mensal_usd = resultados[prov]["Total mensal"]
            mensal_brl = mensal_usd * dolar
            anual_brl = mensal_brl * 12
            with col_box:
                st.markdown(
                    f"""
                    <div class="prov-card" style="border-top: 4px solid {cor_borda};">
                        <div class="prov-title">{icone} {prov}</div>
                        <div class="prov-val">R$ {mensal_brl:,.2f} <span style="font-size:15px; color:#94A3B8; font-weight:400;">/ mês</span></div>
                        <div class="prov-sub">💵 US$ {mensal_usd:,.2f} / mês &nbsp;•&nbsp; 📅 R$ {anual_brl:,.2f} / ano (Ano 1)</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

