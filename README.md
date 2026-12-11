# Violência contra a mulher no Paraná — SINAN 2021–2025

Análise epidemiológica e territorial das notificações de **violência interpessoal contra mulheres** no Paraná. As bases são o SINAN (2021–2025) e o Censo Demográfico 2022, e o produto final serve a uma apresentação executiva de 6 minutos.

> **Como ler os dados:** notificação não é vítima única nem incidência real. Os números refletem também o acesso aos serviços e a capacidade de notificar de cada município. Os dados de 2025 são preliminares.

## Principais resultados

- As notificações subiram de 15.815 (2021) para 28.164 (2024), alta de 78%. Em 2025 (preliminar) ficaram estáveis: −1,0% de janeiro a novembro, frente ao mesmo período de 2024.
- Em 2022 foram 18.437 notificações, ou 31,4 por 10 mil mulheres. Dez municípios concentram 50% delas.
- Meninas de 0 a 14 anos somam 37% das notificações. A taxa mais alta é na faixa de 10–14 anos (71,8 por 10 mil).
- Parceiros íntimos aparecem em 35% das notificações e familiares em 38%. O autor muda com o ciclo de vida.
- O agrupamento dos municípios mostra três perfis, mas a separação entre eles é fraca (Silhouette 0,17).

## Estrutura

```
violencia-mulher-pr/
├── dados/
│   ├── bronze/            # dados como recebidos (recorte PR) — NÃO versionado
│   │   └── originais/     # coloque aqui os arquivos baixados (ver abaixo)
│   ├── silver/            # dados limpos, decodificados e sinalizados — NÃO versionado
│   └── gold/              # tabelas agregadas prontas para gráficos e relatório (versionado)
├── scripts/
│   ├── config.py                 # caminhos, recortes e mapas de códigos do dicionário
│   ├── estilo.py                 # identidade visual (seaborn, rosa/roxo, fundo transparente)
│   ├── 01_bronze_ingestao.py     # lê CSVs nacionais em blocos e separa o PR
│   ├── 02_silver_tratamento.py   # recorte, exclusões, decodificação, flags
│   ├── 03_gold_indicadores.py    # taxas, rankings, séries, cruzamentos
│   ├── 04_clusters.py            # K-Means × hierárquico, métricas, perfis
│   ├── 05_visualizacoes.py       # 18 figuras × 2 temas (escuro/claro)
│   └── 06_relatorio.py           # relatório e fontes em DOCX
├── saidas/figuras/{escuro,claro}/  # PNG 300 dpi, fundo transparente
├── relatorio/              # relatório (DOCX/PDF) e fontes para slides (DOCX/PDF)
├── docs/
│   ├── criterios_tratamento.md     # auditoria + todas as decisões
│   └── dicionario_sinan_violencia_5_1.pdf
├── requirements.txt
└── executar_tudo.sh
```

## Dados de entrada (`dados/bronze/originais/`)

| Arquivo | Origem |
|---|---|
| `VIOLBR21.csv` … `VIOLBR25.csv` | DATASUS/SINAN — Violência interpessoal/autoprovocada (CSV nacional por ano de notificação) |
| `censo2022_tabela9606.csv` | IBGE/SIDRA — Tabela 9606 (população residente por cor ou raça, sexo e idade), níveis UF e município |
| `RELATORIO_DTB_BRASIL_MUNICIPIO.xls` | IBGE — Divisão Territorial Brasileira |
| `malha/PR_Municipios_2025.*` | IBGE — Malha municipal digital 2025 (shapefile) |

## Como executar

```bash
pip install -r requirements.txt
bash executar_tudo.sh      # ~5 min; roda os scripts 01 a 06 e gera os PDFs
```

Cada script pode rodar sozinho, na ordem. Todos leem só a camada anterior: bronze → silver → gold → figuras/relatório.

## Decisões principais (detalhes em `docs/criterios_tratamento.md`)

- **Território:** município de ocorrência. **Tempo:** data de ocorrência.
- **Exclusão:** violência autoprovocada só quando `REL_PROPRI = 1`.
- **Categorias "não identificado":** vínculo sem nenhuma marcação; idade com unidade "0".
- **Duplicidades:** sinalizadas, nunca removidas.
- **Múltipla marcação:** os percentuais usam as notificações como denominador e por isso não somam 100%.

## Limitações

Subnotificação; diferenças de acesso e de notificação entre municípios; 2025 preliminar; possíveis falhas de registro em set/nov de 2022; 12,6% de raça/cor ignorada. Associação não indica causa.
