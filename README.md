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

Los efectos sobre el burnout salen algo más bajos que los programados por la **atenuación debida al error de medida** de los cuestionarios. Estos son los resultados de la versión inicial; la nueva auditoría V2 aparece más abajo. Detalle completo en el [informe](docs/informe.md).

## Estructura del repositorio

```
src/        simulación y auditoría reproducible (auditoria_v2.py)
tests/      pruebas de reproducibilidad, separación y métricas
docs/       diseño del proyecto e informe de resultados
data/       reservado para datos exportados (la simulación no los publica)
```

## Versión 2.0: auditoría inicial de sesgo

El simulador controla por separado la penalización directa a mujeres (`0,30`) y la asociada a jornada reducida (`0,20`). El rendimiento real no depende del género ni de la jornada. Se comparan modelos logísticos entrenados para detectar las valoraciones altas del supervisor, con y sin género, y una mitigación que cambia el objetivo a una rúbrica estructurada simulada sin penalización de grupo.

En la partición de evaluación reservada (450 de 1.500 personas), los tres modelos seleccionan el 30 % con mayor puntuación. La equidad se calcula frente al 30 % de mayor rendimiento real **oculto**, nunca utilizado para entrenar:

| Modelo | AUC frente al rendimiento real oculto | Razón de selección min/max (género) | Diferencia de oportunidad mujeres − hombres | Razón de selección min/max (jornada) | Diferencia de oportunidad jornada reducida − completa |
|---|---:|---:|---:|---:|---:|
| Nota del supervisor, sin género | 0,745 | 0,887 | −0,057 | 0,427 | −0,230 |
| Nota del supervisor, con género | 0,720 | 0,409 | −0,373 | 0,569 | −0,222 |
| Rúbrica estructurada, sin género | 0,744 | 0,861 | −0,036 | 0,569 | −0,157 |

La razón de selección es el cociente entre la tasa del grupo con menor selección y la del grupo con mayor selección. La diferencia de oportunidad es la diferencia entre las tasas de selección de las personas que sí pertenecen al grupo de alto rendimiento real. El informe también presenta paridad demográfica y odds igualadas, que incorporan tanto la diferencia de verdaderos positivos como la de falsos positivos.

En esta ejecución, añadir género al modelo entrenado con notas sesgadas empeora la brecha observada frente al rendimiento real. Comparada con ese modelo, la rúbrica estructurada recupera mejor el rendimiento y reduce las brechas de oportunidad de género y jornada reducida, aunque ambas siguen presentes. Es una demostración controlada, no una garantía de que una rúbrica real esté libre de sesgo.

## Descargar y ejecutar el algoritmo

El algoritmo de auditoría está en `src/auditoria_v2.py`. Para obtenerlo, en esta página de GitHub pulsa **Code → Download ZIP** y descomprime el archivo, o clona el repositorio:

```bash
git clone https://github.com/davidgarciaiglesias/people-analytics-rotacion-sesgo.git
cd people-analytics-rotacion-sesgo
```

Necesitas Python 3.10 o posterior. Desde la carpeta raíz del proyecto, crea un entorno e instala las dependencias. En macOS o Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

En Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Ejecuta la simulación y la auditoría:

```bash
python src/auditoria_v2.py
```

El programa entrena los tres modelos y muestra sus métricas en JSON. Puedes variar las penalizaciones, por ejemplo:

```bash
python src/auditoria_v2.py --penalty-women 0.15 --penalty-reduced-hours 0.10
```

Para verificar la reproducibilidad y las métricas:

```bash
python -m unittest discover -s tests -v
```

El repositorio contiene el código fuente, no un modelo preentrenado: cada ejecución genera los datos y vuelve a ajustar los modelos con la semilla configurada. Los datos se crean en memoria y la verdad oculta no se entrega a los modelos.

## Limitaciones

Son datos **sintéticos** y los valores de los parámetros (fuerza de cada relación, fiabilidad de las escalas, tasa de rotación) los he fijado yo; no proceden de una empresa real ni pretenden reflejarla. Los resultados muestran que los métodos funcionan en un mundo simplificado, no cuánto efecto hay en el mundo real. Más detalles en el informe.

## Próximos pasos

- Repetir el análisis con varias semillas y tamaños de penalización para estimar la variabilidad de las métricas.
- Incorporar el apoyo del supervisor y un análisis factorial confirmatorio de las escalas.
- Un dashboard sencillo con los resultados.

## Herramientas

Python (NumPy, pandas y scikit-learn para la auditoría V2).

## Licencia

MIT
