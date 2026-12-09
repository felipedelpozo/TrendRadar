# TrendRadar para España y Europa

Fork de [TrendRadar](https://github.com/sansan0/TrendRadar), basado en la versión 6.12.0. El perfil europeo usa RSS de medios españoles y europeos y fuentes oficiales como el Parlamento Europeo, la Comisión Europea, el BCE y el BEI.

Las fuentes se declaran en [config/europe/config.yaml](config/europe/config.yaml). Los titulares se muestran en el idioma de la fuente. La traducción de la interfaz del informe se activa con `TREND_RADAR_REPORT_LANG=es`. El perfil europeo la activa por defecto y deja la IA y las notificaciones desactivadas.

Para probar la imagen desde la raíz del repositorio:

```bash
docker build -f docker/Dockerfile.europe -t trendradar-europe .
docker run --rm -e RUN_MODE=once -v trendradar-europe-output:/app/output trendradar-europe
```

Para el modo programado, configura `RUN_MODE=cron`, `IMMEDIATE_RUN=true` y `CRON_SCHEDULE`. Mantén `/app/output` en un volumen persistente. El servidor interno de TrendRadar sirve todo ese directorio: si publicas un informe, limita el proxy a `/index.html`.

El perfil europeo puede mostrar un resumen editorial ya generado. El contenedor lee `/app/output/ai-analysis.json` con `generated_at` (ISO 8601 con zona horaria), `rss_analyzed` y los textos de análisis. El informe indica la fecha del resumen. Mostrarlo no requiere credenciales en el contenedor ni activa el análisis en las ejecuciones programadas.

TrendRadar se distribuye bajo la [GPL-3.0](LICENSE).
