import re
from datetime import datetime
from pathlib import Path
from fpdf import FPDF

ROOT_DIR = Path(__file__).resolve().parent.parent
BANNER_IMG = ROOT_DIR / "cloudsizing.png"

def _limpar_texto(texto: str) -> str:
    """Remove emojis e formatação Markdown pesada para renderização limpa no PDF."""
    texto = re.sub(r"\*\*(.*?)\*\*", r"\1", texto)
    texto = re.sub(r"###+\s*", "", texto)
    texto = texto.replace("`", "")
    return texto.encode("latin-1", "ignore").decode("latin-1").strip()

class PropostaPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return

        # Faixa superior azul escuro executivo limpa (sem box/selo lateral)
        self.set_fill_color(15, 23, 42)
        self.rect(0, 0, 210, 24, "F")

        # Linha de acento ciano na base do cabeçalho
        self.set_fill_color(0, 212, 255)
        self.rect(0, 24, 210, 0.8, "F")

        self.set_font("Helvetica", "B", 13)
        self.set_text_color(0, 212, 255)
        self.set_xy(10, 5.5)
        self.cell(140, 6, "CLOUD SIZING & COST ESTIMATOR", ln=True)

        self.set_font("Helvetica", "", 8.5)
        self.set_text_color(200, 215, 230)
        self.set_x(10)
        self.cell(140, 5, "Proposta Executiva de Arquitetura Cloud & FinOps", ln=True)

        # Assinatura discreta alinhada à direita (sem box, coração ou chave)
        self.set_xy(150, 9)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(248, 250, 252)
        self.cell(50, 6, "Missaglia's \xae", align="R")

        self.set_xy(10, 30)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-14)
        self.set_draw_color(226, 232, 240)
        self.line(10, self.get_y(), 200, self.get_y())
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(100, 116, 139)
        data_hoje = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(
            145, 9,
            f"Gerado em {data_hoje}  |  Ricardo Missaglia - Transformacao Digital & Governanca de TI",
            align="L",
        )
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(20, 41, 65)
        self.cell(45, 9, f"Pagina {self.page_no()} de {{nb}}", align="R")

def _desenhar_campo_card(pdf: FPDF, x: float, y: float, w: float, rotulo: str, valor: str):
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", 7.2)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(w, 3.8, rotulo.upper(), ln=True)
    pdf.set_x(x)
    pdf.set_font("Helvetica", "B", 9.2)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(w, 4.8, valor, ln=True)

def gerar_proposta_pdf_bytes(
    dados_projeto: dict,
    recursos: dict,
    df_comp,
    dolar: float,
    parecer_ia: str = "",
    info_azure: str = "",
    info_gcp: str = "",
) -> bytes:
    pdf = PropostaPDF()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=16)

    # =========================================================================
    # PÁGINA 1: CAPA EXECUTIVA SEM QUEBRA DE PÁGINA
    # =========================================================================
    pdf.add_page()
    pdf.set_auto_page_break(auto=False)

    pdf.set_fill_color(10, 16, 32)
    pdf.rect(0, 0, 210, 297, "F")

    pdf.set_fill_color(0, 212, 255)
    pdf.rect(0, 0, 210, 3.5, "F")

    # Tag superior + Missaglia's ® limpo à direita (conforme 2ª instrução)
    pdf.set_xy(15, 16)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(0, 212, 255)
    pdf.cell(125, 6, "ESTUDO TECNICO & FINANCEIRO DE ARQUITETURA MULTI-CLOUD", ln=False)

    pdf.set_xy(145, 15.5)
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(248, 250, 252)
    pdf.cell(50, 7, "Missaglia's \xae", align="R")

    # Título Principal da Capa
    pdf.set_xy(15, 26)
    pdf.set_font("Helvetica", "B", 25)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(180, 11, "Proposta Executiva de", ln=True)
    pdf.set_x(15)
    pdf.set_text_color(0, 212, 255)
    pdf.cell(180, 11, "Arquitetura Cloud & FinOps", ln=True)

    pdf.set_xy(15, 51)
    pdf.set_font("Helvetica", "", 10.5)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(180, 6, "Dimensionamento de Infraestrutura, Projecao TCO (36 Meses) e Analise Especializada", ln=True)

    # Inserção da Imagem cloudsizing.png no centro da Capa
    if BANNER_IMG.exists():
        pdf.set_draw_color(0, 212, 255)
        pdf.set_line_width(0.4)
        pdf.rect(14.5, 64.5, 181, 113, "D")
        pdf.image(str(BANNER_IMG), x=15, y=65, w=180, h=112)
        pdf.set_line_width(0.2)

    # Box Executivo do Cliente na base da Capa
    y_box = 190
    pdf.set_fill_color(18, 28, 52)
    pdf.set_draw_color(30, 58, 95)
    pdf.rect(15, y_box, 180, 56, "FD")
    pdf.set_fill_color(0, 212, 255)
    pdf.rect(15, y_box, 3.5, 56, "F")

    pdf.set_xy(24, y_box + 7)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(0, 212, 255)
    pdf.cell(85, 5, "PREPARADO EXCLUSIVAMENTE PARA:", ln=False)
    pdf.set_xy(115, y_box + 7)
    pdf.cell(75, 5, "AMBIENTE & PROVEDOR DE REFERENCIA:", ln=True)

    pdf.set_xy(24, y_box + 13)
    pdf.set_font("Helvetica", "B", 15)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(85, 8, _limpar_texto(dados_projeto["cliente"]), ln=False)

    pdf.set_xy(115, y_box + 13)
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(226, 232, 240)
    pdf.cell(75, 8, f"{_limpar_texto(dados_projeto['ambiente'])}  |  {_limpar_texto(dados_projeto['provedor'])}", ln=True)

    pdf.set_draw_color(30, 48, 80)
    pdf.line(24, y_box + 26, 188, y_box + 26)

    pdf.set_xy(24, y_box + 30)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(85, 5, "PROJETO / INICIATIVA:", ln=False)
    pdf.set_xy(115, y_box + 30)
    pdf.cell(75, 5, "DATA DE EMISSAO & CAMBIO BASE:", ln=True)

    pdf.set_xy(24, y_box + 36)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(248, 250, 252)
    pdf.cell(85, 7, _limpar_texto(dados_projeto["projeto"]), ln=False)

    pdf.set_xy(115, y_box + 36)
    pdf.set_font("Helvetica", "", 11)
    pdf.set_text_color(203, 213, 225)
    pdf.cell(75, 7, f"{datetime.now().strftime('%d/%m/%Y')}  |  US$ 1 = R$ {dolar:.4f}", ln=True)

    pdf.set_xy(15, 274)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(180, 6, "Ricardo Missaglia  |  Arquitetura Cloud, Transformacao Digital & Governanca de TI", align="C")

    # =========================================================================
    # PÁGINA 2: ÍNDICE EXECUTIVO E TOPOLOGIA
    # =========================================================================
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()

    y_idx = pdf.get_y()
    pdf.set_fill_color(241, 245, 249)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(10, y_idx, 190, 25, "FD")
    pdf.set_fill_color(20, 41, 65)
    pdf.rect(10, y_idx, 3, 25, "F")

    pdf.set_xy(16, y_idx + 2.5)
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(180, 4.5, "SUMARIO EXECUTIVO DO DOCUMENTO", ln=True)

    pdf.set_font("Helvetica", "", 8.2)
    pdf.set_text_color(51, 65, 85)
    pdf.set_x(16)
    pdf.cell(92, 4.5, "01. Identificacao & Topologia Dimensionada ............. Pag. 2", ln=False)
    pdf.cell(92, 4.5, "03. Parecer Tecnico de Arquitetura & FinOps (IA) ... Pag. 2", ln=True)
    pdf.set_x(16)
    pdf.cell(92, 4.5, "02. Comparativo Financeiro & TCO (36 Meses) ........ Pag. 2", ln=False)
    pdf.cell(92, 4.5, "04. Premissas & Rastreabilidade de Tarifas .......... Pag. 3", ln=True)

    pdf.set_y(y_idx + 30)

    # 1. Card Executivo de Identificação & Topologia
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(0, 6.5, "01. IDENTIFICACAO & TOPOLOGIA DO PROJETO", ln=True)
    pdf.set_draw_color(0, 212, 255)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(2.5)

    y_card = pdf.get_y()
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(10, y_card, 190, 52, "FD")
    pdf.set_fill_color(0, 212, 255)
    pdf.rect(10, y_card, 2.5, 52, "F")

    fator_ha = 2 if recursos["alta_disponibilidade"] else 1
    ha_texto = "Sim (Multi-AZ / Redundancia 2x)" if recursos["alta_disponibilidade"] else "Nao (Single-AZ)"
    topologia_txt = f"{dados_projeto['servidores'] * fator_ha} Servidores  |  {recursos['vcpu'] * fator_ha} vCPUs  |  {recursos['ram'] * fator_ha} GB RAM  |  {dados_projeto['usuarios']:,} Usuarios".replace(",", ".")
    storage_txt = f"{recursos['storage'] * fator_ha:,} GB Storage  |  {recursos['banco'] * fator_ha:,} GB Banco  |  {recursos['backup']:,} GB Backup  |  {recursos['rede']:,} GB/mes Rede".replace(",", ".")

    _desenhar_campo_card(pdf, 16, y_card + 2.5, 90, "Cliente", _limpar_texto(dados_projeto["cliente"]))
    _desenhar_campo_card(pdf, 110, y_card + 2.5, 85, "Projeto", _limpar_texto(dados_projeto["projeto"]))
    _desenhar_campo_card(pdf, 16, y_card + 12.5, 58, "Ambiente", _limpar_texto(dados_projeto["ambiente"]))
    _desenhar_campo_card(pdf, 76, y_card + 12.5, 60, "Provedor Referencia", _limpar_texto(dados_projeto["provedor"]))
    _desenhar_campo_card(pdf, 138, y_card + 12.5, 58, "Alta Disponibilidade", ha_texto)
    _desenhar_campo_card(pdf, 16, y_card + 22.5, 90, "Sistema Operacional & SGBD", f"{_limpar_texto(recursos['so'])}  |  {_limpar_texto(recursos['sgbd'])}")
    _desenhar_campo_card(pdf, 110, y_card + 22.5, 85, "Regime de Operacao", _limpar_texto(dados_projeto["regime_label"]))
    _desenhar_campo_card(pdf, 16, y_card + 32.5, 180, "Capacidade Computacional", topologia_txt)
    _desenhar_campo_card(pdf, 16, y_card + 42, 180, "Armazenamento & Rede", storage_txt)

    pdf.set_y(y_card + 57)

    # 2. Tabela Comparativa Financeira + KPIs
    pdf.set_font("Helvetica", "B", 11.5)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(0, 6.5, f"02. COMPARATIVO FINANCEIRO MULTI-CLOUD (Cambio Base: R$ {dolar:.4f})", ln=True)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    y_kpi = pdf.get_y()
    for idx, (_, row) in enumerate(df_comp.iterrows()):
        x_kpi = 10 + (idx * 97)
        cor_borda = (0, 212, 255) if "Google" in str(row["Provedor"]) else (108, 99, 255)
        pdf.set_fill_color(15, 23, 42)
        pdf.rect(x_kpi, y_kpi, 93, 18, "F")
        pdf.set_fill_color(*cor_borda)
        pdf.rect(x_kpi, y_kpi, 2.5, 18, "F")

        pdf.set_xy(x_kpi + 6, y_kpi + 2.5)
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.set_text_color(159, 220, 255)
        pdf.cell(84, 4.5, _limpar_texto(str(row["Provedor"])).upper(), ln=True)

        pdf.set_xy(x_kpi + 6, y_kpi + 8)
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(84, 6.5, f"R$ {row['Mensal (BRL)']:,.2f} / mes  (US$ {row['Mensal (USD)']:,.2f})", ln=True)

    pdf.set_y(y_kpi + 22)

    col_widths = [42, 28, 30, 30, 30, 30]
    headers = ["Provedor", "Mensal (USD)", "Mensal (BRL)", "12 Meses", "24 Meses", "36 Meses"]

    pdf.set_font("Helvetica", "B", 8.8)
    pdf.set_fill_color(20, 41, 65)
    pdf.set_text_color(255, 255, 255)
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7.5, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(30, 35, 45)
    for idx, (_, row) in enumerate(df_comp.iterrows()):
        pdf.set_fill_color(241, 245, 249) if idx % 2 == 1 else pdf.set_fill_color(255, 255, 255)
        vals = [
            _limpar_texto(str(row["Provedor"])),
            f"US$ {row['Mensal (USD)']:,.2f}",
            f"R$ {row['Mensal (BRL)']:,.2f}",
            f"R$ {row['12 Meses (BRL)']:,.2f}",
            f"R$ {row['24 Meses (BRL)']:,.2f}",
            f"R$ {row['36 Meses (BRL)']:,.2f}",
        ]
        for i, (w, v) in enumerate(zip(col_widths, vals)):
            pdf.cell(w, 7, v, border=1, align="L" if i == 0 else "R", fill=True)
        pdf.ln()
    pdf.ln(5)

    # 3. Parecer Técnico da Inteligência Artificial (Com Destaque Visual de Riscos vs. Oportunidades)
    if parecer_ia:
        pdf.set_font("Helvetica", "B", 11.5)
        pdf.set_text_color(20, 41, 65)
        pdf.cell(0, 6.5, "03. PARECER TECNICO DE ARQUITETURA & FINOPS (IA)", ln=True)
        pdf.set_draw_color(0, 212, 255)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

        texto_limpo = _limpar_texto(parecer_ia)
        palavras_alerta = ("critica", "critico", "inviavel", "risco", "colapso", "gargalo", "subdimensionamento", "estrangulamento")

        for linha in texto_limpo.split("\n"):
            l_strip = linha.strip()
            if not l_strip:
                continue

            # Quebra de página preventiva se estiver muito perto do rodapé
            if pdf.get_y() > 268:
                pdf.add_page()

            # Títulos Numerados (ex: "1. Diagnóstico de Dimensionamento...") viram faixas de seção
            if re.match(r"^\d+\.\s+", l_strip):
                pdf.ln(2)
                y_sec = pdf.get_y()
                pdf.set_fill_color(238, 244, 252)
                pdf.rect(10, y_sec, 190, 6.5, "F")
                pdf.set_fill_color(20, 41, 65)
                pdf.rect(10, y_sec, 2.5, 6.5, "F")
                pdf.set_xy(15, y_sec + 0.8)
                pdf.set_font("Helvetica", "B", 9.5)
                pdf.set_text_color(20, 41, 65)
                pdf.cell(182, 5, l_strip, ln=True)
                pdf.ln(1.5)

            # Tópicos com marcador (* ou -) ganham badge de cor (Vermelho = Alerta/Risco | Verde = Boa Prática/Otimização)
            elif l_strip.startswith(("*", "-")):
                conteudo = l_strip.lstrip("*- ").strip()
                eh_alerta = any(p in conteudo.lower() for p in palavras_alerta)

                # Badge lateral colorido
                y_item = pdf.get_y()
                if eh_alerta:
                    pdf.set_fill_color(220, 38, 38)   # Vermelho Alerta
                else:
                    pdf.set_fill_color(16, 185, 129)  # Verde Recomendação/FinOps
                pdf.rect(13, y_item + 1.3, 2.2, 2.2, "F")

                pdf.set_x(18)
                if ":" in conteudo:
                    titulo_item, resto = conteudo.split(":", 1)
                    pdf.set_font("Helvetica", "B", 8.8)
                    pdf.set_text_color(185, 28, 28) if eh_alerta else pdf.set_text_color(15, 23, 42)
                    pdf.write(4.8, titulo_item + ":")
                    pdf.set_font("Helvetica", "", 8.8)
                    pdf.set_text_color(51, 65, 85)
                    pdf.multi_cell(0, 4.8, resto)
                else:
                    pdf.set_font("Helvetica", "", 8.8)
                    pdf.set_text_color(51, 65, 85)
                    pdf.multi_cell(0, 4.8, conteudo)
                pdf.ln(1.2)

            # Parágrafos introdutórios normais
            else:
                pdf.set_font("Helvetica", "I", 8.8)
                pdf.set_text_color(71, 85, 105)
                pdf.multi_cell(0, 4.8, l_strip)
                pdf.ln(1.5)

        pdf.ln(3)

    # 4. Premissas e Rastreabilidade (Box de Auditoria)
    if pdf.get_y() > 245:
        pdf.add_page()

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(0, 6.5, "04. PREMISSAS & RASTREABILIDADE FINOPS", ln=True)
    pdf.ln(1)

    y_box_aud = pdf.get_y()
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(10, y_box_aud, 190, 22, "FD")
    pdf.set_fill_color(20, 41, 65)
    pdf.rect(10, y_box_aud, 2.5, 22, "F")

    pdf.set_xy(15, y_box_aud + 2.5)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(70, 80, 95)

    gcp_txt = _limpar_texto(info_gcp) if info_gcp else "Tabela de Referencia Unitaria Configurada"
    az_txt = _limpar_texto(info_azure) if info_azure else "Tabela de Referencia Unitaria Configurada"
    pdf.multi_cell(
        182, 5.2,
        f"- Base Tarifaria Azure: {az_txt}\n"
        f"- Base Tarifaria Google Cloud: {gcp_txt}\n"
        "- Estimativa sujeita a variacao cambial e reajustes oficiais dos provedores.",
    )

    return bytes(pdf.output())
