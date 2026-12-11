#!/usr/bin/env bash
# Roda o pipeline completo: bronze -> silver -> gold -> clusters -> figuras -> relatorio
set -euo pipefail
cd "$(dirname "$0")/scripts"
for s in 01_bronze_ingestao 02_silver_tratamento 03_gold_indicadores 04_clusters 05_visualizacoes 06_relatorio; do
  echo ">> $s"; python "$s.py"
done
cd ../relatorio
# Converte DOCX -> PDF (requer LibreOffice instalado)
soffice --headless --convert-to pdf relatorio_violencia_mulher_PR.docx fontes_para_slides.docx
