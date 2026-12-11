# Critérios de tratamento e decisões do projeto

Este documento registra **todas as decisões** tomadas sobre os dados, com o motivo de cada uma. Os códigos foram conferidos no *Dicionário de Dados SINAN NET 5.0/Patch 5.1 — Violência Interpessoal/Autoprovocada* (`docs/dicionario_sinan_violencia_5_1.pdf`).

## 1. Auditoria inicial (resumo)

| Verificação | Resultado |
|---|---|
| Arquivos SINAN | VIOLBR21 a VIOLBR25: 2.758.418 linhas (Brasil). Mesmas 159 colunas, na mesma ordem, nos 5 anos |
| Agravo / tipo de notificação | 100% Y09 / 100% individual (TP_NOT = 2) |
| Organização dos arquivos | Um arquivo por **ano de notificação** (NU_ANO). Por isso os 5 arquivos são empilhados antes do recorte por ano de ocorrência |
| Ocorrência posterior à notificação | Nenhum caso |
| Atraso de notificação | Mediana de 0 dias; percentil 90 de 23 dias |
| Colunas 100% vazias no PR | 31 (entre elas NDUPLIC, CLASSI_FIN, EVOLUCAO, CONS_SUIC e os antigos ENC_*) |
| Colunas fora do dicionário 5.1 | SEX_PUDOR, PEN_*, REL_SEXUAL, CICL_VID (o dicionário chama de CICL_VID_AUTOR). Não usadas |
| Código fora do dicionário | AUTOR_SEXO = 4 (1 registro). Variável não usada |
| Municípios | Os 399 códigos do SINAN (6 dígitos) existem na DTB e na malha (7 dígitos); DTB × malha = 100% iguais |
| Censo 2022 | Tabela 9606 do SIDRA. Soma das idades simples = total de mulheres do PR (5.867.030) |

## 2. Regras aplicadas (script `02_silver_tratamento.py`)

| # | Regra | Variável | Motivo |
|---|---|---|---|
| R1 | Vítima do sexo feminino | `CS_SEXO = "F"` | Recorte do projeto |
| R2 | Ano de **ocorrência** entre 2021 e 2025 | `DT_OCOR` | As análises temporais priorizam a ocorrência. 1.298 registros com data inválida ou fora do período |
| R3 | Exclui violência autoprovocada **somente** quando `REL_PROPRI = 1` | Campo 61 (relação: própria pessoa) | Decisão tomada após a auditoria. `LES_AUTOP = 1` sem `REL_PROPRI = 1` (1.369 registros) **é mantido** e sinalizado (`flag_les_autop_sem_rel_propri`), porque a maioria tem outro autor marcado. `CIRC_LESAO` não é critério |
| R4 | Idade | `NU_IDADE_N` | 1º dígito 4 = anos; 1/2/3 (horas/dias/meses) = 0 anos; 1º dígito 0 (não existe no dicionário) = **"Não identificada"**. Idade > 110 = não identificada |
| R5 | Vínculo **"Não identificado"** | Campo 61 | Notificação sem nenhum vínculo marcado como "Sim" |
| R6 | Município inválido | `ID_MN_OCOR` nulo ou `410000` | Fica nos totais estaduais e fora de mapas, rankings e clusters |
| R7 | Duplicidades **sinalizadas, não removidas** | `flag_dup_identica`, `flag_dup_chave` | O campo oficial (NDUPLIC) está vazio. Chave: DT_OCOR, DT_NOTIFIC, ANO_NASC, NU_IDADE_N, ID_MN_OCOR, ID_MUNICIP, CS_RACA. Remover os casos sinalizados não muda a ordem do top 10 |
| R8 | 2025 = **dado preliminar** | `dado_preliminar` | Notificações feitas em 2026 ainda não estão na base. Nos gráficos, aparece com nota |

### Fluxo do recorte

| Etapa | Registros |
|---|---|
| Ocorrência no PR (arquivos 2021–2025) | 237.282 |
| Vítimas do sexo feminino | 161.048 |
| (−) Data de ocorrência inválida ou fora de 2021–2025 | 1.298 |
| (−) Autoprovocada (REL_PROPRI = 1) | 44.789 |
| **Base analítica final** | **114.961** |

## 3. Decodificação

Os mapas de códigos ficam em `scripts/config.py` (`RACA`, `TIPOS_VIOLENCIA`, `MEIOS_AGRESSAO`, `VINCULOS`).

- Campos de múltipla marcação (tipos, meios, vínculos): `1 = Sim`, `2 = Não`, `9 = Ignorado`. Só o `1` conta como marcação.
- **Notificação ≠ marcação**: uma ficha pode ter vários tipos, meios e vínculos. Os percentuais usam o total de notificações como denominador e **não somam 100%**.
- Grupos de vínculo (item 7): parceiro íntimo = cônjuge, ex-cônjuge, namorado(a), ex-namorado(a); familiar = pai, mãe, padrasto, madrasta, filho(a), irmão(ã); conhecido = amigos/conhecidos, cuidador(a), patrão/chefe; institucional = relação institucional e policial/agente da lei; desconhecido; outros.

## 4. Indicadores

- **Taxa por 10 mil mulheres** = notificações ÷ população feminina (Censo 2022) × 10.000. A mesma população é usada em todos os anos.
- Faixas etárias: 0–9, 10–14, 15–19, 20–29, 30–39, 40–49, 50–59, 60+.

## 5. Clusters (script `04_clusters.py`)

- Unidade: município com **≥ 20 notificações em 2022** (108 municípios; 90% das notificações). Abaixo disso, um caso muda os percentuais em 5 pontos ou mais.
- 19 variáveis padronizadas (z-score): taxa; % por 5 faixas etárias; % preta ou parda; % raça ignorada; % física, psicológica, sexual e negligência; % força corporal, ameaça e objeto cortante/contundente; % parceiro íntimo, familiar e conhecido/desconhecido; tendência = log((2023+2024+1)/(2021+2022+1)).
- Modelos: K-Means (`n_init=100`, `random_state=42`) e hierárquico Ward, k = 2 a 8. Métricas: Silhouette, Calinski-Harabasz, Davies-Bouldin.
- Regra de escolha: maior Silhouette com k ≥ 3 e nenhum grupo com menos de 3 municípios. Resultado: **K-Means, k = 3** (Silhouette 0,174; k = 2 teve 0,180, mas só separa dois blocos gerais).
- A estrutura é **fraca** (Silhouette < 0,25; ARI K-Means × Ward = 0,39). Os clusters descrevem perfis predominantes, não fronteiras rígidas.

## 6. Limitações a citar sempre

1. Notificação não é vítima única nem incidência real (subnotificação, acesso desigual aos serviços, cultura de notificação).
2. 2025 é preliminar.
3. Setembro e novembro de 2022 têm dias com quase nenhum registro no início do mês, possível falha de registro.
4. Picos em 1º de janeiro podem incluir datas preenchidas por padrão.
5. Raça/cor ignorada em 12,6% (2022).
6. Associação estatística não indica causa.
