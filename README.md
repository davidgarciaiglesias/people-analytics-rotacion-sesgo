# Rotación y sesgo en People Analytics

**Pregunta del proyecto:** ¿puede un algoritmo de evaluación del rendimiento heredar sesgos de género presentes en las valoraciones de los supervisores, y cómo podemos detectarlo y mitigarlo?

**Marco teórico:** el modelo Demandas-Recursos Laborales (JD-R), que explica cómo las demandas laborales alimentan el burnout y los recursos (autonomía, apoyo) alimentan el engagement, con efectos sobre el rendimiento y la rotación.

**Enfoque:** simulo una empresa ficticia con datos sintéticos, donde yo defino las relaciones "verdaderas" y un sesgo oculto, para comprobar si los análisis lo recuperan.

**Fases:**
1. Diseño del modelo teórico y de la empresa ficticia
2. Simulación de datos (escalas tipo Likert, rotación con censura)
3. Análisis psicométrico, regresión/SEM y supervivencia
4. Auditoría de sesgos del algoritmo y mitigación
5. Informe, dashboard y divulgación

*Proyecto en desarrollo.*
# People analytics en una empresa simulada: modelo JD-R, psicometría y supervivencia

Proyecto de portfolio sobre **people analytics** con datos sintéticos. Simulo una empresa ficticia (*Atlántica Contact*, un centro de atención al cliente con 1.500 empleados seguidos durante 24 meses) a partir de una teoría psicológica real, y compruebo si los análisis habituales en el área recuperan las relaciones que programé.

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
```

- **Demandas, autonomía, burnout y engagement** se miden con cuestionarios tipo Likert de 4-5 ítems (con error de medida).
- **El rendimiento real** nunca se entrega al analista: se guarda aparte para validar.
- **La nota del supervisor** (1-5) refleja el rendimiento real más ruido.
- **La rotación** se simula con un modelo de riesgos proporcionales, con censura a los 24 meses.
- Versión simplificada del diseño original: no incluye el apoyo del supervisor.

## Resultados principales

| Qué se comprueba | Valor programado | Valor recuperado |
|---|---|---|
| Fiabilidad de las escalas (alfa de Cronbach) | n/a (cargas 0,70-0,75) | 0,77 - 0,85 |
| Demandas → burnout (coef. estandarizado) | +0,55 | **+0,43** (IC 95 %: 0,39 a 0,47) |
| Autonomía → burnout (coef. estandarizado) | −0,38 | **−0,30** (IC 95 %: −0,34 a −0,25) |
| Burnout → riesgo de salida (HR por DT) | 1,65 | **1,64** (IC 95 %: 1,50 a 1,79) |
| Engagement → riesgo de salida (HR por DT) | 0,67 | **0,68** (IC 95 %: 0,62 a 0,74) |
| Algoritmo de "alto potencial" (AUC frente a las notas) | n/a | 0,70 |
| Seleccionados que son realmente top (azar ≈ 30 %) | n/a | 52 % |

Los efectos sobre el burnout salen algo más bajos que los programados por la **atenuación debida al error de medida** de los cuestionarios. Detalle completo en el [informe](reports/informe.md).

## Estructura del repositorio

```
data/       datos simulados (datos_visibles.csv y verdad_oculta.csv)
src/        código: atlantica_contact_completo.py (y cuadernos de Colab)
reports/    informe del proyecto (informe.md)
```

## Cómo reproducirlo

**Opción 1: Google Colab (sin instalar nada).** Abre un cuaderno nuevo, pega el contenido de `src/atlantica_contact_completo.py` en una celda, añade `!pip install lifelines -q` como primera línea y ejecútala.

**Opción 2: en local.**

```bash
pip install -r requirements.txt
python src/atlantica_contact_completo.py
```

La semilla aleatoria está fija (`2026`), así que salen siempre los mismos datos y resultados.

## Limitaciones

Son datos **sintéticos** y los valores de los parámetros (fuerza de cada relación, fiabilidad de las escalas, tasa de rotación) los he fijado yo; no proceden de una empresa real ni pretenden reflejarla. Los resultados muestran que los métodos funcionan en un mundo simplificado, no cuánto efecto hay en el mundo real. Más detalles en el informe.

## Próximos pasos

- Añadir una **auditoría de equidad** del algoritmo con un sesgo en las evaluaciones como parámetro, y un análisis de sensibilidad según su tamaño.
- Incorporar el apoyo del supervisor y un análisis factorial confirmatorio de las escalas.
- Un dashboard sencillo con los resultados.

## Herramientas

Python (pandas, numpy, statsmodels, scikit-learn, lifelines).

## Licencia

MIT
