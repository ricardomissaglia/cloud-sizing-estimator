import streamlit as st
import pandas as pd
import plotly.express as px
from modules.calculator import PRECOS_PADRAO, REGIMES_HORAS, calcular_custo
from modules.proposal import gerar_proposta_markdown
from modules.ai_advisor import gerar_parecer_arquiteto_ia
from modules.pdf_generator import gerar_proposta_pdf_bytes
from database.exchange_service import (
    get_current_exchange,
    has_manual_rate_today,
    save_manual_rate,
    get_api_cooldown,
    fetch_and_save_api_rate,
    get_exchange_history,
)
from database.azure_pricing_service import (
    get_azure_api_cooldown,
    fetch_and_save_azure_prices,
    get_latest_azure_prices,
    get_azure_sync_history,
)
from database.gcp_pricing_service import (
    get_gcp_api_cooldown,
    fetch_and_save_gcp_prices,
    get_latest_gcp_prices,
    get_gcp_sync_history,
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

@st.fragment(run_every="1s")
def render_api_button():
    pode_api, segs_restantes = get_api_cooldown()
    if pode_api:
        if st.button("🌐 Atualizar Cotação via AwesomeAPI", use_container_width=True):
            ok, msg = fetch_and_save_api_rate()
            if ok:
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)
    else:
        mins, secs = divmod(segs_restantes, 60)
        st.button(
            f"⏳ API bloqueada ({mins:02d}:{secs:02d} restantes)",
            disabled=True,
            use_container_width=True,
        )

with st.sidebar:
    render_api_button()

with st.sidebar.expander("📜 Histórico da Tabela de Câmbio"):
    hist = get_exchange_history(10)
    if hist:
        st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)

st.sidebar.divider()
st.sidebar.markdown("## ⚙️ Tarifas Unitárias (USD)")

regiao_azure = st.sidebar.selectbox(
    "🌎 Região Azure (API Oficial)",
    options=["brazilsouth", "eastus", "eastus2"],
    format_func=lambda r: {
        "brazilsouth": "🇧🇷 Brazil South (São Paulo)",
        "eastus": "🇺🇸 East US (Virgínia)",
        "eastus2": "🇺🇸 East US 2 (Virgínia)",
    }[r],
    key="regiao_azure_select",
)

@st.fragment(run_every="1s")
def render_azure_button():
    pode_azure, segs_azure = get_azure_api_cooldown()
    if pode_azure:
        if st.button("🔄 Sincronizar Preços Reais Azure", use_container_width=True):
            with st.spinner("Consultando Azure Retail Prices API..."):
                ok, msg = fetch_and_save_azure_prices(regiao_azure)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
    else:
        mins, secs = divmod(segs_azure, 60)
        st.button(
            f"⏳ API Azure bloqueada ({mins:02d}:{secs:02d} restantes)",
            disabled=True,
            use_container_width=True,
        )

with st.sidebar:
    render_azure_button()

azure_db = get_latest_azure_prices()
if azure_db:
    st.sidebar.caption(f"✅ Azure ativo ({azure_db['region']}) • {azure_db['updated_at']}")

with st.sidebar.expander("📋 Log de Sincronização Azure"):
    hist_az = get_azure_sync_history(10)
    if hist_az:
        st.dataframe(pd.DataFrame(hist_az), use_container_width=True, hide_index=True)
    else:
        st.caption("Nenhuma sincronização registrada ainda.")

st.sidebar.divider()
regiao_gcp = st.sidebar.selectbox(
    "🌎 Região Google Cloud (API Oficial)",
    options=["southamerica-east1", "us-central1", "us-east1"],
    format_func=lambda r: {
        "southamerica-east1": "🇧🇷 South America East 1 (São Paulo)",
        "us-central1": "🇺🇸 US Central 1 (Iowa)",
        "us-east1": "🇺🇸 US East 1 (Carolina do Sul)",
    }[r],
    key="regiao_gcp_select",
)

@st.fragment(run_every="1s")
def render_gcp_button():
    pode_gcp, segs_gcp = get_gcp_api_cooldown()
    if pode_gcp:
        if st.button("🔄 Sincronizar Preços Reais GCP", use_container_width=True):
            with st.spinner("Consultando Google Cloud Billing API..."):
                ok, msg = fetch_and_save_gcp_prices(regiao_gcp)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
    else:
        mins, secs = divmod(segs_gcp, 60)
        st.button(
            f"⏳ API GCP bloqueada ({mins:02d}:{secs:02d} restantes)",
            disabled=True,
            use_container_width=True,
        )

with st.sidebar:
    render_gcp_button()

gcp_db = get_latest_gcp_prices()
if gcp_db:
    st.sidebar.caption(f"✅ GCP ativo ({gcp_db['region']}) • {gcp_db['updated_at']}")

with st.sidebar.expander("📋 Log de Sincronização GCP"):
    hist_gcp = get_gcp_sync_history(10)
    if hist_gcp:
        st.dataframe(pd.DataFrame(hist_gcp), use_container_width=True, hide_index=True)
    else:
        st.caption("Nenhuma sincronização registrada ainda.")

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
        for recurso, valor_padrao in PRECOS_PADRAO[provedor].items():
            if provedor == "Microsoft Azure" and azure_db and recurso in azure_db:
                valor_inicial = float(azure_db[recurso])
            elif provedor == "Google Cloud" and gcp_db and recurso in gcp_db:
                valor_inicial = float(gcp_db[recurso])
            else:
                valor_inicial = valor_padrao

            id_sync = (azure_db["id"] if azure_db else 0) if provedor == "Microsoft Azure" else (gcp_db["id"] if gcp_db else 0)
            precos[provedor][recurso] = st.number_input(
                nomes_tarifas[recurso],
                min_value=0.0,
                value=valor_inicial,
                step=0.001,
                format="%.4f",
                key=f"{provedor}_{recurso}_{id_sync}",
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

        tab_comp, tab_det, tab_ia, tab_prop = st.tabs([
            "📈 Projeção Financeira (36 Meses)",
            "🧩 Composição por Componente",
            "🤖 Parecer Arquiteto IA",
            "📄 Proposta Executiva & Exportação",
        ])

        dados_comp = []
        for nome, res in resultados.items():
            mensal = res["Total mensal"]
            ano1 = mensal * 12
            ano2 = ano1 * (1 + taxa)
            ano3 = ano1 * ((1 + taxa) ** 2)
            dados_comp.append({
                "Provedor": nome,
                "Mensal (USD)": mensal,
                "Mensal (BRL)": mensal * dolar,
                "12 Meses (BRL)": ano1 * dolar,
                "24 Meses (BRL)": (ano1 + ano2) * dolar,
                "36 Meses (BRL)": (ano1 + ano2 + ano3) * dolar,
            })
        df_comp = pd.DataFrame(dados_comp)

        with tab_comp:
            st.dataframe(
                df_comp.style.format({
                    "Mensal (USD)": "US$ {:,.2f}",
                    "Mensal (BRL)": "R$ {:,.2f}",
                    "12 Meses (BRL)": "R$ {:,.2f}",
                    "24 Meses (BRL)": "R$ {:,.2f}",
                    "36 Meses (BRL)": "R$ {:,.2f}",
                }),
                use_container_width=True,
                hide_index=True,
            )

            dados_proj = []
            for nome, res in resultados.items():
                mensal = res["Total mensal"]
                acumulado = 0.0
                for ano in range(1, 4):
                    acumulado += mensal * ((1 + taxa) ** (ano - 1)) * 12
                    dados_proj.append({
                        "Período": f"{ano * 12} meses",
                        "Provedor": nome,
                        "Custo Acumulado (BRL)": acumulado * dolar,
                    })
            fig_line = px.line(
                pd.DataFrame(dados_proj),
                x="Período",
                y="Custo Acumulado (BRL)",
                color="Provedor",
                markers=True,
                title="Curva de Investimento Acumulado (12, 24 e 36 Meses)",
                color_discrete_sequence=["#00D4FF", "#6C63FF"],
            )
            fig_line.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
            st.plotly_chart(fig_line, use_container_width=True)

        with tab_det:
            detalhes = []
            for nome, res in resultados.items():
                for comp, val in res.items():
                    if comp != "Total mensal":
                        detalhes.append({"Provedor": nome, "Componente": comp, "Mensal (BRL)": val * dolar})
            df_det = pd.DataFrame(detalhes)

            fig_bar = px.bar(
                df_det,
                x="Componente",
                y="Mensal (BRL)",
                color="Provedor",
                barmode="group",
                title="Comparativo Mensal por Camada de Infraestrutura (R$)",
                color_discrete_sequence=["#00D4FF", "#6C63FF"],
            )
            fig_bar.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font_color="#F8FAFC")
            st.plotly_chart(fig_bar, use_container_width=True)

            st.dataframe(
                df_det.style.format({"Mensal (BRL)": "R$ {:,.2f}"}),
                use_container_width=True,
                hide_index=True,
            )

        with tab_ia:
            st.markdown("### 🤖 Parecer Técnico de Arquitetura Cloud & FinOps")
            st.caption("Análise gerada automaticamente por Inteligência Artificial (Google Gemini) com base na topologia e custos simulados.")

            dados_proj_ia = {
                "cliente": cliente,
                "projeto": projeto,
                "ambiente": ambiente,
                "provedor": provedor_ref,
                "regime_label": regime_label,
                "usuarios": usuarios,
                "servidores": servidores,
                "crescimento": crescimento,
            }

            with st.spinner("Consultando Arquiteto Cloud IA..."):
                ok_ia, parecer_ia = gerar_parecer_arquiteto_ia(dados_proj_ia, recursos, resultados, dolar)

            if ok_ia:
                st.markdown(parecer_ia)
                st.session_state["ultimo_parecer_ia"] = parecer_ia
            else:
                st.warning(parecer_ia)
                st.session_state["ultimo_parecer_ia"] = ""

        with tab_prop:
            dados_proj_dict = {
                "cliente": cliente,
                "projeto": projeto,
                "ambiente": ambiente,
                "provedor": provedor_ref,
                "regime_label": regime_label,
                "usuarios": usuarios,
                "servidores": servidores,
                "crescimento": crescimento,
            }

            proposta_md = gerar_proposta_markdown(dados_proj_dict, recursos, resultados, dolar)

            info_azure_relatorio = (
                f"API Oficial Microsoft Azure (Região: {azure_db['region']} • Sincronizado em: {azure_db['updated_at']})"
                if azure_db
                else "Tabela de Referência Padrão (Offline)"
            )

            info_gcp_relatorio = (
                f"API Oficial Google Cloud (Região: {gcp_db['region']} • Sincronizado em: {gcp_db['updated_at']})"
                if gcp_db
                else "Tabela de Referência Padrão (Offline)"
            )

            if st.session_state.get("ultimo_parecer_ia"):
                proposta_md += (
                    "\n---\n\n"
                    "### 🤖 Parecer Técnico de Arquitetura & FinOps (IA)\n"
                    + st.session_state["ultimo_parecer_ia"]
                )

            bloco_auditoria = (
                "\n---\n\n"
                "### 🔍 Premissas de Precificação & Rastreabilidade (FinOps)\n"
                f"* **Taxa de Câmbio Aplicada:** R$ {dolar:.4f} *(Origem: {fx_info['source']} | Atualizado em: {fx_info['updated_at']})*\n"
                f"* **Base Tarifária Microsoft Azure:** {info_azure_relatorio}\n"
                f"* **Base Tarifária Google Cloud:** {info_gcp_relatorio}\n"
                "* **Validade Estimada das Tarifas:** Sujeita à variação cambial e reajustes públicos dos provedores Cloud.\n"
            )
            proposta_md += bloco_auditoria

            csv_bytes = df_comp.to_csv(index=False, sep=";").encode("utf-8-sig")
            pdf_bytes = gerar_proposta_pdf_bytes(
                dados_proj_dict,
                recursos,
                df_comp,
                dolar,
                parecer_ia=st.session_state.get("ultimo_parecer_ia", ""),
                info_azure=info_azure_relatorio,
                info_gcp=info_gcp_relatorio,
            )

            b1, b2, b3 = st.columns(3)
            with b1:
                st.download_button(
                    "📥 Planilha Comparativa (CSV)",
                    data=csv_bytes,
                    file_name=f"sizing_{projeto.lower().replace(' ', '_')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            with b2:
                st.download_button(
                    "📄 Proposta Executiva (MD)",
                    data=proposta_md.encode("utf-8"),
                    file_name=f"proposta_{projeto.lower().replace(' ', '_')}.md",
                    mime="text/markdown",
                    use_container_width=True,
                )
            with b3:
                st.download_button(
                    "📕 Proposta Executiva (PDF)",
                    data=pdf_bytes,
                    file_name=f"proposta_{projeto.lower().replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

            with st.expander("👁️ Pré-visualizar Proposta Executiva", expanded=True):
                st.markdown(proposta_md)
else:
    st.info("💡 Preencha os parâmetros de pré-vendas acima e clique em **Calcular Dimensionamento & Gerar Comparativo**.")

