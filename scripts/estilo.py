"""Identidade visual unica para todos os graficos e mapas (seaborn + matplotlib).

Dois temas com o mesmo desenho:
  - "escuro": texto branco, fundo transparente -> slides com fundo escuro (padrao pedido para mapas)
  - "claro" : texto cinza-escuro, fundo transparente -> relatorio e slides de fundo claro
Cada funcao de grafico recebe o tema e o arquivo e salva PNG 300 dpi.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap

ROSA = "#D81B60"        # cor principal das series
ROXO = "#6A1B9A"        # destaque (maior valor / categoria em foco)
ROSA_CLARO = "#F48FB1"
CINZA = "#9E9E9E"       # "ignorado / nao identificado / sem dados"
# Rampa sequencial (magnitude): uma progressao rosa -> roxo, clara -> escura
SEQ = LinearSegmentedColormap.from_list("rosa_roxo", ["#FCE4EC", "#F48FB1", "#D81B60", "#8E24AA", "#4A148C"])
# Categoricas para clusters (validadas com scripts/validate_palette.js — ver docs)
CAT = ["#D6336C", "#8E6BE0", "#F47230"]  # 3 clusters; validado (light e dark): ΔE CVD >= 18,7

TEMAS = {
    "escuro": {"texto": "#FFFFFF", "secundario": "#E0E0E0", "grade": "#FFFFFF33", "borda_mapa": "#FFFFFF55"},
    "claro": {"texto": "#212121", "secundario": "#616161", "grade": "#00000022", "borda_mapa": "#FFFFFF"},
}


def aplicar(tema):
    t = TEMAS[tema]
    sns.set_theme(style="white", font="Inter")
    mpl.rcParams.update({
        "figure.facecolor": "none", "axes.facecolor": "none", "savefig.transparent": True,
        "text.color": t["texto"], "axes.labelcolor": t["secundario"], "xtick.color": t["secundario"],
        "ytick.color": t["secundario"], "axes.edgecolor": t["grade"], "axes.titlesize": 15,
        "axes.titleweight": "bold", "axes.labelsize": 11, "xtick.labelsize": 10, "ytick.labelsize": 10,
        "legend.frameon": False, "legend.labelcolor": t["texto"], "axes.spines.top": False,
        "axes.spines.right": False, "font.size": 11, "patch.edgecolor": "none", "patch.force_edgecolor": False,
    })
    return t


def titulo(fig, texto, subtitulo, tema):
    """Titulo (resultado principal) + subtitulo (medida, recorte e periodo).
    Posicao em pontos a partir do topo, para nao sobrepor em figuras de alturas diferentes."""
    from matplotlib.transforms import offset_copy
    t = TEMAS[tema]
    fig.text(0.02, 1, texto, ha="left", va="top", fontsize=16, fontweight="bold", color=t["texto"],
             transform=offset_copy(fig.transFigure, fig, y=-6, units="points"))
    fig.text(0.02, 1, subtitulo, ha="left", va="top", fontsize=11, color=t["secundario"],
             transform=offset_copy(fig.transFigure, fig, y=-30, units="points"))
    fig.subplots_adjust(top=1 - 78 / (fig.get_figheight() * 72))


def nota(fig, texto, tema):
    fig.text(0.02, 0.015, texto, ha="left", fontsize=8.5, color=TEMAS[tema]["secundario"], style="italic")


def salvar(fig, caminho):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(caminho, dpi=300, transparent=True, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def fmt(n, casas=0):
    """Numero no padrao brasileiro: 1.234,5"""
    s = f"{n:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")
