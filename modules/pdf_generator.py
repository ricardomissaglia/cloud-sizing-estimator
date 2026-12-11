import re
from datetime import datetime
from fpdf import FPDF

def _limpar_texto(texto: str) -> str:
    """Remove emojis e formatação Markdown pesada para renderização limpa no PDF."""
    texto = re.sub(r"\*\*(.*?)\*\*", r"\1", texto)
    texto = re.sub(r"###+\s*", "", texto)
    texto = texto.replace("`", "")
    return texto.encode("latin-1", "ignore").decode("latin-1").strip()

class PropostaPDF(FPDF):
    def header(self):
        # Faixa superior azul escuro executivo (altura 28mm)
        self.set_fill_color(15, 23, 42)
        self.rect(0, 0, 210, 28, "F")

        # Título à esquerda
        self.set_font("Helvetica", "B", 15)
        self.set_text_color(0, 212, 255)
        self.set_xy(10, 7)
        self.cell(125, 6, "CLOUD SIZING & COST ESTIMATOR", ln=True)

        self.set_font("Helvetica", "", 9)
        self.set_text_color(200, 215, 230)
        self.set_x(10)
        self.cell(125, 5, "Proposta Executiva de Arquitetura Cloud & FinOps", ln=True)

        # Assinatura Missaglia's ® + Coração + Chave no topo direito
        self.set_fill_color(5, 8, 22)
        self.set_draw_color(0, 212, 255)
        self.rect(144, 6.5, 56, 15, "FD")

        # Texto "Missaglia's"
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(248, 250, 252)
        self.set_xy(147, 10.5)
        self.cell(22, 6, "Missaglia's", ln=False)

        # Símbolo ® maior e destacado
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(0, 212, 255)
        self.set_xy(168.5, 10)
        self.cell(5, 6, "\xae", ln=False)

        # Coração vetorial (#F06B7B)
        hx, hy = 177.5, 13.2
        self.set_fill_color(240, 107, 123)
        self.ellipse(hx - 2.3, hy - 1.5, 2.6, 2.6, "F")
        self.ellipse(hx - 0.1, hy - 1.5, 2.6, 2.6, "F")
        self.polygon([(hx - 2.4, hy - 0.1), (hx + 2.6, hy - 0.1), (hx + 0.1, hy + 2.8)], "F")

        # Chave vetorial dourada (#E7BD65)
        kx, ky = 186.5, 13.5
        self.set_draw_color(231, 189, 101)
        self.set_fill_color(231, 189, 101)
        self.set_line_width(0.8)
        self.ellipse(kx, ky - 2.1, 3.6, 3.6, "D")
        self.line(kx + 3.4, ky - 0.3, kx + 7.5, ky - 0.3)
        self.line(kx + 5.6, ky - 0.3, kx + 5.6, ky + 1.4)
        self.line(kx + 7.2, ky - 0.3, kx + 7.2, ky + 1.7)
        self.set_line_width(0.2)

        # Posiciona o cursor bem abaixo da faixa escura
        self.set_xy(10, 35)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(120, 130, 145)
        data_hoje = datetime.now().strftime("%d/%m/%Y %H:%M")
        self.cell(0, 10, f"Documento gerado em {data_hoje} | Ricardo Missaglia - Transformacao Digital & Governanca de TI | Pagina {self.page_no()}", align="C")

def _desenhar_campo_card(pdf: FPDF, x: float, y: float, w: float, rotulo: str, valor: str):
    pdf.set_xy(x, y)
    pdf.set_font("Helvetica", "B", 7.5)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(w, 4, rotulo.upper(), ln=True)
    pdf.set_x(x)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(w, 5, valor, ln=True)

def gerar_proposta_pdf_bytes(dados_projeto: dict, recursos: dict, df_comp, dolar: float, parecer_ia: str = "", info_azure: str = "") -> bytes:
    pdf = PropostaPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # 1. Card Executivo de Identificação & Topologia
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(0, 7, "1. IDENTIFICACAO & TOPOLOGIA DO PROJETO", ln=True)
    pdf.set_draw_color(0, 212, 255)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(3)

    y_card = pdf.get_y()
    pdf.set_fill_color(248, 250, 252)
    pdf.set_draw_color(203, 213, 225)
    pdf.rect(10, y_card, 190, 56, "FD")
    pdf.set_fill_color(0, 212, 255)
    pdf.rect(10, y_card, 2.5, 56, "F")

    fator_ha = 2 if recursos["alta_disponibilidade"] else 1
    ha_texto = "Sim (Multi-AZ / Redundancia 2x)" if recursos["alta_disponibilidade"] else "Nao (Single-AZ)"
    topologia_txt = f"{dados_projeto['servidores'] * fator_ha} Servidores  |  {recursos['vcpu'] * fator_ha} vCPUs  |  {recursos['ram'] * fator_ha} GB RAM  |  {dados_projeto['usuarios']} Usuarios"
    storage_txt = f"{recursos['storage'] * fator_ha} GB Storage  |  {recursos['banco'] * fator_ha} GB Banco  |  {recursos['backup']} GB Backup  |  {recursos['rede']} GB/mes Rede"

    # Linha 1 do Card
    _desenhar_campo_card(pdf, 16, y_card + 3, 90, "Cliente", _limpar_texto(dados_projeto["cliente"]))
    _desenhar_campo_card(pdf, 110, y_card + 3, 85, "Projeto", _limpar_texto(dados_projeto["projeto"]))

    # Linha 2 do Card
    _desenhar_campo_card(pdf, 16, y_card + 14, 58, "Ambiente", _limpar_texto(dados_projeto["ambiente"]))
    _desenhar_campo_card(pdf, 76, y_card + 14, 60, "Provedor Referencia", _limpar_texto(dados_projeto["provedor"]))
    _desenhar_campo_card(pdf, 138, y_card + 14, 58, "Alta Disponibilidade", ha_texto)

    # Linha 3 do Card
    _desenhar_campo_card(pdf, 16, y_card + 25, 90, "Sistema Operacional & SGBD", f"{_limpar_texto(recursos['so'])}  |  {_limpar_texto(recursos['sgbd'])}")
    _desenhar_campo_card(pdf, 110, y_card + 25, 85, "Regime de Operacao", _limpar_texto(dados_projeto["regime_label"]))

    # Linha 4 do Card
    _desenhar_campo_card(pdf, 16, y_card + 35.5, 180, "Capacidade Computacional", topologia_txt)

    # Linha 5 do Card
    _desenhar_campo_card(pdf, 16, y_card + 45.5, 180, "Armazenamento & Rede", storage_txt)

    pdf.set_y(y_card + 62)

    # 2. Tabela Comparativa Financeira
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(0, 7, f"2. COMPARATIVO FINANCEIRO MULTI-CLOUD (Cambio Base: R$ {dolar:.4f})", ln=True)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(4)

    col_widths = [42, 28, 30, 30, 30, 30]
    headers = ["Provedor", "Mensal (USD)", "Mensal (BRL)", "12 Meses", "24 Meses", "36 Meses"]

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(20, 41, 65)
    pdf.set_text_color(255, 255, 255)
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 8, h, border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(30, 35, 45)
    for _, row in df_comp.iterrows():
        vals = [
            _limpar_texto(str(row["Provedor"])),
            f"US$ {row['Mensal (USD)']:,.2f}",
            f"R$ {row['Mensal (BRL)']:,.2f}",
            f"R$ {row['12 Meses (BRL)']:,.2f}",
            f"R$ {row['24 Meses (BRL)']:,.2f}",
            f"R$ {row['36 Meses (BRL)']:,.2f}",
        ]
        for i, (w, v) in enumerate(zip(col_widths, vals)):
            pdf.cell(w, 7, v, border=1, align="L" if i == 0 else "R")
        pdf.ln()
    pdf.ln(6)

    # 3. Parecer Técnico da Inteligência Artificial
    if parecer_ia:
        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(20, 41, 65)
        pdf.cell(0, 7, "3. PARECER TECNICO DE ARQUITETURA & FINOPS (IA)", ln=True)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(3)

        pdf.set_font("Helvetica", "", 9.5)
        pdf.set_text_color(40, 45, 55)
        texto_limpo = _limpar_texto(parecer_ia)
        for paragrafo in texto_limpo.split("\n"):
            if paragrafo.strip():
                pdf.multi_cell(0, 5.5, paragrafo.strip())
                pdf.ln(1.5)
        pdf.ln(4)

    # 4. Premissas e Rastreabilidade
    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(20, 41, 65)
    pdf.cell(0, 7, "4. PREMISSAS & RASTREABILIDADE FINOPS", ln=True)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(70, 80, 95)
    pdf.multi_cell(0, 5, f"- Base Tarifaria Azure: {_limpar_texto(info_azure)}\n- Base Tarifaria Google Cloud: Tabela de Referencia Unitaria Configurada\n- Estimativa sujeita a variacao cambial e reajustes oficiais dos provedores.")

    return bytes(pdf.output())
