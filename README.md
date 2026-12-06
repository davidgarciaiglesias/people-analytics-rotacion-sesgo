# People analytics en una empresa simulada: modelo JD-R, psicometría y supervivencia

Proyecto académico de **people analytics** con simulaciones sintéticas del modelo JD-R y auditoría de equidad en evaluaciones de desempeño. Simulo una empresa ficticia (*Atlántica Contact*, un centro de atención al cliente con 1.500 empleados seguidos durante 24 meses) y compruebo si los análisis recuperan las relaciones que programé.

## Pregunta del proyecto

> A partir de cuestionarios con error de medida, ¿pueden recuperarse las relaciones del modelo Demandas-Recursos Laborales (JD-R) con burnout, engagement y rotación? ¿Con qué precisión puede un algoritmo sencillo identificar a quienes mejor rinden usando las notas de los supervisores?

Como los datos los genero yo, **conozco la verdad** y puedo comprobar cuánto se acercan los análisis a ella.

## El modelo simulado

```mermaid
flowchart LR
    DEP[Departamento] --> D
    DEP --> A
    D[Demandas laborales] -->|+| B[Burnout]
    A[Autonomía] -->|−| B
    A -->|+| E[Engagement]
    B -->|−| E
    B -->|−| R[Rendimiento real]
    E -->|+| R
    B -->|más riesgo| S[Salida de la empresa]
    E -->|menos riesgo| S
    R --> N[Nota del supervisor]
    G[Género] -->|− en V2| N
    J[Jornada reducida] -->|− en V2| N
```

- **Demandas, autonomía, burnout y engagement** se miden con cuestionarios tipo Likert de 4-5 ítems (con error de medida).
- **El rendimiento real** nunca se entrega al analista: se guarda aparte para validar.
- **La nota del supervisor** (1-5) parte del rendimiento real más ruido; en V2 añade penalizaciones controladas por género y jornada reducida.
- **La rotación** se simula con un modelo de riesgos proporcionales, con censura a los 24 meses.
- Versión simplificada del diseño original: no incluye el apoyo del supervisor.

## Resultados de la versión inicial (V1, sin sesgo)

| Qué se comprueba | Valor programado | Valor recuperado |
|---|---|---|
| Fiabilidad de las escalas (alfa de Cronbach) | n/a (cargas 0,70-0,75) | 0,77 - 0,85 |
| Demandas → burnout (coef. estandarizado) | +0,55 | **+0,43** (IC 95 %: 0,39 a 0,47) |
| Autonomía → burnout (coef. estandarizado) | −0,38 | **−0,30** (IC 95 %: −0,34 a −0,25) |
| Burnout → riesgo de salida (HR por DT) | 1,65 | **1,64** (IC 95 %: 1,50 a 1,79) |
| Engagement → riesgo de salida (HR por DT) | 0,67 | **0,68** (IC 95 %: 0,62 a 0,74) |
| Algoritmo de "alto potencial" (AUC frente a las notas) | n/a | 0,70 |
| Seleccionados que son realmente top (azar ≈ 30 %) | n/a | 52 % |

Los efectos sobre el burnout salen algo más bajos que los programados por la **atenuación debida al error de medida**. El script reproducible de V1 es [`src/atlantica_contact_completo.py`](src/atlantica_contact_completo.py); sus dependencias están en `requirements.txt`.

## Estructura del repositorio

```
app.py      servidor local de la aplicación visual
src/        simulación V1 y V2, análisis de réplicas, auditoría CSV y panel
tests/      pruebas de reproducibilidad, separación y métricas
docs/       diseño, informe y guía detallada de la aplicación local
data/       plantilla CSV vacía y ejemplo ficticio para probar la auditoría
reports/    análisis con penalizaciones, referencia sin sesgo y particiones fijas, con figuras SVG
```

## Versión 2.0: auditoría simulada de sesgo

El simulador controla por separado la penalización directa a mujeres (`0,30`) y la asociada a jornada reducida (`0,20`). El rendimiento real no depende del género ni de la jornada. Se comparan modelos logísticos entrenados para detectar las valoraciones altas del supervisor, con y sin género, y un escenario hipotético que sustituye la nota por una rúbrica estructurada simulada.

Se generaron 300 empresas sintéticas nuevas (semillas `2026`–`2325`), con una partición estratificada 70/30 por réplica. La tabla muestra medianas [percentiles 2,5–97,5] entre réplicas; estos rangos describen la variación del simulador, no son intervalos de confianza para empresas reales. Cada réplica evalúa 450 personas y compara selecciones con el 30 % superior del rendimiento real **oculto**, que nunca se usa para entrenar:

| Modelo | AUC rendimiento oculto | Razón selección género | Oportunidad mujeres − hombres | Razón selección jornada | Oportunidad reducida − completa |
|---|---:|---:|---:|---:|---:|
| Notas, sin género | 0,715 [0,652–0,766] | 0,889 [0,689–0,994] | −0,040 [−0,196–0,139] | 0,499 [0,174–0,933] | −0,231 [−0,457–0,099] |
| Notas, con género | 0,708 [0,644–0,758] | 0,532 [0,301–0,796] | −0,245 [−0,447–−0,050] | 0,506 [0,178–0,967] | −0,224 [−0,457–0,092] |
| Rúbrica simulada, sin género | 0,716 [0,652–0,767] | 0,902 [0,709–0,994] | −0,002 [−0,155–0,165] | 0,812 [0,506–0,990] | 0,000 [−0,257–0,278] |

La razón de selección es la tasa menor dividida por la mayor; 1 significa tasas iguales. La oportunidad se expresa como diferencia con signo entre grupos de alto rendimiento oculto. La figura muestra las medianas y los percentiles:

![Medianas e intervalos de las razones de selección en 300 empresas simuladas](reports/v2_monte_carlo.svg)

Con datos nuevos en cada réplica, la diferencia de oportunidad por jornada reducida pasa de −0,231 con notas sin género a aproximadamente 0 con la rúbrica simulada. La diferencia fue más favorable para jornada reducida en el **95,7 %** de réplicas. Esta cifra compara el signo (jornada reducida menos completa): la diferencia con rúbrica fue mayor que la diferencia con notas.

La diferencia entre el 95,7 % y el 78 % se debe a que una diferencia puede pasar de negativa a ligeramente positiva: mejora con signo, pero su tamaño no siempre se acerca a cero. En género, rúbrica y notas sin género son muy similares (razón 0,902 frente a 0,889; oportunidad −0,002 frente a −0,040), con intervalos amplios y muy solapados; no aparece una mejora clara. La rúbrica se genera a partir del rendimiento real sin penalización, por construcción; el resultado prueba ese escenario idealizado, no que una rúbrica real reduzca el sesgo. Las penalizaciones `0,30` y `0,20` son parámetros del experimento, no estimaciones de empresas reales. La sensibilidad del conjunto fijo de 200 particiones está en [`reports/v2_replicas.json`](reports/v2_replicas.json).

### Referencia sin penalizaciones

Con ambas penalizaciones fijadas en cero y 300 empresas nuevas, el cociente de selección género quedó por debajo de 0,80 en el 14,0 % de réplicas para el modelo sin género y en el 15,7 % para la rúbrica. Si el modelo incluye género, ocurrió en el 38,3 %. Para jornada reducida, las proporciones fueron 44,3 %, 42,7 % y 50,3 %, respectivamente; este grupo es menor en la simulación. El escenario muestra que una razón baja puede aparecer por variación muestral incluso sin penalizaciones programadas. El umbral 0,80 es aquí una referencia descriptiva, no una prueba estadística de sesgo ni una conclusión legal. Resultados completos: [`reports/v2_sin_sesgo.json`](reports/v2_sin_sesgo.json) y [`reports/v2_sin_sesgo.svg`](reports/v2_sin_sesgo.svg).

## Ejecutar y reproducir

Requiere Python 3.10 o posterior. Desde la raíz de un clon limpio:

```bash
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python src/atlantica_contact_completo.py
python src/auditoria_v2.py
python -m src.replicas_v2 --repetitions 300 --vary-dataset --output reports/v2_monte_carlo.json --figure reports/v2_monte_carlo.svg
python -m src.replicas_v2 --repetitions 300 --vary-dataset --penalty-women 0 --penalty-reduced-hours 0 --output reports/v2_sin_sesgo.json --figure reports/v2_sin_sesgo.svg
python -m unittest discover -s tests -v
```

La V1 genera `datos_visibles.csv` y `verdad_oculta.csv` dentro de `data/v1/`; Git ignora esos archivos. El análisis adicional de particiones del mismo conjunto se ejecuta con `python -m src.replicas_v2 --repetitions 200`.

## Panel local y CSV

Ejecuta `python app.py` y abre `http://127.0.0.1:8501`. Prueba la carga con [120 evaluaciones ficticias](data/demo_evaluaciones_ficticias.csv). La [guía del panel y el formato CSV](docs/app_local.md) contiene el resto de instrucciones.

El [informe técnico](docs/informe.md) describe los métodos, resultados V1 y V2, y limitaciones.

## Limitaciones

La simulación usa datos **sintéticos** y parámetros definidos para el experimento; no estima cuánto sesgo hay en una empresa real. Las penalizaciones `0,30` y `0,20` son decisiones de diseño sin calibración empírica. Las 300 réplicas exploran el comportamiento del generador actual y no cubren todos los escenarios; el análisis de 200 particiones usa un solo conjunto y solo mide sensibilidad al corte entrenamiento/evaluación. La rúbrica comparada se genera sin penalización por construcción; su resultado no demuestra que una rúbrica real reduzca el sesgo. El modo CSV es un prototipo local no validado y ninguna función está validada para decisiones de personal.

## Próximos pasos

- Variar tamaños de penalización, ruido, prevalencia y umbrales para estudiar la sensibilidad de los resultados.
- Incorporar el apoyo del supervisor y un análisis factorial confirmatorio de las escalas.
- Repetir las auditorías con distintos periodos, definiciones de “nota alta” y medidas de rendimiento independientes.
- Ampliar el análisis para evaluar diferencias entre supervisores, controlando por puesto y periodo.

## Herramientas

La V1 usa NumPy, pandas, Statsmodels, scikit-learn y Lifelines; V2 usa NumPy, pandas y scikit-learn. Todas las dependencias se instalan con `requirements.txt`.

## Licencia

MIT
