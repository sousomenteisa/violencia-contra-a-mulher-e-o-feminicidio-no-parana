"""ETAPA 1 — BRONZE: ingestao dos arquivos originais SEM alterar valores.

O que faz:
  1. Le os CSVs nacionais do SINAN (VIOLBR21..25) em blocos e guarda so os registros
     com UF ou municipio de OCORRENCIA no Parana (codigo 41). Todas as 159 colunas sao
     mantidas como texto, do jeito que vieram.
  2. Le a Tabela 9606 do Censo 2022 e guarda so as linhas de MULHERES do PR (UF e municipios).
  3. Le a DTB do IBGE e guarda os 399 municipios do PR.
Saidas: dados/bronze/*.parquet
"""
import csv
import pandas as pd
import config as C

# ---- 1. SINAN
partes = []
for arq in C.ARQUIVOS_SINAN:
    n_total = 0
    for bloco in pd.read_csv(arq, dtype=str, chunksize=200_000, low_memory=False):
        n_total += len(bloco)
        no_pr = (bloco["SG_UF_OCOR"] == C.UF_PR) | bloco["ID_MN_OCOR"].fillna("").str.startswith(C.UF_PR)
        sub = bloco[no_pr].copy()
        sub["ARQUIVO"] = arq.stem
        partes.append(sub)
    print(f"{arq.name}: {n_total:,} linhas no Brasil")
sinan = pd.concat(partes, ignore_index=True)
sinan.to_parquet(C.BRONZE / "sinan_pr_ocorrencia.parquet", index=False)
print(f"SINAN PR (ocorrencia): {len(sinan):,} registros")

# ---- 2. Censo 2022 (arquivo do SIDRA: 1 linha de titulo, depois cabecalho; notas no final)
linhas = []
with open(C.ARQUIVO_CENSO, encoding="utf-8-sig") as fh:
    leitor = csv.reader(fh)
    next(leitor)
    cab = next(leitor)
    for lin in leitor:
        if (len(lin) >= 9 and lin[1].startswith(C.UF_PR) and lin[4] == "Mulheres"
                and lin[7] == "População residente (Pessoas)"):
            linhas.append(lin[:9])
censo = pd.DataFrame(linhas, columns=["nivel", "cod", "nome", "idade", "sexo", "raca", "ano", "variavel", "valor"])
censo.to_parquet(C.BRONZE / "censo2022_pr_mulheres.parquet", index=False)
print(f"Censo PR mulheres: {len(censo):,} linhas")

# ---- 3. DTB (cabecalho na linha 7 do .xls)
dtb = pd.read_excel(C.ARQUIVO_DTB, skiprows=6, dtype=str)
dtb = dtb[dtb["UF"] == C.UF_PR]
dtb.to_parquet(C.BRONZE / "dtb_pr.parquet", index=False)
print(f"DTB PR: {len(dtb)} municipios")
