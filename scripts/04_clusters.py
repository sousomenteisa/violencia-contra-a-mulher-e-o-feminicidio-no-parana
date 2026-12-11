"""ETAPA 4 — CLUSTERS NAO SUPERVISIONADOS (municipios, 2022).

Passos:
  1. Monta uma linha por municipio com >= MIN_NOTIF_CLUSTER notificacoes em 2022
     (abaixo disso os percentuais ficam instaveis: 1 caso muda 5 p.p. ou mais).
  2. Variaveis (todas em %, exceto taxa e tendencia):
       taxa por 10 mil mulheres | faixas etarias | cor ou raca | tipos | meios | vinculos | tendencia anual
  3. Padroniza (z-score) e testa K-Means e Hierarquico (Ward) com k = 2..8.
  4. Compara Silhouette (maior = melhor), Calinski-Harabasz (maior) e Davies-Bouldin (menor).
  5. Escolhe o modelo de maior Silhouette entre k = 3..8 (k = 2 e registrado, mas costuma
     separar so "atipico vs resto"; a escolha e documentada na tabela de metricas).
Nenhum grupo e definido antes: so k e escolhido pelas metricas.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler
import config as C

d = pd.read_parquet(C.SILVER / "sinan_mulheres_pr_tratado.parquet")
d = d[d.municipio_valido == 1]
mun = pd.read_csv(C.GOLD / "t2_municipios_2022.csv", dtype={"cod_mun": str})
d22 = d[d.ano_ocor == C.ANO_FOCO]

g = d22.groupby("cod_mun")
X = pd.DataFrame(index=mun.set_index("cod_mun").index)
X["Taxa por 10 mil mulheres"] = mun.set_index("cod_mun")["taxa_10mil"]
faixas = {"% 0–9 anos": ["0–9"], "% 10–19 anos": ["10–14", "15–19"], "% 20–39 anos": ["20–29", "30–39"],
          "% 40–59 anos": ["40–49", "50–59"], "% 60+ anos": ["60+"]}
for nome, fx in faixas.items():
    X[nome] = g["faixa_etaria"].apply(lambda s: s.isin(fx).mean() * 100)
X["% preta ou parda"] = g["raca_cor"].apply(lambda s: s.isin(["Preta", "Parda"]).mean() * 100)
X["% raça ignorada"] = g["raca_cor"].apply(lambda s: (s == "Ignorado/em branco").mean() * 100)
for col, rot in [("VIOL_FISIC", "Física"), ("VIOL_PSICO", "Psicológica"), ("VIOL_SEXU", "Sexual"),
                 ("VIOL_NEGLI", "Negligência")]:
    X[f"% {rot}"] = g[f"tipo_{col}"].mean() * 100
X["% Força corporal"] = g["meio_AG_FORCA"].mean() * 100
X["% Ameaça"] = g["meio_AG_AMEACA"].mean() * 100
X["% Objeto cortante/contundente"] = d22[["meio_AG_CORTE", "meio_AG_OBJETO"]].max(axis=1).groupby(d22.cod_mun).mean() * 100
X["% Parceiro íntimo"] = g["grupo_Parceiro íntimo (atual ou ex)"].mean() * 100
X["% Familiar"] = g["grupo_Familiar"].mean() * 100
X["% Conhecido/desconhecido"] = d22[["grupo_Conhecido(a)", "grupo_Desconhecido(a)"]].max(axis=1).groupby(d22.cod_mun).mean() * 100
# Tendencia: razao (2023+2024)/(2021+2022) em log. 2025 fica fora por ser preliminar.
ano = d.groupby(["cod_mun", "ano_ocor"]).size().unstack(fill_value=0)
X["Tendência 2023–24 vs 2021–22 (log)"] = np.log((ano[2023] + ano[2024] + 1) / (ano[2021] + ano[2022] + 1))

elegiveis = mun.loc[mun.notificacoes >= C.MIN_NOTIF_CLUSTER, "cod_mun"]
X = X.loc[elegiveis].astype(float)
assert X.notna().all().all()
Z = StandardScaler().fit_transform(X)

linhas, rotulos = [], {}
for k in range(2, 9):
    for nome, modelo in [("K-Means", KMeans(n_clusters=k, n_init=100, random_state=42)),
                         ("Hierárquico (Ward)", AgglomerativeClustering(n_clusters=k, linkage="ward"))]:
        lab = modelo.fit_predict(Z)
        rotulos[(nome, k)] = lab
        tam = np.bincount(lab)
        linhas.append({"algoritmo": nome, "k": k, "silhouette": silhouette_score(Z, lab),
                       "calinski_harabasz": calinski_harabasz_score(Z, lab),
                       "davies_bouldin": davies_bouldin_score(Z, lab),
                       "menor_grupo": int(tam.min()), "maior_grupo": int(tam.max())})
met = pd.DataFrame(linhas)
cand = met[(met.k >= 3) & (met.menor_grupo >= 3)].sort_values("silhouette", ascending=False)
melhor = cand.iloc[0]
alg, k = melhor.algoritmo, int(melhor.k)
outro = "Hierárquico (Ward)" if alg == "K-Means" else "K-Means"
ari = adjusted_rand_score(rotulos[(alg, k)], rotulos[(outro, k)])
met["escolhido"] = (met.algoritmo == alg) & (met.k == k)
met.to_csv(C.GOLD / "t8_metricas_clusters.csv", index=False, encoding="utf-8-sig")
print(met.round(3).to_string())
print(f"\nEscolhido: {alg}, k={k} | concordancia com {outro} (ARI) = {ari:.2f}")

# Renumera clusters por taxa media (1 = maior taxa) para leitura estavel
lab = pd.Series(rotulos[(alg, k)], index=X.index)
ordem = X.groupby(lab)["Taxa por 10 mil mulheres"].mean().sort_values(ascending=False).index
lab = lab.map({c: i + 1 for i, c in enumerate(ordem)})

perfil = X.groupby(lab).mean()
perfil.insert(0, "municipios", lab.value_counts().sort_index())
perfil.insert(1, "notificacoes_2022", mun.set_index("cod_mun").loc[X.index, "notificacoes"].groupby(lab).sum())
geral = X.mean().rename("Média dos municípios")
perfil.index = [f"Cluster {i}" for i in perfil.index]
perfil = pd.concat([perfil, geral.to_frame().T])
perfil.to_csv(C.GOLD / "t8_perfil_clusters.csv", encoding="utf-8-sig")
# z-score medio por cluster: o que diferencia cada grupo
zmed = pd.DataFrame(Z, index=X.index, columns=X.columns).groupby(lab).mean()
zmed.index = [f"Cluster {i}" for i in zmed.index]
zmed.to_csv(C.GOLD / "t8_zscore_clusters.csv", encoding="utf-8-sig")

pcs = PCA(n_components=2, random_state=42).fit(Z)
coords = pcs.transform(Z)
out = mun.set_index("cod_mun").loc[X.index, ["municipio", "notificacoes", "pop_feminina"]].copy()
out["cluster"] = lab
out["pc1"], out["pc2"] = coords[:, 0], coords[:, 1]
out = out.join(X).reset_index()
out.to_csv(C.GOLD / "t8_municipios_cluster.csv", index=False, encoding="utf-8-sig")
pd.DataFrame([{"algoritmo": alg, "k": k, "ari_outro_algoritmo": ari, "algoritmo_comparado": outro,
               "pca_var_explicada": pcs.explained_variance_ratio_.sum(), "municipios": len(X),
               "notif_cobertas_pct": out.notificacoes.sum() / mun.notificacoes.sum() * 100}]
             ).to_csv(C.GOLD / "t8_escolha.csv", index=False)
print(perfil.round(1).T.to_string())
print(zmed.round(2).T.to_string())
for c in sorted(out.cluster.unique()):
    print(c, out[out.cluster == c].sort_values("notificacoes", ascending=False).municipio.head(12).tolist())
