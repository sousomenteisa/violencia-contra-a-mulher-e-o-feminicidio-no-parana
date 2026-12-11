"""ETAPA 5 — VISUALIZACOES (PNG 300 dpi, fundo transparente).

Gera cada figura em dois temas: saidas/figuras/escuro (texto branco) e saidas/figuras/claro.
As figuras trazem titulo, subtitulo (medida + recorte + periodo), legenda/unidades e nota
metodologica curta quando necessaria. A FONTE fica fora da imagem, no relatorio e no
arquivo de fontes (como pedido), pronta para copiar e colar no slide.
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import BoundaryNorm, ListedColormap, LinearSegmentedColormap
from matplotlib.patches import Patch
import config as C
import estilo as E

G = C.GOLD
ler = lambda n: pd.read_csv(G / f"{n}.csv", dtype={"cod_mun": str})
mun = ler("t2_municipios_2022")
malha = gpd.read_file(C.ARQUIVO_MALHA)
malha["cod_mun"] = malha["CD_MUN"].str[:6]
malha = malha.merge(mun, on="cod_mun", how="left")
anual, diario = ler("t3_anual"), ler("t3_diario")
diario["data"] = pd.to_datetime(diario["data"])
resumo = ler("t0_resumo").set_index("indicador")["valor"].astype(float)
F = E.fmt


DESLOC = {"Curitiba": (40, 30), "Araucária": (-95, -45), "Pinhais": (40, 30), "Londrina": (25, 20),
          "Castro": (-70, 30)}


def fig_mapa_classes(tema, coluna, limites, rotulos, titulo, subtitulo, legenda, nota, arquivo, anotar=None):
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(11, 7.2))
    cores = [E.SEQ(x) for x in np.linspace(0.08, 1, len(rotulos))]
    classe = pd.cut(malha[coluna], bins=limites, labels=False, include_lowest=True, right=False)
    malha.assign(_cor=[cores[int(c)] if pd.notna(c) else E.CINZA for c in classe]).plot(
        color=malha.assign(_c=classe).apply(lambda r: cores[int(r._c)] if pd.notna(r._c) else E.CINZA, axis=1),
        edgecolor=t["borda_mapa"], linewidth=0.25, ax=ax)
    ax.set_axis_off()
    contagem = classe.value_counts().reindex(range(len(rotulos)), fill_value=0)
    ax.legend(handles=[Patch(facecolor=c, label=f"{r}  ({int(n)} mun.)") for c, r, n in zip(cores, rotulos, contagem)],
              title=legenda, loc="center left", bbox_to_anchor=(1.0, 0.35), fontsize=9.5, title_fontsize=10, labelcolor=t["texto"])
    ax.get_legend().get_title().set_color(t["texto"])
    for nome in (anotar or []):
        lin = malha[malha.municipio == nome].iloc[0]
        p = lin.geometry.representative_point()
        ax.annotate(f"{nome}\n{F(lin[coluna], 0 if coluna == 'notificacoes' else 1)}", (p.x, p.y), xytext=DESLOC.get(nome, (14, 10)),
                    textcoords="offset points", fontsize=9, color=t["texto"], fontweight="bold",
                    arrowprops=dict(arrowstyle="-", color=t["texto"], lw=0.7))
    E.titulo(fig, titulo, subtitulo, tema)
    E.nota(fig, nota, tema)
    E.salvar(fig, C.FIGURAS / tema / arquivo)


def barras_h(tema, df, col, rot, titulo, subtitulo, xlabel, arquivo, texto=None, nota=None, cinza=()):
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(11, 0.5 * len(df) + 1.8))
    cores = [E.CINZA if r in cinza else (E.ROXO if i == 0 else E.ROSA) for i, r in enumerate(df[rot])]
    ax.barh(df[rot], df[col], color=cores, height=0.68)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.grid(axis="x", color=t["grade"], lw=0.6)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0, labelsize=10.5, labelcolor=t["texto"])
    for i, v in enumerate(df[col]):
        ax.text(v + df[col].max() * 0.01, i, texto[i] if texto is not None else F(v, 1),
                va="center", fontsize=9.5, color=t["texto"])
    ax.set_xlim(0, df[col].max() * 1.25)
    E.titulo(fig, titulo, subtitulo, tema)
    if nota:
        E.nota(fig, nota, tema)
    fig.subplots_adjust(bottom=0.14)
    E.salvar(fig, C.FIGURAS / tema / arquivo)


def heatmap(tema, mat, titulo, subtitulo, arquivo, nota, cbar="% das notificações da faixa etária", ylabel="Faixa etária (anos)"):
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(12, 0.55 * len(mat) + 2.6))
    sns.heatmap(mat, cmap=E.SEQ, annot=mat.round(0).astype(int).astype(str) + "%", fmt="", linewidths=2,
                linecolor=(0, 0, 0, 0), vmin=0, vmax=100, ax=ax, annot_kws={"fontsize": 9.5},
                cbar_kws={"label": cbar, "shrink": 0.8})
    for txt, v in zip(ax.texts, mat.values.ravel()):
        txt.set_color("#FFFFFF" if v > 45 else "#212121")
    ax.set_xlabel("")
    ax.set_ylabel(ylabel)
    ax.tick_params(length=0, labelcolor=t["texto"])
    plt.setp(ax.get_xticklabels(), rotation=25, ha="right")
    plt.setp(ax.get_yticklabels(), rotation=0)
    cb = ax.collections[0].colorbar
    cb.ax.yaxis.label.set_color(t["secundario"])
    cb.ax.tick_params(colors=t["secundario"])
    cb.outline.set_visible(False)
    E.titulo(fig, titulo, subtitulo, tema)
    E.nota(fig, nota, tema)
    fig.subplots_adjust(bottom=0.3)
    E.salvar(fig, C.FIGURAS / tema / arquivo)


NOTA_MULTIPLA = "Uma notificação pode ter mais de uma marcação; por isso os percentuais não somam 100%."
SUB22 = "Notificações de violência interpessoal contra mulheres, município de ocorrência no PR, 2022"

for tema in ("escuro", "claro"):
    # ---------------------------------------------------------- 2. Territorio
    top3 = mun.head(3).municipio.tolist()
    fig_mapa_classes(
        tema, "notificacoes", [0, 1, 10, 50, 150, 500, 1e9],
        ["0", "1–9", "10–49", "50–149", "150–499", "500 ou mais"],
        f"10 municípios concentram {F(resumo.participacao_top10_pct, 0)}% das notificações do Paraná",
        "Total de notificações por município de ocorrência — mulheres, violência interpessoal, 2022",
        "Notificações (nº)", f"Exclui {F(resumo.municipio_invalido_2022)} notificações sem município identificado.",
        "01_mapa_notificacoes_2022.png", anotar=top3)
    fig_mapa_classes(
        tema, "taxa_10mil", [0, 1e-9, 10, 20, 40, 80, 1e9],
        ["0", "até 10", "10–20", "20–40", "40–80", "80 ou mais"],
        "As maiores taxas estão fora da capital: Região Metropolitana e interior",
        "Notificações por 10 mil mulheres residentes (Censo 2022) — município de ocorrência, 2022",
        "Taxa por 10 mil mulheres", "Em municípios pequenos, poucos casos mudam muito a taxa: leia com cautela.",
        "02_mapa_taxa_2022.png", anotar=["Araucária", "Pinhais", "Castro"])
    top = mun.head(10).copy()
    barras_h(tema, top, "notificacoes", "municipio",
             "Curitiba lidera em volume; Araucária e Pinhais têm as maiores taxas do top 10",
             "Municípios com mais notificações — mulheres, violência interpessoal, 2022 (taxa por 10 mil mulheres)",
             "Notificações (nº)", "03_ranking_top10_2022.png",
             texto=[f"{F(n)}  |  {F(tx, 1)} por 10 mil" for n, tx in zip(top.notificacoes, top.taxa_10mil)],
             nota=f"Taxa estadual: {F(resumo.taxa_PR_10mil, 1)} notificações por 10 mil mulheres.")

    # ---------------------------------------------------------- 3. Evolucao
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(13, 6))
    ax.plot(diario.data, diario.notificacoes, color=E.ROSA_CLARO, lw=0.6, alpha=0.55, label="Notificações por dia")
    ax.plot(diario.data, diario.media_movel_30d, color=E.ROXO if tema == "claro" else "#CE93D8", lw=2.4,
            label="Média móvel de 30 dias")
    ax.axvspan(pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31"), color=E.CINZA, alpha=0.15, lw=0)
    ymax = diario.notificacoes.max()
    for _, r in anual.iterrows():
        x = pd.Timestamp(f"{int(r.ano_ocor)}-07-01")
        lab = f"{int(r.ano_ocor)}: {F(r.notificacoes)}" + ("*" if r.preliminar else "")
        ax.text(x, ymax * 1.04, lab, ha="center", fontsize=10, fontweight="bold", color=t["texto"])
    ax.set_ylim(0, ymax * 1.12)
    ax.set_ylabel("Notificações por dia (nº)")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.grid(axis="y", color=t["grade"], lw=0.6)
    ax.legend(loc="lower center", ncol=2)
    cres = (anual.set_index("ano_ocor").notificacoes[2024] / anual.set_index("ano_ocor").notificacoes[2021] - 1) * 100
    E.titulo(fig, f"Notificações cresceram {F(cres, 0)}% entre 2021 e 2024 e se mantiveram altas em 2025",
             "Notificações diárias por data de ocorrência — mulheres, violência interpessoal, Paraná, 2021–2025", tema)
    E.nota(fig, "*2025 preliminar (área sombreada): casos notificados em 2026 ainda não estão na base.", tema)
    fig.subplots_adjust(bottom=0.12)
    E.salvar(fig, C.FIGURAS / tema / "04_linha_diaria_2021_2025.png")

    for ano in (2022, 2025):
        mm = ler(f"t3_mensal_{ano}")
        t = E.aplicar(tema)
        fig, ax = plt.subplots(figsize=(12, 5.6))
        imax = mm.notificacoes.idxmax()
        ax.bar(mm.mes, mm.notificacoes, color=[E.ROXO if i == imax else E.ROSA for i in mm.index], width=0.7)
        media = mm.notificacoes.mean()
        ax.axhline(media, color=t["texto"], ls="--", lw=1)
        ax.text(11.45, media, f" média\n {F(media)}", va="center", fontsize=9, color=t["texto"])
        for i, v in enumerate(mm.notificacoes):
            ax.text(i, v + mm.notificacoes.max() * 0.012, F(v), ha="center", fontsize=9.5, color=t["texto"])
        ax.set_ylabel("Notificações (nº)")
        ax.set_ylim(0, mm.notificacoes.max() * 1.12)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="x", length=0, labelcolor=t["texto"], labelsize=11)
        ax.set_yticks([])
        amp = (mm.notificacoes.max() / mm.notificacoes.min() - 1) * 100
        if ano == 2022:
            tit = "Em 2022, agosto, outubro e março lideram; quedas de setembro e novembro exigem cautela"
            nota = "Setembro e novembro têm vários dias com quase nenhum registro no início do mês — possível falha de registro, não redução da violência."
        else:
            tit = "Em 2025, setembro e outubro tiveram os maiores volumes do ano"
            nota = "Dados preliminares: dezembro tende a crescer com notificações feitas em 2026."
        E.titulo(fig, tit, f"Notificações por mês de ocorrência — mulheres, violência interpessoal, Paraná, {ano}"
                 + (" (preliminar)" if ano == 2025 else ""), tema)
        if nota:
            E.nota(fig, nota, tema)
        fig.subplots_adjust(bottom=0.12)
        E.salvar(fig, C.FIGURAS / tema / f"{'05' if ano == 2022 else '06'}_barras_mensal_{ano}.png")

    # ---------------------------------------------------------- 4. Perfil
    for nome, arq, titulo_txt, cat in [
        ("t4_faixa_etaria_2022", "07_faixa_etaria_2022.png",
         "Meninas de 0 a 14 anos somam 37% das notificações; a taxa é maior aos 10–14 anos", "faixa_etaria"),
        ("t4_raca_cor_2022", "08_raca_cor_2022.png",
         "Brancas são maioria em número, mas indígenas e pretas têm as maiores taxas", "raca_cor")]:
        df = ler(nome)
        t = E.aplicar(tema)
        fig, axs = plt.subplots(1, 2, figsize=(13.5, 5.8), gridspec_kw={"wspace": 0.25})
        ni = df[cat].isin([C.FAIXA_NI, "Ignorado/em branco"])
        for ax, col, xl, fmtv in [(axs[0], "pct", "% das notificações", lambda v: f"{F(v, 1)}%"),
                                  (axs[1], "taxa_10mil", "Notificações por 10 mil mulheres", lambda v: F(v, 1))]:
            dd = df if col == "pct" else df[~ni]
            cores = [E.CINZA if c in (C.FAIXA_NI, "Ignorado/em branco", "Não\nident.") else
                     (E.ROXO if v == dd[col].max() else E.ROSA) for c, v in zip(dd[cat], dd[col])]
            if cat == "faixa_etaria":
                dd = dd.assign(**{cat: dd[cat].replace(C.FAIXA_NI, "Não\nident.")})
                ax.bar(dd[cat], dd[col], color=cores, width=0.7)
                for i, v in enumerate(dd[col]):
                    ax.text(i, v + dd[col].max() * 0.015, fmtv(v), ha="center", fontsize=9, color=t["texto"])
                plt.setp(ax.get_xticklabels(), rotation=0, fontsize=9)
                ax.set_xlabel("Faixa etária (anos)")
            else:
                ax.bar(dd[cat], dd[col], color=cores, width=0.7)
                for i, v in enumerate(dd[col]):
                    ax.text(i, v + dd[col].max() * 0.015, fmtv(v), ha="center", fontsize=9, color=t["texto"])
                plt.setp(ax.get_xticklabels(), rotation=20, ha="right", fontsize=9.5)
                ax.set_xlabel("")
            ax.set_title(xl, fontsize=12, color=t["texto"], loc="left")
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)
            ax.tick_params(axis="x", length=0, labelcolor=t["texto"])
            ax.set_ylim(0, dd[col].max() * 1.15)
        E.titulo(fig, titulo_txt, SUB22 + " | taxa com base no Censo 2022", tema)
        E.nota(fig, "Cinza = sem informação. A taxa não é calculada para essa categoria (não há população correspondente).",
               tema)
        fig.subplots_adjust(bottom=0.2)
        E.salvar(fig, C.FIGURAS / tema / arq)

    # ---------------------------------------------------------- 5 e 6. Tipos e meios
    for pref, nome, arq_b, arq_h, tit_b, tit_h, n_cols in [
        ("t5_tipos", "Tipo de violência", "09_tipos_violencia_2022.png", "10_heatmap_idade_tipo_2022.png",
         "Violência física aparece em metade das notificações; a psicológica, em 4 de cada 10",
         "Negligência domina na infância, violência sexual aos 10–14 anos e física na vida adulta", 6),
        ("t6_meios", "Meio de agressão", "11_meios_agressao_2022.png", "12_heatmap_idade_meio_2022.png",
         "Força corporal é o meio mais registrado, seguida por ameaça",
         "Força corporal predomina dos 15 aos 59 anos; na infância, prevalecem 'outros meios'", 7)]:
        fr = ler(f"{pref}_frequencia_2022")
        barras_h(tema, fr, "pct_notificacoes", "categoria", tit_b,
                 f"% das notificações com cada {nome.lower()} marcado — mulheres, violência interpessoal, PR, 2022",
                 "% das notificações", arq_b,
                 texto=[f"{F(p, 1)}%  ({F(n)})" for p, n in zip(fr.pct_notificacoes, fr.marcacoes)],
                 nota=f"{NOTA_MULTIPLA} Total: {F(resumo.notificacoes_2022_total_PR)} notificações e "
                      f"{F(fr.marcacoes.sum())} marcações.")
        cx = ler(f"{pref}_por_faixa_2022").set_index("faixa_etaria").drop(index=C.FAIXA_NI)
        mat = cx.drop(columns="notificacoes").iloc[:, :n_cols]
        mat.index = [f"{i}  (n={F(n)})" for i, n in zip(mat.index, cx.notificacoes)]
        heatmap(tema, mat, tit_h, f"% das notificações de cada faixa etária com o {nome.lower()} — PR, 2022", arq_h,
                NOTA_MULTIPLA + " Faixa sem idade identificada (n=18) omitida.")

    # ---------------------------------------------------------- 7. Vinculos
    v = ler("t7_vinculos_frequencia_2022")
    v = pd.concat([v[v.categoria != C.VINCULO_NI].head(10), v[v.categoria == C.VINCULO_NI]])
    barras_h(tema, v, "pct_notificacoes", "categoria",
             "Mãe e cônjuge são os prováveis autores mais frequentes, cada um em 1 de cada 5 notificações",
             "% das notificações por vínculo do provável autor com a vítima (10 mais frequentes) — PR, 2022",
             "% das notificações", "13_vinculos_2022.png",
             texto=[f"{F(p, 1)}%  ({F(n)})" for p, n in zip(v.pct_notificacoes, v.marcacoes)],
             nota=NOTA_MULTIPLA + " 'Não identificado' = nenhum vínculo marcado.", cinza=(C.VINCULO_NI,))
    ordem_g = ["Parceiro íntimo (atual ou ex)", "Familiar", "Conhecido(a)", "Desconhecido(a)",
               "Institucional/agente da lei", "Outros", C.VINCULO_NI]
    gx = ler("t7_grupos_por_faixa_2022").set_index("faixa_etaria").drop(index=C.FAIXA_NI)
    gx = gx[ordem_g]
    heatmap(tema, gx, "Parceiros íntimos predominam dos 20 aos 59 anos; familiares, na infância e após os 60",
            "% das notificações de cada faixa etária, por grupo de vínculo do provável autor — PR, 2022",
            "14_heatmap_idade_vinculo_2022.png",
            NOTA_MULTIPLA + " Parceiro íntimo = cônjuge, ex-cônjuge, namorado(a) e ex-namorado(a).")
    gt = ler("t7_grupos_por_tipo_2022").set_index("grupo").T[ordem_g]
    heatmap(tema, gt, "Parceiros íntimos aparecem em mais da metade das violências física e psicológica",
            "% das notificações de cada tipo de violência, por grupo de vínculo do provável autor — PR, 2022",
            "15_heatmap_tipo_vinculo_2022.png", NOTA_MULTIPLA, cbar="% das notificações do tipo de violência",
            ylabel="Tipo de violência")
    ax_fix = None

    # ---------------------------------------------------------- 8. Clusters
    cl = ler("t8_municipios_cluster")
    esc = ler("t8_escolha").iloc[0]
    nomes_cl = {1: "Cluster 1 — taxa alta, violência psicológica e ameaça",
                2: "Cluster 2 — adultas, violência física por parceiro",
                3: "Cluster 3 — crianças e adolescentes, negligência e violência sexual"}
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(11, 7.2))
    mm = malha.merge(cl[["cod_mun", "cluster"]], on="cod_mun", how="left")
    mm["cor"] = mm.cluster.map(lambda c: E.CAT[int(c) - 1] if pd.notna(c) else "#BDBDBD55")
    mm.plot(color=mm.cor, edgecolor=t["borda_mapa"], linewidth=0.25, ax=ax)
    ax.set_axis_off()
    hs = [Patch(facecolor=E.CAT[i - 1], label=f"{nomes_cl[i]} ({(cl.cluster == i).sum()} mun.)") for i in (1, 2, 3)]
    hs.append(Patch(facecolor="#BDBDBD55", label=f"Menos de {C.MIN_NOTIF_CLUSTER} notificações (fora da análise)"))
    ax.legend(handles=hs, loc="center left", bbox_to_anchor=(1.0, 0.35), fontsize=9.5, labelcolor=t["texto"])
    E.titulo(fig, "Três perfis de municípios emergem dos dados, com fronteiras pouco nítidas",
             f"Agrupamento K-Means (k=3) de {int(esc.municipios)} municípios por taxa, perfil das vítimas, tipos, meios, "
             f"vínculos e tendência — PR, 2022", tema)
    E.nota(fig, f"Silhouette = {F(ler('t8_metricas_clusters').query('escolhido').silhouette.iloc[0], 2)} (estrutura fraca): "
                f"os grupos indicam tendências, não divisões rígidas.", tema)
    E.salvar(fig, C.FIGURAS / tema / "16_mapa_clusters_2022.png")

    z = ler("t8_zscore_clusters").set_index("Unnamed: 0").T
    z.columns = [f"Cluster {i}" for i in (1, 2, 3)]
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(10, 9))
    div = LinearSegmentedColormap.from_list("div", ["#4A148C", "#9C7FB8", "#E0E0E0", "#EC80A8", "#AD1457"])
    sns.heatmap(z, cmap=div, center=0, vmin=-1.2, vmax=1.2, annot=z.round(1), fmt="", linewidths=2,
                linecolor=(0, 0, 0, 0), ax=ax, cbar_kws={"label": "Desvio em relação à média (z-score)", "shrink": 0.7})
    for txt, val in zip(ax.texts, z.values.ravel()):
        txt.set_color("#FFFFFF" if abs(val) > 0.6 else "#212121")
        txt.set_text(F(round(val, 1) + 0.0, 1))
    ax.tick_params(length=0, labelcolor=t["texto"])
    ax.set_ylabel("")
    cb = ax.collections[0].colorbar
    cb.ax.yaxis.label.set_color(t["secundario"])
    cb.ax.tick_params(colors=t["secundario"])
    cb.outline.set_visible(False)
    E.titulo(fig, "O que diferencia cada cluster",
             "Média padronizada de cada variável por cluster (rosa = acima da média; roxo = abaixo) — PR, 2022", tema)
    E.salvar(fig, C.FIGURAS / tema / "17_perfil_clusters_2022.png")

    met = ler("t8_metricas_clusters")
    t = E.aplicar(tema)
    fig, ax = plt.subplots(figsize=(10, 5))
    for alg, cor, mk in [("K-Means", E.ROSA, "o"), ("Hierárquico (Ward)", "#8E6BE0", "s")]:
        s = met[met.algoritmo == alg]
        ax.plot(s.k, s.silhouette, color=cor, lw=2, marker=mk, ms=8, label=alg)
    e = met[met.escolhido].iloc[0]
    ax.annotate("escolhido", (e.k, e.silhouette), xytext=(15, 15), textcoords="offset points", color=t["texto"],
                fontsize=10, arrowprops=dict(arrowstyle="-", color=t["texto"]))
    ax.set_xlabel("Número de clusters (k)")
    ax.set_ylabel("Silhouette Score")
    ax.grid(axis="y", color=t["grade"], lw=0.6)
    ax.legend()
    E.titulo(fig, "K-Means supera o hierárquico na maioria dos k; a separação é fraca nos dois",
             f"Silhouette Score por número de clusters — {int(esc.municipios)} municípios, PR, 2022", tema)
    E.nota(fig, "k=2 foi descartado por separar apenas dois blocos gerais; escolha entre k=3 e k=8 pelo maior Silhouette.",
           tema)
    fig.subplots_adjust(bottom=0.17)
    E.salvar(fig, C.FIGURAS / tema / "18_metricas_clusters.png")

print("Figuras geradas:", sorted(p.name for p in (C.FIGURAS / "claro").glob("*.png")))
