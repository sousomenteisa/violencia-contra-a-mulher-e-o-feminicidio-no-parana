"""ETAPA 3 — GOLD: indicadores prontos para graficos, tabelas e relatorio.

Conceitos usados em todas as tabelas:
  - NOTIFICACAO = uma ficha do SINAN (nao e vitima unica nem incidencia real).
  - MARCACAO    = um "Sim" em um campo de multipla escolha (tipo, meio, vinculo).
    Uma notificacao pode ter varias marcacoes, entao a soma das marcacoes > notificacoes.
  - % das notificacoes = notificacoes com aquela marcacao / total de notificacoes do grupo.
  - Taxa por 10 mil mulheres = notificacoes / populacao feminina do Censo 2022 x 10.000.
"""
import pandas as pd
import config as C

d = pd.read_parquet(C.SILVER / "sinan_mulheres_pr_tratado.parquet")
mun = pd.read_parquet(C.SILVER / "municipios_pr.parquet")
pop_faixa = pd.read_parquet(C.SILVER / "censo_mulheres_pr_faixa.parquet")
pop_raca = pd.read_parquet(C.SILVER / "censo_mulheres_pr_raca.parquet")
POP_PR = int(mun["pop_feminina"].sum())
d22 = d[d.ano_ocor == C.ANO_FOCO]
G = C.GOLD

def salvar(df, nome):
    df.to_csv(G / f"{nome}.csv", index=False, encoding="utf-8-sig")
    return df

# ============ 2. Territorio (2022)
n_mun = d22[d22.municipio_valido == 1].groupby("cod_mun").size().rename("notificacoes")
t = mun.merge(n_mun, on="cod_mun", how="left").fillna({"notificacoes": 0})
t["notificacoes"] = t["notificacoes"].astype(int)
t["taxa_10mil"] = t["notificacoes"] / t["pop_feminina"] * 1e4
t["participacao_pct"] = t["notificacoes"] / len(d22) * 100
t = t.sort_values("notificacoes", ascending=False)
t["ranking"] = range(1, len(t) + 1)
salvar(t, "t2_municipios_2022")
resumo_terr = {
    "notificacoes_2022_total_PR": len(d22),
    "notificacoes_2022_municipio_valido": int(t.notificacoes.sum()),
    "taxa_PR_10mil": len(d22) / POP_PR * 1e4,
    "municipios_com_notificacao": int((t.notificacoes > 0).sum()),
    "participacao_top10_pct": t.head(10).notificacoes.sum() / len(d22) * 100,
    "pop_top10_pct": t.head(10).pop_feminina.sum() / POP_PR * 100,
}

# ============ 3. Evolucao
anual = d.groupby("ano_ocor").size().rename("notificacoes").reset_index()
anual["var_pct_ano_anterior"] = anual.notificacoes.pct_change() * 100
anual["taxa_10mil_pop2022"] = anual.notificacoes / POP_PR * 1e4
anual["media_diaria"] = anual.notificacoes / anual.ano_ocor.map(lambda a: 366 if a % 4 == 0 else 365)
anual["preliminar"] = anual.ano_ocor == C.ANO_PRELIMINAR
salvar(anual, "t3_anual")
dias = pd.date_range("2021-01-01", "2025-12-31")
diario = d.groupby("dt_ocor").size().reindex(dias, fill_value=0).rename_axis("data").rename("notificacoes").reset_index()
diario["media_movel_30d"] = diario.notificacoes.rolling(30, center=True, min_periods=15).mean()
salvar(diario, "t3_diario")
for ano in (2022, 2025):
    m = d[d.ano_ocor == ano].groupby("mes_ocor").size().reindex(range(1, 13), fill_value=0)
    mm = pd.DataFrame({"mes": C.MESES, "notificacoes": m.values})
    mm["pct_ano"] = mm.notificacoes / mm.notificacoes.sum() * 100
    mm["dif_media_mensal_pct"] = (mm.notificacoes / mm.notificacoes.mean() - 1) * 100
    salvar(mm, f"t3_mensal_{ano}")
# atraso de notificacao: quanto de cada ano de ocorrencia foi notificado no ano seguinte ou depois
atraso = d.assign(tardio=d.ano_notific > d.ano_ocor).groupby("ano_ocor")["tardio"].mean().mul(100)
salvar(atraso.rename("pct_notificado_em_ano_posterior").reset_index(), "t3_atraso_notificacao")

# ============ 4. Perfil (2022)
f = d22.groupby("faixa_etaria").size().reindex(C.ORDEM_FAIXAS, fill_value=0).rename("notificacoes").reset_index()
f = f.merge(pop_faixa, on="faixa_etaria", how="left")
f["pct"] = f.notificacoes / len(d22) * 100
f["taxa_10mil"] = f.notificacoes / f.pop_feminina * 1e4
salvar(f, "t4_faixa_etaria_2022")
ordem_raca = ["Branca", "Parda", "Preta", "Indígena", "Amarela", "Ignorado/em branco"]
r = d22.groupby("raca_cor").size().reindex(ordem_raca, fill_value=0).rename("notificacoes").reset_index()
r = r.merge(pop_raca, on="raca_cor", how="left")
r["pct"] = r.notificacoes / len(d22) * 100
r["pct_populacao"] = r.pop_feminina / pop_raca.pop_feminina.sum() * 100
r["taxa_10mil"] = r.notificacoes / r.pop_feminina * 1e4
salvar(r, "t4_raca_cor_2022")

# ============ 5, 6, 7. Multiplas marcacoes (2022)
def frequencias(dic, pref, nome):
    cols = {f"{pref}_{k}": v for k, v in dic.items()}
    n = d22[list(cols)].sum().rename(index=cols).sort_values(ascending=False)
    tab = pd.DataFrame({"categoria": n.index, "marcacoes": n.values})
    tab["pct_notificacoes"] = tab.marcacoes / len(d22) * 100
    tab["pct_marcacoes"] = tab.marcacoes / tab.marcacoes.sum() * 100
    salvar(tab, f"{nome}_frequencia_2022")
    cruz = d22.groupby("faixa_etaria")[list(cols)].mean().mul(100).rename(columns=cols)
    cruz = cruz.reindex(C.ORDEM_FAIXAS)[tab.categoria.tolist()]
    cruz.insert(0, "notificacoes", d22.groupby("faixa_etaria").size().reindex(C.ORDEM_FAIXAS))
    salvar(cruz.reset_index(), f"{nome}_por_faixa_2022")
    pred = cruz.drop(columns="notificacoes").idxmax(axis=1).rename("predominante").to_frame()
    pred["pct"] = cruz.drop(columns="notificacoes").max(axis=1)
    salvar(pred.reset_index(), f"{nome}_predominante_por_faixa_2022")
    return tab

tipos = frequencias(C.TIPOS_VIOLENCIA, "tipo", "t5_tipos")
meios = frequencias(C.MEIOS_AGRESSAO, "meio", "t6_meios")
vinc = frequencias(C.VINCULOS, "vinc", "t7_vinculos")
# acrescenta a linha "Nao identificado" ao ranking de vinculos
ni = int(d22.vinculo_nao_identificado.sum())
vinc = pd.concat([vinc, pd.DataFrame([{"categoria": C.VINCULO_NI, "marcacoes": ni,
                                       "pct_notificacoes": ni / len(d22) * 100, "pct_marcacoes": None}])])
salvar(vinc, "t7_vinculos_frequencia_2022")

grupos = [c for c in d22.columns if c.startswith("grupo_")]
gcols = grupos + ["vinculo_nao_identificado"]
g = d22[gcols].sum().rename(lambda c: c.replace("grupo_", "").replace("vinculo_nao_identificado", C.VINCULO_NI))
g = g.sort_values(ascending=False).rename("notificacoes").rename_axis("grupo").reset_index()
g["pct_notificacoes"] = g.notificacoes / len(d22) * 100
salvar(g, "t7_grupos_vinculo_2022")
gx = d22.groupby("faixa_etaria")[gcols].mean().mul(100).reindex(C.ORDEM_FAIXAS)
gx.columns = [c.replace("grupo_", "").replace("vinculo_nao_identificado", C.VINCULO_NI) for c in gcols]
salvar(gx[g.grupo.tolist()].reset_index(), "t7_grupos_por_faixa_2022")
tcols = {f"tipo_{k}": v for k, v in C.TIPOS_VIOLENCIA.items()}
principais = tipos.categoria.head(5).tolist()
gt = pd.DataFrame({
    tipo: [d22.loc[d22[col] == 1, gc].mean() * 100 for gc in gcols]
    for col, tipo in tcols.items() if tipo in principais}, index=gx.columns)
salvar(gt[principais].reset_index().rename(columns={"index": "grupo"}), "t7_grupos_por_tipo_2022")

# ============ resumo de qualidade
qual = {
    "registros_base_final": len(d),
    "dup_identicas": int(d.flag_dup_identica.sum()),
    "dup_chave": int(d.flag_dup_chave.sum()),
    "dup_chave_2022": int(d22.flag_dup_chave.sum()),
    "municipio_invalido_2022": int((d22.municipio_valido == 0).sum()),
    "idade_nao_identificada_2022": int((d22.faixa_etaria == C.FAIXA_NI).sum()),
    "raca_ignorada_2022_pct": float((d22.raca_cor == "Ignorado/em branco").mean() * 100),
    "les_autop_mantidos_2022": int(d22.flag_les_autop_sem_rel_propri.sum()),
    "media_tipos_por_notif_2022": float(d22.n_tipos.mean()),
    "media_meios_por_notif_2022": float(d22.n_meios.mean()),
    "idade_min_2022": int(d22.idade_anos.min()), "idade_max_2022": int(d22.idade_anos.max()),
    "idade_min_total": int(d.idade_anos.min()), "idade_max_total": int(d.idade_anos.max()),
    "pop_feminina_PR": POP_PR,
}
salvar(pd.DataFrame([{**resumo_terr, **qual}]).T.reset_index().rename(columns={"index": "indicador", 0: "valor"}),
       "t0_resumo")
print(pd.DataFrame([{**resumo_terr, **qual}]).T.to_string())
