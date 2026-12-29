# Proyecto 01 — Análisis cuantitativo de trading

Portfolio de Estadística / Quantitative Analytics. Incluye un estudio reproducible con 15.000 operaciones sintéticas.

## Qué contiene
- Auditoría de datos y reconciliación financiera.
- Métricas de rendimiento neto, Profit Factor, drawdown, VaR y CVaR.
- Comparaciones entre estrategias, venues y condiciones de mercado.
- Contrastes de Welch con corrección de Holm.
- Regla de selección de venue por coste, estimada en entrenamiento y evaluada fuera de muestra.
- Dashboard HTML interactivo.
- Informe de investigación y fuente Quarto.
- Web estática preparada para GitHub Pages.


## Resultado principal de la optimización
En el test (abril–junio de 2026), la regla de routing reduce los costes estimados en 667,57 unidades sintéticas (16,71% del coste observado). La mejora media es de 0,2576 por operación, con IC bootstrap diario del 95% [0,2332; 0,2845]. El P&L neto sigue siendo negativo.

## Reproducir
```bash
pip install -r requirements.txt
python analysis.py
```

Para renderizar el informe Quarto:
```bash
quarto render report.qmd
```

## Transparencia
Los datos son completamente sintéticos. El test counterfactual supone que todos los venues están disponibles y no modela latencia, cola, capacidad, market impact ni probabilidad de ejecución. La mejora demuestra reducción de costes en esta simulación, no alpha ni rentabilidad real.
