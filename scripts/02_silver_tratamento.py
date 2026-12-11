"""ETAPA 2 — SILVER: limpeza, recorte, decodificacao e sinalizacoes.

Regras aplicadas (detalhes em docs/criterios_tratamento.md):
  R1  Vitima do sexo feminino (CS_SEXO = "F").
  R2  Ano de OCORRENCIA (DT_OCOR) entre 2021 e 2025. Ano de notificacao e mantido so como apoio.
  R3  Exclusao de violencia autoprovocada: REL_PROPRI = "1" (provavel autor = propria pessoa).
      LES_AUTOP e CIRC_LESAO NAO excluem sozinhos (decisao do projeto apos a auditoria).
  R4  Idade: NU_IDADE_N com 1o digito 4 = anos; 1, 2 ou 3 (horas/dias/meses) = 0 anos;
      1o digito 0 (fora do dicionario) = "Nao identificada".
  R5  Vinculo: notificacao sem nenhum campo 61 marcado "1" -> "Nao identificado".
  R6  Municipio nulo ou 410000 -> fica no total estadual, fora das analises municipais.
  R7  Possiveis duplicidades sao SINALIZADAS, nunca removidas.
"""
import numpy as np
import pandas as pd
import config as C

d = pd.read_parquet(C.BRONZE / "sinan_pr_ocorrencia.parquet")
fluxo = [("Registros com ocorrência no PR (arquivos 2021–2025)", len(d))]

# R1
d = d[d["CS_SEXO"] == "F"].copy()
fluxo.append(("Vítimas do sexo feminino", len(d)))

# R2
d["dt_ocor"] = pd.to_datetime(d["DT_OCOR"], errors="coerce")
d["dt_notific"] = pd.to_datetime(d["DT_NOTIFIC"], errors="coerce")
d["ano_ocor"] = d["dt_ocor"].dt.year
d["ano_notific"] = d["dt_notific"].dt.year
fora = ~d["ano_ocor"].isin(C.ANOS)
fluxo.append(("(-) Data de ocorrência inválida ou fora de 2021–2025", int(fora.sum())))
d = d[~fora].copy()
d["ano_ocor"] = d["ano_ocor"].astype(int)
d["mes_ocor"] = d["dt_ocor"].dt.month
d["atraso_dias"] = (d["dt_notific"] - d["dt_ocor"]).dt.days

# R3
auto = d["REL_PROPRI"] == "1"
fluxo.append(("(-) Autoprovocada (REL_PROPRI = 1)", int(auto.sum())))
d = d[~auto].copy()
fluxo.append(("Base analítica final (violência interpessoal)", len(d)))

# R4
unid = d["NU_IDADE_N"].str[0]
valor = pd.to_numeric(d["NU_IDADE_N"].str[1:], errors="coerce")
d["idade_anos"] = np.select([unid == "4", unid.isin(["1", "2", "3"])], [valor, 0], default=np.nan)
d.loc[d["idade_anos"] > 110, "idade_anos"] = np.nan
d["faixa_etaria"] = C.FAIXA_NI
for ini, fim, rot in C.FAIXAS:
    d.loc[d["idade_anos"].between(ini, fim), "faixa_etaria"] = rot

# Raca/cor
d["raca_cor"] = d["CS_RACA"].map(C.RACA).fillna("Ignorado/em branco")

# Tipos, meios e vinculos: 1 = marcado; 2, 9 ou vazio = nao marcado
for dic, pref in [(C.TIPOS_VIOLENCIA, "tipo"), (C.MEIOS_AGRESSAO, "meio"), (C.VINCULOS, "vinc")]:
    for col in dic:
        d[f"{pref}_{col}"] = (d[col] == "1").astype("int8")
vcols = [f"vinc_{c}" for c in C.VINCULOS]
d["vinculo_nao_identificado"] = (d[vcols].sum(axis=1) == 0).astype("int8")
for grupo in sorted(set(C.GRUPO_VINCULO.values())):
    cols = [f"vinc_{c}" for c, g in C.GRUPO_VINCULO.items() if g == grupo]
    d[f"grupo_{grupo}"] = (d[cols].max(axis=1)).astype("int8")
d["n_tipos"] = d[[f"tipo_{c}" for c in C.TIPOS_VIOLENCIA]].sum(axis=1)
d["n_meios"] = d[[f"meio_{c}" for c in C.MEIOS_AGRESSAO]].sum(axis=1)

# R6
d["cod_mun"] = d["ID_MN_OCOR"]
d["municipio_valido"] = (d["cod_mun"].notna() & (d["cod_mun"] != C.COD_MUN_GENERICO)).astype("int8")

# Sinalizacao de inconsistencias pontuais
d["flag_les_autop_sem_rel_propri"] = (d["LES_AUTOP"] == "1").astype("int8")
d["flag_idade_unidade_invalida"] = (unid == "0").astype("int8")

# R7
chave = ["DT_OCOR", "DT_NOTIFIC", "ANO_NASC", "NU_IDADE_N", "ID_MN_OCOR", "ID_MUNICIP", "CS_RACA"]
d["flag_dup_identica"] = d.drop(columns=["ARQUIVO"]).duplicated(keep="first").astype("int8")
d["flag_dup_chave"] = d.duplicated(subset=chave, keep="first").astype("int8")
d["dado_preliminar"] = (d["ano_ocor"] == C.ANO_PRELIMINAR).astype("int8")

d.to_parquet(C.SILVER / "sinan_mulheres_pr_tratado.parquet", index=False)
pd.DataFrame(fluxo, columns=["etapa", "registros"]).to_csv(C.SILVER / "fluxo_recorte.csv", index=False)
print(pd.DataFrame(fluxo).to_string(index=False, header=False))

# ---------------------------------------------------------------- Censo 2022 (mulheres)
c = pd.read_parquet(C.BRONZE / "censo2022_pr_mulheres.parquet")
c["valor"] = pd.to_numeric(c["valor"].replace("-", "0"))
c["cod6"] = c["cod"].str[:6]
mun = c[(c.nivel == "MU") & (c.idade == "Total") & (c.raca == "Total")][["cod6", "valor"]]
mun.columns = ["cod_mun", "pop_feminina"]
mun.to_parquet(C.SILVER / "censo_mulheres_municipio.parquet", index=False)

uf = c[c.nivel == "UF"].copy()
def idade_simples(txt):
    if txt == "Menos de 1 ano":
        return 0
    if txt == "100 anos ou mais":
        return 100
    if txt.endswith(" anos") and " a " not in txt:
        return int(txt.split()[0])
    if txt == "1 ano":
        return 1
    return np.nan
uf["idade_anos"] = uf["idade"].map(idade_simples)
uf = uf[uf.idade_anos.notna() & (uf.raca == "Total")]
uf["faixa_etaria"] = None
for ini, fim, rot in C.FAIXAS:
    uf.loc[uf.idade_anos.between(ini, fim), "faixa_etaria"] = rot
faixa = uf.groupby("faixa_etaria", as_index=False)["valor"].sum().rename(columns={"valor": "pop_feminina"})
faixa.to_parquet(C.SILVER / "censo_mulheres_pr_faixa.parquet", index=False)
raca = c[(c.nivel == "UF") & (c.idade == "Total") & (c.raca != "Total")][["raca", "valor"]]
raca.columns = ["raca_cor", "pop_feminina"]
raca.to_parquet(C.SILVER / "censo_mulheres_pr_raca.parquet", index=False)
total_uf = int(c[(c.nivel == "UF") & (c.idade == "Total") & (c.raca == "Total")]["valor"].iloc[0])
print(f"\nCenso: {len(mun)} municipios | mulheres PR = {total_uf:,} | soma faixas = {faixa.pop_feminina.sum():,} "
      f"| soma racas = {raca.pop_feminina.sum():,}")

# ---------------------------------------------------------------- municipios
dtb = pd.read_parquet(C.BRONZE / "dtb_pr.parquet")
m = pd.DataFrame({"cod_mun7": dtb["Código Município Completo"], "municipio": dtb["Nome_Município"],
                  "regiao_intermediaria": dtb["Nome Região Geográfica Intermediária"]})
m["cod_mun"] = m["cod_mun7"].str[:6]
m = m.merge(mun, on="cod_mun", how="left")
assert m["pop_feminina"].notna().all(), "municipio sem populacao no Censo"
m.to_parquet(C.SILVER / "municipios_pr.parquet", index=False)
sem_par = set(d.loc[d.municipio_valido == 1, "cod_mun"]) - set(m.cod_mun)
print("codigos SINAN validos sem par na DTB:", sem_par or "nenhum")
