# Diseño del proyecto

## La empresa
Atlántica Contact, un centro de atención al cliente ficticio con 1.500 empleados.
Seguimos a la plantilla durante 24 meses.

## Lo que sabemos de cada empleado
- Género, edad, departamento y antigüedad
- Si trabaja a jornada reducida
- Respuestas a cuestionarios sobre su trabajo (escala de 1 a 5): carga de trabajo, autonomía, apoyo del jefe, burnout y motivación (engagement)
- La nota que le pone su jefe
- Si se fue de la empresa o no, y cuándo

## Las reglas verdaderas (las decido yo)
- Más carga de trabajo → más burnout
- Más autonomía y más apoyo del jefe → menos burnout y más motivación
- Más burnout → peor rendimiento y más probabilidad de irse
- Más motivación → mejor rendimiento y menos probabilidad de irse

## La injusticia escondida
- El género NO influye en el rendimiento real
- Pero los jefes puntúan algo peor a las mujeres
- También puntúan algo peor a quien tiene jornada reducida (y hay más mujeres con jornada reducida, así que el sesgo se cuela por ahí)
- Las penalizaciones son parámetros hipotéticos de la simulación, no estimaciones de evaluaciones reales.

## Qué quiero descubrir con los análisis
1. Que las reglas verdaderas se pueden recuperar con los datos
2. Que las notas de los jefes tienen sesgo
3. Que un algoritmo entrenado con esas notas copia el sesgo
4. Que quitar la columna "género" no basta para arreglarlo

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
- **Equidad no evaluada.** Esta versión no incluye ningún sesgo en las evaluaciones ni una auditoría de equidad del algoritmo.

## 7. Próximos pasos

1. Reintroducir un sesgo en las evaluaciones como **parámetro** y hacer un análisis de sensibilidad según su tamaño, con auditoría de equidad del algoritmo (impacto adverso, igualdad de oportunidades) y pruebas de mitigación.
2. Repetir la simulación muchas veces para obtener la variabilidad de cada resultado.
3. Añadir el apoyo del supervisor y un análisis factorial confirmatorio.
4. Presentar los resultados en un dashboard.

## 8. Reproducibilidad

V1 se reproduce desde la raíz con `python src/atlantica_contact_completo.py`; sus dependencias están en `requirements.txt`. La auditoría V2 de una partición se ejecuta con `python src/auditoria_v2.py`. El análisis principal de 300 empresas se genera con `python -m src.replicas_v2 --repetitions 300 --vary-dataset --output reports/v2_monte_carlo.json --figure reports/v2_monte_carlo.svg`. Para repetir 200 particiones de la misma empresa fija, ejecuta `python -m src.replicas_v2 --repetitions 200`. Las pruebas se ejecutan con `python -m unittest discover -s tests -v`. La verdad oculta se usa después de predecir para evaluar los resultados.
