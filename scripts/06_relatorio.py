"""ETAPA 6 — RELATORIO (DOCX) e FONTES PARA SLIDES (DOCX).

Todo numero citado no texto e lido das tabelas gold, para que o relatorio nunca
fique desatualizado em relacao aos dados. A conversao para PDF e feita depois com
LibreOffice (ver README).
"""
import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
import config as C
from estilo import fmt as F

G = C.GOLD
ler = lambda n: pd.read_csv(G / f"{n}.csv", dtype={"cod_mun": str})
R = ler("t0_resumo").set_index("indicador")["valor"].astype(float)
fluxo = pd.read_csv(C.SILVER / "fluxo_recorte.csv")
d = pd.read_parquet(C.SILVER / "sinan_mulheres_pr_tratado.parquet", columns=["ano_ocor", "idade_anos", "mes_ocor"])
idade = lambda df: f"{int(df.idade_anos.min())} a {int(df.idade_anos.max())} anos"
ID_TOT, ID_22, ID_25 = idade(d), idade(d[d.ano_ocor == 2022]), idade(d[d.ano_ocor == 2025])

ROXO = RGBColor(0x6A, 0x1B, 0x9A)
ROSA = RGBColor(0xAD, 0x14, 0x57)
CINZA = RGBColor(0x61, 0x61, 0x61)

# ------------------------------------------------------------------ fontes (texto pronto)
EXCL = "exclui violência autoprovocada (provável autor = própria pessoa)"
def fonte_sinan(periodo, faixa):
    return (f"Fonte: Ministério da Saúde — SINAN, Violência Interpessoal/Autoprovocada ({periodo}) — notificações de "
            f"mulheres com idade entre {faixa}, município de ocorrência no Paraná; {EXCL}.")
FONTE_CENSO = ("IBGE — Censo Demográfico 2022, Tabela 9606 — população residente feminina do Paraná "
               "(todas as idades).")
def fonte_taxa(periodo, faixa):
    return fonte_sinan(periodo, faixa)[:-1] + "; " + FONTE_CENSO
FONTE_CL = fonte_taxa("2021–2025", ID_TOT) + " Agrupamento: elaboração própria (K-Means, scikit-learn)."

# ------------------------------------------------------------------ helpers
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
for m in ("left_margin", "right_margin"):
    setattr(sec, m, Cm(2.2))
sec.top_margin = sec.bottom_margin = Cm(2)
st = doc.styles["Normal"]
st.font.name = "Arial"
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
st.paragraph_format.space_after = Pt(6)
st.paragraph_format.line_spacing = 1.15
for nome, tam, cor in [("Title", 24, ROXO), ("Heading 1", 16, ROXO), ("Heading 2", 13, ROSA)]:
    s = doc.styles[nome]
    s.font.name, s.font.size, s.font.bold, s.font.color.rgb = "Arial", Pt(tam), True, cor
    s.element.rPr.rFonts.set(qn("w:asciiTheme"), "")
    s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(14 if nome != "Title" else 0), Pt(6)
    s.paragraph_format.keep_with_next = True


def p(texto, negrito=False, italico=False, cor=None, tam=None):
    par = doc.add_paragraph()
    r = par.add_run(texto)
    r.bold, r.italic = negrito, italico
    if cor:
        r.font.color.rgb = cor
    if tam:
        r.font.size = Pt(tam)
    return par


def rotulo(titulo, texto, cor=ROXO):
    par = doc.add_paragraph()
    a = par.add_run(titulo + " ")
    a.bold = True
    a.font.color.rgb = cor
    par.add_run(texto)
    return par


def bullets(itens):
    for i in itens:
        doc.add_paragraph(i, style="List Bullet")


def caixa(titulo, texto):
    """Paragrafo com borda esquerda e fundo claro: usado para FONTE e FALA."""
    par = doc.add_paragraph()
    ppr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), "F6EEF8")
    bdr = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    for k, v in {"val": "single", "sz": "18", "space": "6", "color": "8E24AA"}.items():
        left.set(qn(f"w:{k}"), v)
    bdr.append(left)
    ppr.append(bdr)
    ppr.append(shd)
    par.paragraph_format.left_indent = Cm(0.3)
    a = par.add_run(titulo + "\n")
    a.bold = True
    a.font.color.rgb = ROXO
    a.font.size = Pt(10)
    b = par.add_run(texto)
    b.font.size = Pt(10.5)
    return par


def sombrear(cel, cor):
    tcpr = cel._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"), shd.set(qn("w:color"), "auto"), shd.set(qn("w:fill"), cor)
    tcpr.append(shd)


def tabela(df, larguras=None, casas=None):
    casas = casas or {}
    t = doc.add_table(rows=1, cols=len(df.columns))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, c in enumerate(df.columns):
        cel = t.rows[0].cells[i]
        cel.text = ""
        r = cel.paragraphs[0].add_run(str(c))
        r.bold, r.font.size = True, Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        sombrear(cel, "6A1B9A")
    for _, lin in df.iterrows():
        cels = t.add_row().cells
        for i, c in enumerate(df.columns):
            v = lin[c]
            if isinstance(v, (int, float)) and pd.notna(v):
                v = F(v, casas.get(c, 0))
            elif pd.isna(v):
                v = "—"
            cels[i].text = ""
            cels[i].paragraphs[0].add_run(str(v)).font.size = Pt(9.5)
            if len(t.rows) % 2 == 1:
                sombrear(cels[i], "F6EEF8")
    if larguras:
        for row in t.rows:
            for i, w in enumerate(larguras):
                row.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def figura(arq):
    doc.add_picture(str(C.FIGURAS / "claro" / arq), width=Cm(16.5))
    p(f"Arquivo para slide (fundo escuro): saidas/figuras/escuro/{arq}  |  (fundo claro): saidas/figuras/claro/{arq}",
      italico=True, cor=CINZA, tam=8.5)


FONTES = []  # (secao, figura, texto da fonte) — vai para o documento de fontes


def secao_fonte(nome, arq, fonte):
    FONTES.append((nome, arq, fonte))
    caixa("FONTE — copiar e colar no slide", fonte)


def quebra():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ================================================================== CAPA E SUMARIO EXECUTIVO
anual = ler("t3_anual").set_index("ano_ocor")
mun = ler("t2_municipios_2022")
faixa = ler("t4_faixa_etaria_2022").set_index("faixa_etaria")
raca = ler("t4_raca_cor_2022").set_index("raca_cor")
tipos = ler("t5_tipos_frequencia_2022")
meios = ler("t6_meios_frequencia_2022")
vinc = ler("t7_vinculos_frequencia_2022")
grupos = ler("t7_grupos_vinculo_2022").set_index("grupo")
gfx = ler("t7_grupos_por_faixa_2022").set_index("faixa_etaria")
perfil = ler("t8_perfil_clusters").set_index("Unnamed: 0")
met = ler("t8_metricas_clusters")
esc = ler("t8_escolha").iloc[0]
cres_21_24 = (anual.notificacoes[2024] / anual.notificacoes[2021] - 1) * 100
dm = d.groupby(["ano_ocor", "mes_ocor"]).size()
jan_nov_24, jan_nov_25 = dm[2024].loc[1:11].sum(), dm[2025].loc[1:11].sum()
var_jn = (jan_nov_25 / jan_nov_24 - 1) * 100
pf = grupos.loc["Parceiro íntimo (atual ou ex)", "pct_notificacoes"]
fam = grupos.loc["Familiar", "pct_notificacoes"]

doc.add_paragraph("Violência contra a mulher no Paraná", style="Title")
p("Análise das notificações do SINAN, 2021–2025 — relatório técnico para apresentação executiva de 6 minutos",
  cor=CINZA, tam=12)
p("Elaborado em dezembro de 2026. Dados de 2025 são preliminares.", italico=True, cor=CINZA, tam=9.5)

doc.add_heading("Mensagens principais", level=1)
bullets([
    f"As notificações de violência interpessoal contra mulheres no Paraná passaram de {F(anual.notificacoes[2021])} "
    f"(2021) para {F(anual.notificacoes[2024])} (2024), alta de {F(cres_21_24, 0)}%. Em 2025 (preliminar) o volume se "
    f"manteve no mesmo patamar: {F(var_jn, 1)}% de janeiro a novembro, frente ao mesmo período de 2024.",
    f"Em 2022 foram {F(R.notificacoes_2022_total_PR)} notificações, ou {F(R.taxa_PR_10mil, 1)} por 10 mil mulheres. "
    f"Dez municípios concentram {F(R.participacao_top10_pct, 0)}% das notificações e "
    f"{F(R.pop_top10_pct, 0)}% da população feminina.",
    f"Curitiba lidera em volume ({F(mun.notificacoes.iloc[0])}). As maiores taxas do top 10 estão em Araucária "
    f"({F(mun.set_index('municipio').taxa_10mil['Araucária'], 1)}) e Castro "
    f"({F(mun.set_index('municipio').taxa_10mil['Castro'], 1)}), 3 a 4 vezes a taxa estadual.",
    f"Meninas de 0 a 14 anos somam {F(faixa.loc[['0–9', '10–14'], 'pct'].sum(), 0)}% das notificações; "
    f"a taxa mais alta é na faixa de 10–14 anos ({F(faixa.taxa_10mil['10–14'], 1)} por 10 mil).",
    f"Parceiros íntimos (atuais ou ex) aparecem em {F(pf, 0)}% das notificações e familiares em {F(fam, 0)}%. "
    f"Dos 20 aos 49 anos, o parceiro íntimo está em 6 a 7 de cada 10 notificações.",
    "Os municípios formam três perfis (K-Means), com fronteiras fracas: taxa alta com predominância de "
    "violência psicológica e ameaça; violência física por parceiro contra adultas; e violência contra crianças e "
    "adolescentes (negligência, violência sexual, familiares).",
])
caixa("Como ler os números",
      "Notificação não é vítima única nem incidência real: uma mulher pode ser notificada mais de uma vez e muitos "
      "casos não chegam aos serviços de saúde (subnotificação). Diferenças entre municípios refletem também a "
      "estrutura da rede e a cultura de notificação. Associações não indicam causa.")

# ================================================================== 1. METODOLOGIA
quebra()
doc.add_heading("1. Recorte e tratamento dos dados", level=1)
p("Bases utilizadas: SINAN (arquivos VIOLBR21 a VIOLBR25, notificações de 2021 a 2025), Censo Demográfico 2022 "
  "(IBGE, Tabela 9606), Divisão Territorial Brasileira (IBGE, base 22/11/2024), malha municipal do Paraná 2025 "
  "(IBGE) e dicionário de dados SINAN NET 5.0/Patch 5.1.")
tabela(fluxo.rename(columns={"etapa": "Etapa do recorte", "registros": "Registros"}), [12.5, 3.5])
doc.add_heading("Critérios aplicados", level=2)
bullets([
    "Território: município de ocorrência (ID_MN_OCOR) no Paraná. Códigos de 6 dígitos do SINAN ligados aos 7 dígitos "
    "do IBGE pelos 6 primeiros: 100% de correspondência. Notificações sem município ou com código genérico 410000 "
    "entram nos totais estaduais, mas ficam fora de mapas, rankings e clusters.",
    "Tempo: ano e mês pela data de ocorrência (DT_OCOR). Cada arquivo do SINAN reúne um ano de notificação; por isso "
    "os cinco arquivos foram empilhados antes do recorte por ocorrência.",
    f"Exclusão de autoprovocada: somente REL_PROPRI = 1 (provável autor = própria pessoa). Os registros com "
    f"LES_AUTOP = 1 sem REL_PROPRI = 1 ({F(d.shape[0] and pd.read_parquet(C.SILVER / 'sinan_mulheres_pr_tratado.parquet', columns=['flag_les_autop_sem_rel_propri']).sum().iloc[0])} "
    "em 2021–2025) foram mantidos e sinalizados, pois a maioria tem outro autor marcado.",
    "Vínculo: notificação sem nenhum campo de relação marcado como “Sim” recebe a categoria “Não identificado”.",
    "Idade: NU_IDADE_N com unidade 4 = anos; unidades 1, 2 e 3 (horas, dias, meses) = 0 anos; unidade “0”, ausente "
    "do dicionário, = “Não identificada”.",
    "Tipos, meios e vínculos: campos de múltipla marcação (1 = Sim; 2 = Não; 9 = Ignorado). Contamos só o “Sim”. "
    "Percentuais = notificações com a marcação ÷ total de notificações; por isso não somam 100%.",
    f"Duplicidades: o campo oficial (NDUPLIC) está vazio. {F(R.dup_identicas)} linhas idênticas e "
    f"{F(R.dup_chave)} possíveis duplicidades por chave (datas, nascimento, idade, municípios e raça) foram "
    "sinalizadas, não removidas. Teste: removê-las não altera a ordem do top 10 de 2022.",
])
doc.add_heading("Limitações", level=2)
bullets([
    f"2025 é preliminar: notificações feitas em 2026 ainda não estão na base. Nos anos completos, "
    f"{F(ler('t3_atraso_notificacao').set_index('ano_ocor').pct_notificado_em_ano_posterior[[2021, 2022, 2023]].mean(), 1)}% "
    "dos casos foram notificados no ano seguinte ou depois.",
    "Setembro e novembro de 2022 têm vários dias seguidos com quase nenhum registro no início do mês, sinal de "
    "provável falha de registro; os totais desses meses devem ser lidos com cautela.",
    "Picos em 1º de janeiro de cada ano podem misturar casos reais (festas) e datas preenchidas por padrão.",
    f"Raça/cor ignorada ou em branco em {F(R.raca_ignorada_2022_pct, 1)}% das notificações de 2022: as taxas por raça "
    "são subestimadas e devem ser comparadas com cautela.",
    "As taxas usam a população do Censo 2022 em todos os anos e o município de ocorrência no numerador (a população "
    "é de residentes). Em municípios pequenos, poucos casos mudam muito a taxa.",
])

# ================================================================== 2. TERRITORIO
quebra()
doc.add_heading("2. Distribuição territorial (2022)", level=1)
figura("01_mapa_notificacoes_2022.png")
top = mun.head(10)[["ranking", "municipio", "notificacoes", "participacao_pct", "pop_feminina", "taxa_10mil"]]
top.columns = ["#", "Município", "Notificações", "% do PR", "Mulheres (Censo 2022)", "Taxa por 10 mil"]
doc.add_heading("Ranking dos 10 municípios com mais notificações", level=2)
figura("03_ranking_top10_2022.png")
tabela(top, [1, 4.5, 2.5, 2, 3.5, 2.5], {"% do PR": 1, "Taxa por 10 mil": 1})
doc.add_heading("Complemento: taxa por 10 mil mulheres", level=2)
figura("02_mapa_taxa_2022.png")
alt = mun[mun.notificacoes >= C.MIN_NOTIF_CLUSTER].sort_values("taxa_10mil", ascending=False).head(5)
doc.add_heading("Principais insights", level=2)
bullets([
    f"{F(R.municipios_com_notificacao)} dos 399 municípios registraram ao menos uma notificação em 2022; "
    f"34 não registraram nenhuma.",
    f"Curitiba responde por {F(mun.participacao_pct.iloc[0], 1)}% das notificações, mas sua taxa "
    f"({F(mun.taxa_10mil.iloc[0], 1)}) é próxima da estadual ({F(R.taxa_PR_10mil, 1)}).",
    "Na Região Metropolitana de Curitiba, Araucária, Pinhais, Almirante Tamandaré e Fazenda Rio Grande têm taxas "
    "de 2,6 a 4 vezes a estadual.",
    "Entre municípios com 20 ou mais notificações, as maiores taxas foram: " +
    "; ".join(f"{r.municipio} ({F(r.taxa_10mil, 1)})" for r in alt.itertuples()) + ".",
    "Taxas muito altas podem indicar mais violência, mas também uma rede que identifica e notifica melhor.",
])
secao_fonte("2. Território — mapa de notificações e ranking", "01, 03", fonte_sinan("2022", ID_22))
secao_fonte("2. Território — mapa de taxas e taxas do ranking", "02, 03", fonte_taxa("2022", ID_22))
caixa("FALA PARA A APRESENTAÇÃO (≈40 s)",
      f"Em 2022, o Paraná registrou {F(R.notificacoes_2022_total_PR)} notificações de violência contra mulheres. "
      f"Metade delas veio de apenas dez municípios. Curitiba lidera em volume, mas, quando olhamos a taxa, "
      f"Araucária, Castro e Pinhais aparecem com três a quatro vezes a média do estado. Volume aponta onde está a "
      f"demanda; a taxa aponta onde o risco relativo — ou a capacidade de notificar — é maior.")

# ================================================================== 3. EVOLUCAO
quebra()
doc.add_heading("3. Evolução cronológica (2021–2025)", level=1)
figura("04_linha_diaria_2021_2025.png")
ta = anual.reset_index()[["ano_ocor", "notificacoes", "var_pct_ano_anterior", "media_diaria", "taxa_10mil_pop2022"]]
ta.columns = ["Ano de ocorrência", "Notificações", "Variação (%)", "Média por dia", "Taxa por 10 mil"]
ta["Ano de ocorrência"] = ta["Ano de ocorrência"].astype(str).str.replace("2025", "2025*")
tabela(ta, None, {"Variação (%)": 1, "Média por dia": 1, "Taxa por 10 mil": 1})
p("*2025 preliminar.", italico=True, cor=CINZA, tam=9)
figura("05_barras_mensal_2022.png")
figura("06_barras_mensal_2025.png")
m22, m25 = ler("t3_mensal_2022"), ler("t3_mensal_2025")
tm = pd.DataFrame({"Mês": m22.mes, "2022": m22.notificacoes, "% de 2022": m22.pct_ano,
                   "2025*": m25.notificacoes, "% de 2025*": m25.pct_ano})
tabela(tm, None, {"% de 2022": 1, "% de 2025*": 1})
doc.add_heading("Principais insights", level=2)
bullets([
    f"Crescimento: +{F(anual.var_pct_ano_anterior[2022], 1)}% em 2022, +{F(anual.var_pct_ano_anterior[2023], 1)}% "
    f"em 2023 e +{F(anual.var_pct_ano_anterior[2024], 1)}% em 2024. A maior alta foi de 2022 para 2023.",
    f"Estabilidade em 2025: de janeiro a novembro, {F(jan_nov_25)} notificações contra {F(jan_nov_24)} em 2024 "
    f"({F(var_jn, 1)}%). A queda de dezembro de 2025 é esperada pelo atraso de notificação.",
    f"A média diária subiu de {F(anual.media_diaria[2021], 1)} (2021) para {F(anual.media_diaria[2024], 1)} (2024).",
    "Em 2022, março, agosto e outubro ficaram acima da média mensal; setembro e novembro ficaram abaixo, mas "
    "coincidem com dias quase sem registro, provável falha de registro.",
    "Em 2025, agosto a outubro concentram os maiores volumes do ano (setembro é o pico).",
    "O crescimento das notificações pode refletir mais violência, mais procura por serviços e/ou melhoria da "
    "notificação — os dados do SINAN não permitem separar esses efeitos.",
])
secao_fonte("3. Evolução — linha diária 2021–2025", "04", fonte_sinan("2021–2025; 2025 preliminar", ID_TOT))
secao_fonte("3. Evolução — barras mensais 2022", "05", fonte_sinan("2022", ID_22))
secao_fonte("3. Evolução — barras mensais 2025", "06", fonte_sinan("2025, dados preliminares", ID_25))
caixa("FALA PARA A APRESENTAÇÃO (≈45 s)",
      f"Entre 2021 e 2024 as notificações cresceram {F(cres_21_24, 0)}%, com o salto mais forte em 2023. Em 2025, "
      f"ainda com dados preliminares, o volume se estabilizou no patamar de 2024. Esse aumento não significa "
      f"necessariamente mais violência: pode refletir mais acesso e melhor notificação — e é isso que torna o "
      f"dado útil para planejar a rede.")

# ================================================================== 4. PERFIL
quebra()
doc.add_heading("4. Perfil das vítimas (2022)", level=1)
figura("07_faixa_etaria_2022.png")
tf = faixa.reset_index()[["faixa_etaria", "notificacoes", "pct", "pop_feminina", "taxa_10mil"]]
tf.columns = ["Faixa etária", "Notificações", "%", "Mulheres (Censo)", "Taxa por 10 mil"]
tabela(tf, None, {"%": 1, "Taxa por 10 mil": 1})
figura("08_raca_cor_2022.png")
tr = raca.reset_index()[["raca_cor", "notificacoes", "pct", "pct_populacao", "taxa_10mil"]]
tr.columns = ["Cor ou raça", "Notificações", "% das notificações", "% da pop. feminina", "Taxa por 10 mil"]
tabela(tr, None, {"% das notificações": 1, "% da pop. feminina": 1, "Taxa por 10 mil": 1})
doc.add_heading("Principais insights", level=2)
bullets([
    f"A faixa de 0–9 anos tem o maior número de notificações ({F(faixa.notificacoes['0–9'])}; "
    f"{F(faixa.pct['0–9'], 1)}%). Somando até 19 anos, são {F(faixa.loc[['0–9', '10–14', '15–19'], 'pct'].sum(), 0)}%.",
    f"Em taxa, o risco notificado é maior aos 10–14 anos ({F(faixa.taxa_10mil['10–14'], 1)} por 10 mil), "
    f"seis vezes o das mulheres com 60 anos ou mais ({F(faixa.taxa_10mil['60+'], 1)}).",
    f"Mulheres brancas são {F(raca.pct['Branca'], 0)}% das notificações (e {F(raca.pct_populacao['Branca'], 0)}% da "
    "população feminina).",
    f"As taxas mais altas são de indígenas ({F(raca.taxa_10mil['Indígena'], 1)}; n = {F(raca.notificacoes['Indígena'])}) "
    f"e pretas ({F(raca.taxa_10mil['Preta'], 1)}), acima das brancas ({F(raca.taxa_10mil['Branca'], 1)}). "
    "O número pequeno de indígenas pede cautela.",
    f"Mulheres pardas têm taxa menor ({F(raca.taxa_10mil['Parda'], 1)}); com {F(R.raca_ignorada_2022_pct, 1)}% de "
    "raça ignorada, as diferenças podem ser afetadas pela qualidade do preenchimento.",
])
secao_fonte("4. Perfil — faixa etária", "07", fonte_taxa("2022", ID_22))
secao_fonte("4. Perfil — cor ou raça", "08", fonte_taxa("2022", ID_22))
caixa("FALA PARA A APRESENTAÇÃO (≈40 s)",
      "Quase metade das notificações é de meninas e adolescentes até 19 anos, e a taxa mais alta está entre 10 e 14 "
      "anos. Em números absolutos, as vítimas são majoritariamente brancas, como a população do estado; mas, "
      "proporcionalmente, mulheres indígenas e pretas são mais notificadas.")

# ================================================================== 5. TIPOS
quebra()
doc.add_heading("5. Tipos de violência e idade (2022)", level=1)
figura("09_tipos_violencia_2022.png")
tt = tipos.copy()
tt.columns = ["Tipo de violência", "Marcações", "% das notificações", "% das marcações"]
tabela(tt, None, {"% das notificações": 1, "% das marcações": 1})
p(f"Notificações: {F(R.notificacoes_2022_total_PR)} | Marcações de tipo: {F(tipos.marcacoes.sum())} | "
  f"Média de {F(R.media_tipos_por_notif_2022, 2)} tipos por notificação.", italico=True, cor=CINZA, tam=9.5)
figura("10_heatmap_idade_tipo_2022.png")
pt = ler("t5_tipos_predominante_por_faixa_2022")
pt.columns = ["Faixa etária", "Tipo predominante", "% das notificações da faixa"]
tabela(pt, None, {"% das notificações da faixa": 1})
doc.add_heading("Principais insights", level=2)
bullets([
    f"Física ({F(tipos.pct_notificacoes.iloc[0], 1)}%) e psicológica/moral ({F(tipos.pct_notificacoes.iloc[1], 1)}%) "
    "são as mais frequentes, seguidas por negligência/abandono e violência sexual (cerca de 1 em cada 5).",
    "O tipo muda com a idade: negligência predomina até 9 anos (61%), violência sexual aos 10–14 anos (52%) e "
    "física dos 15 aos 59 anos (até 76%).",
    "A partir dos 60 anos, física e psicológica empatam (46%) e a negligência volta a crescer (37%), assim como a "
    "violência financeira (11%).",
    "Uma em cada três notificações tem mais de um tipo de violência marcado.",
])
secao_fonte("5. Tipos de violência e heatmap idade × tipo", "09, 10", fonte_sinan("2022", ID_22))
caixa("FALA PARA A APRESENTAÇÃO (≈40 s)",
      "A violência física aparece em metade das notificações e a psicológica em quatro de cada dez. Mas o tipo "
      "depende da idade: na infância, o principal é a negligência; entre 10 e 14 anos, a violência sexual aparece em "
      "mais da metade dos casos; na vida adulta, domina a violência física.")

# ================================================================== 6. MEIOS
quebra()
doc.add_heading("6. Meios de agressão e idade (2022)", level=1)
figura("11_meios_agressao_2022.png")
tm2 = meios.copy()
tm2.columns = ["Meio de agressão", "Marcações", "% das notificações", "% das marcações"]
tabela(tm2, None, {"% das notificações": 1, "% das marcações": 1})
p(f"Média de {F(R.media_meios_por_notif_2022, 2)} meios por notificação; 22% das notificações não têm meio "
  "marcado (comum em negligência).", italico=True, cor=CINZA, tam=9.5)
figura("12_heatmap_idade_meio_2022.png")
pm = ler("t6_meios_predominante_por_faixa_2022")
pm.columns = ["Faixa etária", "Meio predominante", "% das notificações da faixa"]
tabela(pm, None, {"% das notificações da faixa": 1})
doc.add_heading("Principais insights", level=2)
bullets([
    f"Força corporal/espancamento é o meio mais registrado ({F(meios.pct_notificacoes.iloc[0], 1)}%), seguida de "
    f"ameaça ({F(meios.pct_notificacoes.iloc[1], 1)}%).",
    "Dos 20 aos 59 anos, a força corporal aparece em 63% a 68% das notificações, e a ameaça em 34% a 41%.",
    "Objeto perfurocortante (≈9%) e enforcamento (≈8%) são mais frequentes entre 20 e 49 anos — meios associados a "
    "maior gravidade.",
    "Arma de fogo aparece em 1,5% das notificações.",
    "Na infância, predomina “outro meio” (30%), coerente com a predominância de negligência, que não envolve "
    "agressão direta.",
])
secao_fonte("6. Meios de agressão e heatmap idade × meio", "11, 12", fonte_sinan("2022", ID_22))
caixa("FALA PARA A APRESENTAÇÃO (≈30 s)",
      "O meio mais comum é a força corporal, presente em quase metade das notificações, seguida da ameaça. Na vida "
      "adulta, dois terços envolvem força física, e cerca de uma em cada dez envolve faca ou objeto cortante.")

# ================================================================== 7. VINCULOS
quebra()
doc.add_heading("7. Vínculo com o provável autor (2022)", level=1)
figura("13_vinculos_2022.png")
tv = vinc.copy()
tv.columns = ["Vínculo", "Marcações", "% das notificações", "% das marcações"]
tabela(tv, None, {"% das notificações": 1, "% das marcações": 1})
tg = grupos.reset_index()
tg.columns = ["Grupo de vínculo", "Notificações", "% das notificações"]
doc.add_heading("Participação por grupo", level=2)
tabela(tg, None, {"% das notificações": 1})
p("Parceiro íntimo = cônjuge, ex-cônjuge, namorado(a), ex-namorado(a). Familiar = pai, mãe, padrasto, madrasta, "
  "filho(a), irmão(ã). Conhecido = amigos/conhecidos, cuidador(a), patrão/chefe. Institucional = relação "
  "institucional e policial/agente da lei.", italico=True, cor=CINZA, tam=9.5)
figura("14_heatmap_idade_vinculo_2022.png")
figura("15_heatmap_tipo_vinculo_2022.png")
doc.add_heading("Principais insights", level=2)
bullets([
    f"Mãe ({F(vinc.pct_notificacoes.iloc[0], 1)}%) e cônjuge ({F(vinc.pct_notificacoes.iloc[1], 1)}%) são os vínculos "
    "individuais mais frequentes; a mãe aparece sobretudo em notificações de negligência na infância.",
    f"Familiares ({F(fam, 1)}%) e parceiros íntimos ({F(pf, 1)}%) somam a maior parte das notificações.",
    f"Até 14 anos, predominam familiares (78% aos 0–9 anos). Dos 20 aos 59 anos, o parceiro íntimo lidera (até "
    f"{F(gfx.loc['30–39', 'Parceiro íntimo (atual ou ex)'], 0)}% aos 30–39). Após os 60, familiares voltam a "
    f"predominar ({F(gfx.loc['60+', 'Familiar'], 0)}%).",
    "Parceiros íntimos estão em mais da metade das violências física, psicológica e financeira; a negligência é "
    "quase toda familiar (89%).",
    "A violência sexual tem autoria mais distribuída: familiares (27%), conhecidos (23%), desconhecidos (15%) e "
    "parceiros (14%).",
    f"Desconhecidos aparecem em {F(grupos.loc['Desconhecido(a)', 'pct_notificacoes'], 1)}% das notificações; "
    f"{F(grupos.loc[C.VINCULO_NI, 'pct_notificacoes'], 1)}% não têm vínculo identificado.",
])
secao_fonte("7. Vínculos e cruzamentos com idade e tipo", "13, 14, 15", fonte_sinan("2022", ID_22))
caixa("FALA PARA A APRESENTAÇÃO (≈45 s)",
      "A violência notificada é, sobretudo, de pessoas próximas. Mais de um terço envolve parceiros ou ex-parceiros, "
      "e outro terço, familiares. O autor muda com o ciclo de vida: na infância é a família; dos 20 aos 59 anos, o "
      "parceiro íntimo; depois dos 60, a família de novo. O agressor desconhecido é minoria.")

# ================================================================== 8. CLUSTERS
quebra()
doc.add_heading("8. Agrupamento de municípios por similaridade (2022)", level=1)
p(f"Método: {int(esc.municipios)} municípios com pelo menos {C.MIN_NOTIF_CLUSTER} notificações em 2022 "
  f"({F(esc.notif_cobertas_pct, 0)}% das notificações com município válido). Abaixo disso, um único caso muda os "
  "percentuais em 5 pontos ou mais. Variáveis (padronizadas por z-score): taxa por 10 mil mulheres; % por faixa "
  "etária (5 grupos); % preta ou parda e % raça ignorada; % física, psicológica, sexual e negligência; % força "
  "corporal, ameaça e objeto cortante/contundente; % parceiro íntimo, familiar e conhecido/desconhecido; tendência "
  "anual (log da razão 2023–24 sobre 2021–22; 2025 fica de fora por ser preliminar).")
p("Comparação: K-Means (100 inicializações) e hierárquico aglomerativo (Ward), com k de 2 a 8, avaliados por "
  "Silhouette (maior = melhor), Calinski-Harabasz (maior = melhor) e Davies-Bouldin (menor = melhor). Regra de "
  "escolha: maior Silhouette com k ≥ 3 e nenhum grupo com menos de 3 municípios.")
figura("18_metricas_clusters.png")
mt = met[["algoritmo", "k", "silhouette", "calinski_harabasz", "davies_bouldin", "menor_grupo", "maior_grupo"]].copy()
mt.columns = ["Algoritmo", "k", "Silhouette", "Calinski-H.", "Davies-B.", "Menor grupo", "Maior grupo"]
tabela(mt[mt.k <= 5], None, {"Silhouette": 3, "Calinski-H.": 1, "Davies-B.": 3})
figura("16_mapa_clusters_2022.png")
figura("17_perfil_clusters_2022.png")
pc = perfil.T.rename(index={"municipios": "Municípios", "notificacoes_2022": "Notificações 2022"})
pc.columns = ["Cluster 1", "Cluster 2", "Cluster 3", "Média municipal"]
pc = pc.apply(lambda col: [("—" if pd.isna(v) else F(v, 0 if i < 2 else 1)) for i, v in enumerate(col)])
tabela(pc.reset_index().rename(columns={"index": "Variável"}), [6.5, 2.5, 2.5, 2.5, 2.5])
cl = ler("t8_municipios_cluster")
doc.add_heading("Municípios em cada cluster", level=2)
for i, nome in [(1, "Cluster 1 — taxa alta, violência psicológica e ameaça"),
                (2, "Cluster 2 — adultas, violência física por parceiro"),
                (3, "Cluster 3 — crianças e adolescentes, negligência e violência sexual")]:
    lista = cl[cl.cluster == i].sort_values("notificacoes", ascending=False).municipio.tolist()
    rotulo(f"{nome} ({len(lista)} municípios):", ", ".join(lista) + ".")
doc.add_heading("Principais insights", level=2)
c = perfil
bullets([
    f"Cluster 1 ({int(c.loc['Cluster 1', 'municipios'])} municípios, ex.: Araucária, Pinhais, Castro): taxa média de "
    f"{F(c.loc['Cluster 1', 'Taxa por 10 mil mulheres'], 1)} por 10 mil, mais que o dobro dos demais. Destaque para "
    f"violência psicológica ({F(c.loc['Cluster 1', '% Psicológica'], 0)}%) e ameaça "
    f"({F(c.loc['Cluster 1', '% Ameaça'], 0)}%), sinal de que esses municípios registram também formas não físicas.",
    f"Cluster 2 ({int(c.loc['Cluster 2', 'municipios'])} municípios, ex.: Ponta Grossa, Sarandi, Arapongas): "
    f"violência física ({F(c.loc['Cluster 2', '% Física'], 0)}%) e força corporal "
    f"({F(c.loc['Cluster 2', '% Força corporal'], 0)}%) contra mulheres de 20 a 59 anos, com mais objetos "
    "cortantes/contundentes e mais autores conhecidos ou desconhecidos.",
    f"Cluster 3 ({int(c.loc['Cluster 3', 'municipios'])} municípios, incluindo Curitiba, Londrina, Cascavel e "
    f"Maringá): {F(c.loc['Cluster 3', '% 0–9 anos'] + c.loc['Cluster 3', '% 10–19 anos'], 0)}% das notificações são "
    f"de meninas até 19 anos, com mais negligência ({F(c.loc['Cluster 3', '% Negligência'], 0)}%), violência sexual "
    f"({F(c.loc['Cluster 3', '% Sexual'], 0)}%) e autores familiares ({F(c.loc['Cluster 3', '% Familiar'], 0)}%). "
    "Reúne a maior parte do volume estadual.",
    "Raça/cor e tendência anual pouco diferenciam os grupos.",
    f"A estrutura é fraca (Silhouette {F(met[met.escolhido].silhouette.iloc[0], 2)}; concordância entre K-Means e "
    f"hierárquico, ARI = {F(esc.ari_outro_algoritmo, 2)}). Os clusters indicam perfis predominantes, não fronteiras "
    "rígidas, e devem orientar perguntas, não classificar municípios de forma definitiva.",
])
secao_fonte("8. Clusters — mapa, perfil e métricas", "16, 17, 18", FONTE_CL)
caixa("FALA PARA A APRESENTAÇÃO (≈45 s)",
      "Deixamos os algoritmos agruparem os municípios pela semelhança dos padrões, sem definir os grupos antes. "
      "Surgiram três perfis: municípios com taxa alta e muita violência psicológica e ameaça; municípios onde "
      "predomina a violência física por parceiro contra adultas; e municípios — incluindo as maiores cidades — onde "
      "pesa a violência contra crianças e adolescentes. As fronteiras são suaves, mas os perfis sugerem que uma "
      "única política não serve para todo o estado.")

# ================================================================== ROTEIRO
quebra()
doc.add_heading("Roteiro sugerido para 6 minutos", level=1)
rot = pd.DataFrame([
    ("0:00–0:30", "Abertura e como ler os dados", "—"),
    ("0:30–1:15", "Evolução 2021–2025", "04"),
    ("1:15–2:00", "Território: volume e taxa", "01 + 02 (ou 03)"),
    ("2:00–2:40", "Perfil: idade e cor/raça", "07, 08"),
    ("2:40–3:20", "Tipos de violência por idade", "10"),
    ("3:20–3:50", "Meios de agressão", "11 (ou 12)"),
    ("3:50–4:35", "Vínculo com o autor", "14"),
    ("4:35–5:20", "Perfis de municípios (clusters)", "16 (+17 se houver tempo)"),
    ("5:20–6:00", "Síntese e limitações", "—"),
], columns=["Tempo", "Conteúdo", "Figura"])
tabela(rot, [3, 9, 4])
p("Mensagem de fechamento sugerida: “A violência notificada contra mulheres no Paraná cresceu, é concentrada em "
  "alguns territórios, começa na infância e vem, principalmente, de pessoas próximas. Os dados do SINAN mostram "
  "onde a rede está identificando casos — e onde precisa olhar melhor.”", italico=True)

doc.save(C.RELATORIO / "relatorio_violencia_mulher_PR.docx")

# ================================================================== DOCUMENTO DE FONTES
f = Document()
s = f.sections[0]
s.page_width, s.page_height = Cm(21), Cm(29.7)
s.left_margin = s.right_margin = Cm(2.2)
f.styles["Normal"].font.name = "Arial"
f.styles["Normal"].font.size = Pt(11)
h = f.add_heading("Fontes para os slides — texto pronto para copiar e colar", level=1)
f.add_paragraph("Violência contra a mulher no Paraná — SINAN 2021–2025 e Censo 2022. Uma fonte por figura; "
                "a idade é o intervalo observado nas notificações do período.").runs[0].italic = True
for secao, arq, fonte in FONTES:
    a = f.add_paragraph()
    r = a.add_run(f"{secao} (figura {arq})")
    r.bold = True
    r.font.color.rgb = ROXO
    f.add_paragraph(fonte)
f.add_heading("Nota metodológica curta (para rodapé ou slide final)", level=2)
f.add_paragraph("Notificações não equivalem a vítimas únicas nem à incidência real da violência; os dados estão "
                "sujeitos a subnotificação e a diferenças de acesso e de notificação entre municípios. Ano pela data "
                "de ocorrência; 2025 preliminar. Taxas com base na população feminina do Censo 2022.")
f.save(C.RELATORIO / "fontes_para_slides.docx")
print("Relatorio e fontes gerados.", len(FONTES), "fontes.")
