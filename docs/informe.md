# Informe: recuperar el modelo JD-R con datos simulados de una empresa

## Resumen

Este informe reúne resultados de dos etapas. La V1 simula una empresa ficticia, *Atlántica Contact*, de 1.500 empleados seguidos durante 24 meses a partir del modelo Demandas-Recursos Laborales (JD-R); el script se incluye en `src/atlantica_contact_completo.py`. La V2 añade una auditoría de sesgo controlado y compara resultados en 300 conjuntos sintéticos nuevos, además de un análisis separado de 200 particiones del mismo conjunto.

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
- **Una simulación para las cifras V1.** El script las reproduce con semilla fija; no estiman la variación entre conjuntos sintéticos.
- **Medición simplificada.** Cargas iguales en todos los ítems, sin errores correlacionados, sin análisis factorial confirmatorio.
- **Modelo simplificado.** Se omitió el apoyo del supervisor del diseño original; la rotación se modela con riesgo constante en el tiempo.
- **Algoritmo básico.** Regresión logística sin ajuste de hiperparámetros ni comparación con otros modelos.
- **Equidad en la versión inicial.** Los resultados de las secciones anteriores corresponden a la primera simulación, sin sesgo. La auditoría de la Versión 2.0 se documenta a continuación.

## 7. Próximos pasos

1. Repetir la auditoría con varias semillas y tamaños de penalización para estimar la variabilidad de las métricas.
2. Añadir el apoyo del supervisor y un análisis factorial confirmatorio.
3. Presentar los resultados en un dashboard.

## 8. Reproducibilidad

V1 se ejecuta desde la raíz con `python src/atlantica_contact_completo.py`. V2 con una partición se ejecuta con `python src/auditoria_v2.py`. Las 300 réplicas con penalizaciones y con penalizaciones cero se regeneran, respectivamente, con `python -m src.replicas_v2 --repetitions 300 --vary-dataset --output reports/v2_monte_carlo.json --figure reports/v2_monte_carlo.svg` y `python -m src.replicas_v2 --repetitions 300 --vary-dataset --penalty-women 0 --penalty-reduced-hours 0 --output reports/v2_sin_sesgo.json --figure reports/v2_sin_sesgo.svg`. Para repetir 200 particiones del mismo conjunto, usa `python -m src.replicas_v2 --repetitions 200`. Las pruebas se ejecutan con `python -m unittest discover -s tests -v`. La verdad oculta se genera por separado y solo se usa para evaluar después de predecir.

## 9. Versión 2.0: sesgo en las evaluaciones y auditoría de equidad

### 9.1 Diseño y separación de datos

La simulación conserva las relaciones del modelo JD-R e introduce dos penalizaciones configurables en la nota continua del supervisor: `0,30` para mujeres y `0,20` para personas con jornada reducida. Son valores elegidos para crear un escenario detectable; no proceden de datos de campo ni de estimaciones publicadas. El rendimiento real no depende de género ni de jornada. La jornada reducida aparece con más frecuencia entre mujeres (25 % frente a 8 %), por lo que funciona como variable asociada al género en esta simulación.

El conjunto visible contiene variables demográficas, ítems de escalas, notas y un criterio estructurado simulado. La tabla oculta contiene variables latentes y rendimiento real. Los modelos solo reciben datos visibles; la verdad oculta se usa después de predecir para evaluar el resultado. Se comparan tres regresiones logísticas: (1) notas del supervisor sin género entre los predictores, (2) las mismas notas con género y (3) una rúbrica simulada sin penalización de grupo, también sin género como predictor. En cada partición se selecciona el 30 % superior.

Se hacen dos análisis complementarios. El principal genera **300 empresas sintéticas nuevas**, cada una con 1.500 casos, semilla de datos `2026`–`2325` y una partición estratificada 70/30. Cada evaluación contiene 450 casos. Además, se repiten 200 particiones de una misma empresa fija (semilla `2026`) para aislar cuánto cambia el resultado por el corte entrenamiento/evaluación. Ninguno de los dos análisis equivale a una muestra de empresas reales.

### 9.2 Definiciones de las métricas

- **Razón de tasas de selección:** tasa del grupo menos seleccionado dividida por la del más seleccionado. Un valor de 1 representa tasas iguales observadas.
- **Paridad demográfica:** diferencia de tasas de selección; aquí se calcula como mujeres menos hombres y jornada reducida menos jornada completa.
- **Igualdad de oportunidad:** diferencia de selección entre personas del grupo de alto rendimiento real oculto.
- **Odds igualadas:** mayor diferencia absoluta entre las tasas de verdaderos positivos y falsos positivos.
- **AUC frente al rendimiento real oculto:** capacidad de ordenar por encima a quienes están en el 30 % superior del rendimiento simulado. No es una métrica de equidad.

### 9.3 Resultados entre 300 empresas sintéticas

La tabla muestra la mediana [percentiles 2,5–97,5] entre empresas generadas de nuevo. Los percentiles resumen la variación del simulador; **no** son intervalos de confianza para una población real.

| Modelo | AUC rendimiento oculto | Razón selección género | Oportunidad mujeres − hombres | Razón selección jornada | Oportunidad reducida − completa |
|---|---:|---:|---:|---:|---:|
| Supervisor, sin género | 0,715 [0,652–0,766] | 0,889 [0,689–0,994] | −0,040 [−0,196–0,139] | 0,499 [0,174–0,933] | −0,231 [−0,457–0,099] |
| Supervisor, con género | 0,708 [0,644–0,758] | 0,532 [0,301–0,796] | −0,245 [−0,447–−0,050] | 0,506 [0,178–0,967] | −0,224 [−0,457–0,092] |
| Rúbrica simulada, sin género | 0,716 [0,652–0,767] | 0,902 [0,709–0,994] | −0,002 [−0,155–0,165] | 0,812 [0,506–0,990] | 0,000 [−0,257–0,278] |

![Medianas e intervalos de las razones de selección entre 300 empresas simuladas](../reports/v2_monte_carlo.svg)

Para jornada reducida, la diferencia mediana de oportunidad pasa de −0,231 con las notas del supervisor sin género a aproximadamente 0 con la rúbrica simulada. La diferencia **con signo** (jornada reducida menos completa) fue más favorable con rúbrica en el 95,7 % de pares de réplicas: la diferencia con rúbrica era numéricamente mayor. Esto no significa siempre que la brecha fuese menor: al comparar el **valor absoluto** de la diferencia, la brecha fue menor con la rúbrica en el 78 % de las réplicas. Las tasas varían bastante entre empresas simuladas y los intervalos incluyen resultados desfavorables; la proporción favorable no elimina esa incertidumbre.

En género, rúbrica y notas sin género son prácticamente equivalentes en sus medianas (razón 0,902 frente a 0,889; oportunidad −0,002 frente a −0,040) y sus intervalos se solapan ampliamente. No se observa una mejora clara de la rúbrica en esa dimensión.

La diferencia entre el 95,7 % y el 78 % viene de que la brecha con rúbrica pasa de negativa a ligeramente positiva en algunas réplicas: la diferencia con signo es entonces mayor, pero su valor absoluto no necesariamente es menor. La rúbrica se genera desde el rendimiento real sin penalizaciones de grupo. Por tanto, su mejor resultado para jornada reducida es una consecuencia esperable de la construcción del ejemplo, no una prueba de que una rúbrica real mitigaría sesgo.

### 9.3.1 Referencia con penalizaciones a cero

Como referencia, se repitió el análisis con ambas penalizaciones fijadas en cero y 300 empresas sintéticas nuevas. La tabla indica en qué proporción de réplicas la razón de selección observada cayó por debajo de 0,80:

| Modelo sin penalizaciones | Género | Jornada reducida |
|---|---:|---:|
| Supervisor, sin género | 14,0 % | 44,3 % |
| Supervisor, con género | 38,3 % | 42,7 % |
| Rúbrica simulada, sin género | 15,7 % | 50,3 % |

El grupo con jornada reducida es menor en esta simulación, y la razón fluctúa más. El escenario también muestra que una razón inferior a 0,80 puede aparecer aunque no se haya programado una penalización en las notas; si el algoritmo recibe género, puede además ajustar asociaciones casuales de la muestra. Aquí la regla del 80 % funciona solo como **referencia descriptiva**: no es una prueba estadística de sesgo ni una conclusión legal. Datos completos: [`reports/v2_sin_sesgo.json`](../reports/v2_sin_sesgo.json) y figura [`reports/v2_sin_sesgo.svg`](../reports/v2_sin_sesgo.svg).

### 9.4 Sensibilidad entre 200 particiones de una empresa fija

La tabla muestra la mediana [percentiles 2,5–97,5]. Las diferencias de oportunidad mantienen su dirección: un valor negativo indica una tasa menor para mujeres o para jornada reducida, según la columna.

| Modelo | AUC rendimiento oculto | Razón selección género | Oportunidad mujeres − hombres | Razón selección jornada | Oportunidad reducida − completa |
|---|---:|---:|---:|---:|---:|
| Supervisor, sin género | 0,727 [0,680–0,763] | 0,916 [0,723–0,994] | −0,012 [−0,143–0,161] | 0,484 [0,261–0,770] | −0,203 [−0,395–0,002] |
| Supervisor, con género | 0,719 [0,673–0,762] | 0,541 [0,378–0,726] | −0,233 [−0,403–−0,046] | 0,476 [0,245–0,796] | −0,207 [−0,390–−0,003] |
| Rúbrica simulada, sin género | 0,722 [0,682–0,760] | 0,904 [0,744–0,997] | −0,026 [−0,158–0,156] | 0,549 [0,275–0,821] | −0,185 [−0,355–0,018] |

![Medianas e intervalos de las razones de selección entre 200 particiones de una empresa fija](../reports/v2_seleccion_intervalos.svg)

Sin género, el intervalo de la brecha de oportunidad de género incluye cero; con género, el intervalo es negativo. Para jornada reducida aparece una brecha negativa en los modelos basados en las notas. Al comparar rúbrica y modelo sin género en cada misma partición, el valor absoluto de la brecha fue menor con rúbrica en el 47 % de particiones para género y el 57 % para jornada. La diferencia mediana de brecha con signo fue prácticamente cero para género y −0,016 para jornada; los intervalos incluyen mejoras y empeoramientos. **Con esta empresa fija no se observa una mejora consistente.**

Frente al modelo con género, la rúbrica tuvo una brecha de oportunidad de género menor en el 93,5 % de particiones; sin embargo, el intervalo de la diferencia emparejada todavía incluye cero. Esta comparación tampoco valida una rúbrica real.

### 9.5 Qué representa la “mitigación”

El criterio de rúbrica se genera como rendimiento real más ruido independiente, sin penalización por género ni jornada. Por tanto, está libre de esas penalizaciones **por construcción**. Entrenar con esa señal prueba la mecánica de una alternativa idealizada, no la eficacia de una intervención en una empresa. Para evaluar una rúbrica real habría que comprobar que sus criterios representan tareas relevantes, que se aplican de manera consistente y que no introducen otras barreras.

### 9.6 Límites de esta auditoría

- Las 300 réplicas varían el conjunto sintético, pero usan una misma configuración del generador. Hace falta variar tamaños de penalización, ruido, prevalencia y umbral.
- Las penalizaciones `0,30` y `0,20` son parámetros arbitrarios para el experimento; no estiman un efecto medio en evaluaciones de empresas reales. Un metaanálisis de estudios de campo encontró poca evidencia de un sesgo global en comparaciones controladas, aunque halló efectos en contextos y medidas específicos; por eso aquí no se presenta la penalización como una regla empírica ([Swim y Jacobs, 2000](https://doi.org/10.1111/j.1559-1816.2000.tb02432.x)).
- La rúbrica no es una mitigación validada; su ventaja está impuesta por cómo se genera.
- El análisis no controla puesto, tareas, experiencia ni supervisor, y no incluye intervalos de inferencia para datos observados. Las tasas describen la simulación y no demuestran intención o causalidad.
- El modo de carga CSV es un prototipo local no validado, presentado con ejemplos ficticios. El repositorio no incluye datos laborales reales. No debe utilizarse para evaluar a supervisores individuales ni tomar decisiones de personal.
- No se estudian grupos interseccionales ni sensibilidad a distintos umbrales de selección.
