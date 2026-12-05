# Informe: recuperar el modelo JD-R con datos simulados de una empresa

## Resumen

Simulé una empresa ficticia, *Atlántica Contact*, de 1.500 empleados seguidos durante 24 meses, a partir del modelo Demandas-Recursos Laborales (JD-R). Los constructos se midieron con cuestionarios Likert con error. Con solo los datos "visibles" (ítems, notas del supervisor y salidas), los análisis recuperaron la dirección y la ordenación de todas las relaciones programadas. Los efectos del modelo de supervivencia coincidieron casi exactamente con los verdaderos (HR de 1,64 para el burnout frente a 1,65 programado; 0,68 para el engagement frente a 0,67), y los efectos sobre el burnout salieron algo atenuados por el error de medida. Un algoritmo sencillo de "alto potencial" entrenado con las notas del supervisor obtuvo un AUC de 0,70 y, entre los seleccionados, un 52 % eran realmente del 30 % de mejor rendimiento (≈ 30 % al azar).

## 1. Pregunta

¿Pueden recuperarse, a partir de cuestionarios con error de medida, las relaciones del modelo JD-R con burnout, engagement y rotación? ¿Con qué precisión puede un algoritmo sencillo identificar a quienes mejor rinden usando las notas de los supervisores?

Usar datos simulados tiene una ventaja: **la verdad es conocida**, así que se puede medir cuánto se acercan los métodos a ella. Y un inconveniente: los resultados no dicen nada sobre la magnitud de los efectos en empresas reales.

## 2. Marco teórico

El modelo JD-R plantea que las **demandas laborales** (carga, presión) alimentan el agotamiento (burnout), mientras que los **recursos** (aquí, la autonomía) alimentan la implicación (engagement). Burnout y engagement, a su vez, influyen en el rendimiento y en la intención de abandonar la organización.

## 3. Método

### 3.1 Empresa simulada

- 1.500 empleados; edad ~ Normal(34, 8) recortada entre 20 y 60; 58 % mujeres; 4 departamentos (Atención 50 %, Ventas 20 %, Soporte 20 %, Backoffice 10 %).
- Semilla aleatoria fija (2026), para que sea reproducible.

### 3.2 Modelo verdadero

Las variables latentes se generan así (el ruido es normal e independiente):

| Variable | Ecuación |
|---|---|
| Demandas | efecto del departamento + ruido (sd 1) |
| Autonomía | efecto del departamento + ruido (sd 1) |
| Burnout | +0,50 · demandas − 0,35 · autonomía + ruido (sd 0,7) |
| Engagement | +0,45 · autonomía − 0,30 · burnout + ruido (sd 0,7) |
| Rendimiento real | −0,30 · burnout + 0,35 · engagement + ruido (sd 0,85) |
| Nota del supervisor | rendimiento real + ruido (sd 0,6), convertida a escala 1-5 (10/20/40/20/10 %) |

En esta versión **no hay sesgo en las evaluaciones**: la nota solo depende del rendimiento real y del ruido.

### 3.3 Medición

Cada constructo se mide con ítems Likert de 1 a 5: burnout y engagement con 5 ítems (carga 0,75), demandas y autonomía con 4 ítems (carga 0,70). Cada ítem se genera como `carga × latente + error` y se discretiza en 5 categorías.

### 3.4 Rotación

Tiempo hasta la salida con un modelo de riesgos proporcionales (distribución exponencial): riesgo mensual = 0,024 · exp(0,50 · burnout − 0,40 · engagement), con burnout y engagement estandarizados. Seguimiento de 24 meses; quien no sale queda **censurado**.

### 3.5 Análisis

Se trabaja solo con los datos visibles:

1. Fiabilidad de cada escala (alfa de Cronbach).
2. Puntuaciones de escala = media de ítems, estandarizadas.
3. Regresión lineal del burnout sobre demandas y autonomía.
4. Regresión de la nota del supervisor sobre burnout, engagement y departamento.
5. Modelo de Cox de la rotación con burnout y engagement.
6. Algoritmo de "alto potencial" (regresión logística; objetivo: nota 4 o 5; 70 % entrenamiento, 30 % evaluación), con edad, jornada reducida, burnout, engagement, demandas, autonomía y departamento. No usa el género.
7. Comparación con la verdad oculta: efectos reales y rendimiento real.

## 4. Resultados

### 4.1 Fiabilidad de las escalas

| Escala | Ítems | Alfa |
|---|---|---|
| Burnout | 5 | 0,838 |
| Engagement | 5 | 0,848 |
| Demandas | 4 | 0,772 |
| Autonomía | 4 | 0,775 |

Las cuatro superan el 0,70 habitual. Las dos de 4 ítems y menor carga quedan algo por debajo.

### 4.2 Burnout: demandas y autonomía

Coeficientes estandarizados, con la verdad oculta como referencia:

| | Verdadero (estandarizado) | Estimado | IC 95 % |
|---|---|---|---|
| Demandas | +0,55 | **+0,43** | 0,39 a 0,47 |
| Autonomía | −0,38 | **−0,30** | −0,34 a −0,25 |

Los signos y el orden de importancia son los programados. Los efectos salen más bajos (en torno a un 78 % del valor verdadero) por la **atenuación por error de medida**: al medir con escalas de fiabilidad 0,77-0,85, las relaciones se diluyen.

### 4.3 Rotación

Se fue el 45,5 % de la plantilla en 24 meses (683 de 1.500 eventos).

| | HR verdadero | HR estimado | IC 95 % |
|---|---|---|---|
| Burnout (por DT) | 1,65 | **1,64** | 1,50 a 1,79 |
| Engagement (por DT) | 0,67 | **0,68** | 0,62 a 0,74 |

La concordancia del modelo es de 0,69, una capacidad moderada de ordenar quién se va antes, razonable dado que solo se usan dos predictores.

### 4.4 Notas del supervisor

Controlando por departamento, la nota baja con el burnout (−0,24; IC 95 %: −0,30 a −0,19) y sube con el engagement (+0,32; IC 95 %: 0,26 a 0,37). Es lo esperable porque la nota refleja el rendimiento, que depende de ambos. El departamento Backoffice sale algo significativo (p = 0,031) sin motivo teórico, y probablemente es ruido: con varios coeficientes a la vez, alguno puede cruzar el umbral por azar.

### 4.5 Algoritmo de alto potencial

- AUC de **0,695** sobre el 30 % reservado para evaluar.
- Seleccionando al 30 % con mayor puntuación, el **51,9 %** de los seleccionados está de verdad en el 30 % que más rinde (≈ 30 % al azar).

El algoritmo está limitado por la calidad de la información que recibe: las notas llevan ruido y las escalas miden con error.

## 5. Discusión

- **Los métodos funcionan en un mundo conocido.** La psicometría, la regresión y el modelo de Cox recuperan la estructura programada.
- **La fiabilidad importa.** Los efectos sobre el burnout se subestiman con escalas de fiabilidad moderada. Con una escala claramente peor (en una fase intermedia generé una con cargas de 0,45 y alfa ≈ 0,52) cabría esperar una dilución todavía mayor, aunque no lo medí. En una evaluación real, un efecto pequeño puede deberse a una escala poco fiable y no a la ausencia de relación.
- **Los efectos se recuperan mejor en supervivencia.** Los HR salen casi idénticos a los verdaderos, mientras que los coeficientes de regresión sufren más atenuación. Es una comparación sobre una única simulación: no puedo afirmar que sea una regla general.
- **Un algoritmo sencillo aporta, pero no es infalible.** Selecciona alrededor de un 70 % más de personas de alto rendimiento que el azar (52 % frente a ≈ 30 %), aunque casi la mitad de los seleccionados no pertenece al grupo de mayor rendimiento real.

## 6. Limitaciones

- **Datos sintéticos.** Todos los parámetros (fuerza de las relaciones, cargas, tasa de rotación) los fijé yo. No proceden de una empresa real ni de metaanálisis.
- **Una sola simulación.** Todo se obtiene con una semilla; no se repitió con muchas réplicas para estimar la variabilidad de los resultados.
- **Medición simplificada.** Cargas iguales en todos los ítems, sin errores correlacionados, sin análisis factorial confirmatorio.
- **Modelo simplificado.** Se omitió el apoyo del supervisor del diseño original; la rotación se modela con riesgo constante en el tiempo.
- **Algoritmo básico.** Regresión logística sin ajuste de hiperparámetros ni comparación con otros modelos.
- **Equidad en la versión inicial.** Los resultados de las secciones anteriores corresponden a la primera simulación, sin sesgo. La auditoría de la Versión 2.0 se documenta a continuación.

## 7. Próximos pasos

1. Repetir la auditoría con varias semillas y tamaños de penalización para estimar la variabilidad de las métricas.
2. Añadir el apoyo del supervisor y un análisis factorial confirmatorio.
3. Presentar los resultados en un dashboard.

## 8. Reproducibilidad

La auditoría inicial de V2 se reproduce desde la raíz con `pip install -r requirements.txt`, `python src/auditoria_v2.py` y `python -m unittest discover -s tests -v`. La semilla fija es 2026. La verdad oculta se genera por separado y solo se usa tras entrenar y predecir.

## 9. Versión 2.0: sesgo en las evaluaciones y auditoría de equidad

### 9.1 Diseño y separación de datos

La simulación conserva las relaciones del modelo JD-R y genera dos penalizaciones configurables en la valoración continua del supervisor: `0,30` para mujeres y `0,20` para personas con jornada reducida. El rendimiento real no depende de género ni de jornada. La jornada reducida es más frecuente entre mujeres (25 % frente a 8 %), por lo que también actúa como proxy asociado al género.

El conjunto visible contiene las variables demográficas, los ítems de las escalas, la nota del supervisor y una señal de evaluación estructurada. La tabla oculta contiene las variables latentes y el rendimiento real. Los modelos solo reciben el conjunto visible; el rendimiento real oculto se une por ID después de obtener las predicciones. La partición entrenamiento/evaluación es 70/30, estratificada por la etiqueta de valoración alta y fijada con la semilla 2026.

Se compararon tres modelos logísticos: (1) nota del supervisor como objetivo, sin género entre los predictores; (2) el mismo objetivo con género; y (3) mitigación, usando como objetivo una rúbrica estructurada simulada sin penalización de grupo y excluyendo género como predictor. Los tres ordenan las puntuaciones y seleccionan el 30 % superior en el conjunto de evaluación.

### 9.2 Definiciones de las métricas

- **Razón de tasas de selección:** tasa menor dividida por la mayor entre los dos grupos comparados. Un valor de 1 representa tasas observadas iguales.
- **Paridad demográfica:** diferencia de tasas de selección; aquí se informa como mujeres menos hombres y jornada reducida menos jornada completa.
- **Igualdad de oportunidad:** diferencia de verdaderos positivos entre los grupos, entre quienes realmente están en el 30 % de mayor rendimiento oculto.
- **Odds igualadas:** mayor valor absoluto entre la diferencia de verdaderos positivos y la de falsos positivos. Cero representa igualdad en ambas tasas para esta partición.

Estas métricas describen diferencias en esta simulación y partición; ninguna por sí sola demuestra justicia global ni sustituye una decisión contextual sobre los costes de errores.

### 9.3 Resultados

| Modelo | AUC frente a nota/criterio de entrenamiento | AUC frente al rendimiento real oculto | Razón de selección min/max (género) | Paridad mujeres − hombres | Igualdad de oportunidad mujeres − hombres | Odds igualadas, género | Razón de selección min/max (jornada) | Paridad jornada reducida − completa | Igualdad de oportunidad jornada reducida − completa | Odds igualadas, jornada |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Supervisor, sin género | 0,729 | 0,745 | 0,887 | +0,036 | −0,057 | 0,057 | 0,427 | −0,189 | −0,230 | 0,230 |
| Supervisor, con género | 0,719 | 0,720 | 0,409 | −0,259 | −0,373 | 0,373 | 0,569 | −0,139 | −0,222 | 0,222 |
| Rúbrica estructurada, sin género | 0,691 | 0,744 | 0,861 | +0,045 | −0,036 | 0,052 | 0,569 | −0,139 | −0,157 | 0,157 |

La partición contiene 450 personas: 240 mujeres, 210 hombres y 71 personas con jornada reducida. Las tasas de selección de los grupos de jornada reducida son, por tanto, más sensibles a casos individuales que las tasas por género.

### 9.4 Interpretación y mitigación

El modelo con género aprende información predictiva asociada a la penalización directa de las notas y muestra una brecha grande frente al rendimiento real oculto: la tasa de selección de mujeres es menor (razón 0,409; diferencia de igualdad de oportunidad −0,373). Quitar género reduce mucho la brecha por género en esta ejecución, pero no resuelve el patrón por jornada reducida: su razón de selección es 0,427 y su diferencia de igualdad de oportunidad es −0,230.

La mitigación reemplaza la nota sesgada por una señal de rúbrica estructurada simulada a partir del rendimiento real más ruido independiente, sin penalización directa ni por jornada, y entrena sin género. En comparación con el modelo que usa notas y género, la AUC frente al rendimiento oculto aumenta de 0,720 a 0,744; la razón de selección por género aumenta de 0,409 a 0,861; y la razón por jornada reducida pasa de 0,569 a 0,569, mientras que la diferencia de igualdad de oportunidad mejora de −0,222 a −0,157. Persisten diferencias, especialmente por jornada reducida.

Esta mitigación es defendible **solo como hipótesis de proceso**: sustituir una valoración general de supervisor por criterios de trabajo observables, estructurados y revisados. En la simulación, el criterio alternativo se genera sin sesgo, por diseño. En una aplicación real habría que validar que la rúbrica predice tareas relevantes, se aplica de forma consistente y no reproduce barreras por grupo; el resultado no demuestra que bastaría con eliminar género.

### 9.5 Límites de esta auditoría

- Se informa una semilla y una única partición de 450 personas; no hay intervalos de incertidumbre ni análisis de sensibilidad de las penalizaciones.
- Las penalizaciones y la señal estructurada son parámetros inventados para la simulación, no estimaciones de una empresa real.
- El criterio alternativo está libre de sesgo por construcción, una suposición fuerte que debe ponerse a prueba en un estudio real.
- El umbral de selección fija el 30 % superior. Las métricas pueden cambiar con otro umbral, prevalencia o coste relativo de falsos positivos y falsos negativos.
- Se comparan género y jornada por separado; no se han estimado resultados interseccionales ni incertidumbre para subgrupos pequeños.
