"""Configuracoes centrais do projeto: caminhos, recortes e decodificacao do SINAN.

Todos os codigos abaixo foram conferidos no Dicionario de Dados SINAN NET 5.0/Patch 5.1
(Violencia Interpessoal/Autoprovocada, revisado jun/2015) — ver docs/dicionario_sinan_violencia_5_1.pdf.
Nenhuma categoria foi criada fora do dicionario, exceto os rotulos "Nao identificado"/"Ignorado/em branco",
que agrupam respostas ausentes e estao documentados em docs/criterios_tratamento.md.
"""
from pathlib import Path

# ---------------------------------------------------------------- caminhos
RAIZ = Path(__file__).resolve().parents[1]
ORIGINAIS = RAIZ / "dados" / "bronze" / "originais"
BRONZE = RAIZ / "dados" / "bronze"
SILVER = RAIZ / "dados" / "silver"
GOLD = RAIZ / "dados" / "gold"
FIGURAS = RAIZ / "saidas" / "figuras"
RELATORIO = RAIZ / "relatorio"

ARQUIVOS_SINAN = [ORIGINAIS / f"VIOLBR{a}.csv" for a in (21, 22, 23, 24, 25)]
ARQUIVO_CENSO = ORIGINAIS / "censo2022_tabela9606.csv"
ARQUIVO_DTB = ORIGINAIS / "RELATORIO_DTB_BRASIL_MUNICIPIO.xls"
ARQUIVO_MALHA = ORIGINAIS / "malha" / "PR_Municipios_2025.shp"

# ---------------------------------------------------------------- recortes
UF_PR = "41"
COD_MUN_GENERICO = "410000"          # municipio "ignorado" no PR — so entra em totais estaduais
ANOS = [2021, 2022, 2023, 2024, 2025]
ANO_FOCO = 2022                      # ano do Censo: perfil, tipos, meios, vinculos e clusters
ANO_PRELIMINAR = 2025                # notificacoes feitas em 2026 ainda nao estao na base
MIN_NOTIF_CLUSTER = 20               # municipios com menos notificacoes em 2022 ficam fora do cluster

# ---------------------------------------------------------------- decodificacao
RACA = {"1": "Branca", "2": "Preta", "3": "Amarela", "4": "Parda", "5": "Indígena", "9": "Ignorado/em branco"}

# Faixas etarias (anos completos). Limites inclusivos.
FAIXAS = [(0, 9, "0–9"), (10, 14, "10–14"), (15, 19, "15–19"), (20, 29, "20–29"),
          (30, 39, "30–39"), (40, 49, "40–49"), (50, 59, "50–59"), (60, 200, "60+")]
FAIXA_NI = "Não identificada"
ORDEM_FAIXAS = [f[2] for f in FAIXAS] + [FAIXA_NI]

# Campo 56 — tipos de violencia (1=Sim, 2=Nao, 9=Ignorado)
TIPOS_VIOLENCIA = {
    "VIOL_FISIC": "Física", "VIOL_PSICO": "Psicológica/moral", "VIOL_TORT": "Tortura",
    "VIOL_SEXU": "Sexual", "VIOL_TRAF": "Tráfico de seres humanos",
    "VIOL_FINAN": "Financeira/econômica", "VIOL_NEGLI": "Negligência/abandono",
    "VIOL_INFAN": "Trabalho infantil", "VIOL_LEGAL": "Intervenção legal", "VIOL_OUTR": "Outros",
}
# Campo 57 — meios de agressao (1=Sim, 2=Nao, 9=Ignorado)
MEIOS_AGRESSAO = {
    "AG_FORCA": "Força corporal/espancamento", "AG_ENFOR": "Enforcamento",
    "AG_OBJETO": "Objeto contundente", "AG_CORTE": "Objeto perfurocortante",
    "AG_QUENTE": "Substância/objeto quente", "AG_ENVEN": "Envenenamento/intoxicação",
    "AG_FOGO": "Arma de fogo", "AG_AMEACA": "Ameaça", "AG_OUTROS": "Outro meio",
}
# Campo 61 — relacao com a pessoa atendida (1=Sim). REL_PROPRI e usado so na exclusao.
VINCULOS = {
    "REL_PAI": "Pai", "REL_MAE": "Mãe", "REL_PAD": "Padrasto", "REL_MAD": "Madrasta",
    "REL_CONJ": "Cônjuge", "REL_EXCON": "Ex-cônjuge", "REL_NAMO": "Namorado(a)",
    "REL_EXNAM": "Ex-namorado(a)", "REL_FILHO": "Filho(a)", "REL_IRMAO": "Irmão(ã)",
    "REL_CONHEC": "Amigos/conhecidos", "REL_DESCO": "Desconhecido(a)", "REL_CUIDA": "Cuidador(a)",
    "REL_PATRAO": "Patrão/chefe", "REL_INST": "Relação institucional",
    "REL_POL": "Policial/agente da lei", "REL_OUTROS": "Outros",
}
# Agrupamento analitico dos vinculos (campo 61), usado no item 7
GRUPO_VINCULO = {
    "REL_CONJ": "Parceiro íntimo (atual ou ex)", "REL_EXCON": "Parceiro íntimo (atual ou ex)",
    "REL_NAMO": "Parceiro íntimo (atual ou ex)", "REL_EXNAM": "Parceiro íntimo (atual ou ex)",
    "REL_PAI": "Familiar", "REL_MAE": "Familiar", "REL_PAD": "Familiar", "REL_MAD": "Familiar",
    "REL_FILHO": "Familiar", "REL_IRMAO": "Familiar",
    "REL_CONHEC": "Conhecido(a)", "REL_CUIDA": "Conhecido(a)", "REL_PATRAO": "Conhecido(a)",
    "REL_INST": "Institucional/agente da lei", "REL_POL": "Institucional/agente da lei",
    "REL_DESCO": "Desconhecido(a)", "REL_OUTROS": "Outros",
}
VINCULO_NI = "Não identificado"
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

FONTE_SINAN = "Ministério da Saúde — SINAN, Violência Interpessoal/Autoprovocada (dados de {periodo})"
FONTE_CENSO = "IBGE — Censo Demográfico 2022, Tabela 9606 (população residente feminina)"
