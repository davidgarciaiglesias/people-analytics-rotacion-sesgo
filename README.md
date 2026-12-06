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

Los efectos sobre el burnout salen algo más bajos que los programados por la **atenuación debida al error de medida** de los cuestionarios. Son resultados históricos de V1: el script completo que los produjo ya no está en este repositorio y el cuaderno actual es introductorio, así que **no se pueden reproducir desde esta versión**. El [informe](docs/informe.md) conserva el detalle y esta limitación.

## Estructura del repositorio

```
app.py      servidor local de la aplicación visual
src/        simulación V2, análisis de réplicas, auditoría CSV, panel y cuaderno introductorio
tests/      pruebas de reproducibilidad, separación y métricas
docs/       diseño del proyecto e informe de resultados
data/       plantilla CSV vacía y ejemplo ficticio para probar la auditoría
reports/    resumen reproducible de 200 particiones y figura SVG
```

## Versión 2.0: auditoría simulada de sesgo

El simulador controla por separado la penalización directa a mujeres (`0,30`) y la asociada a jornada reducida (`0,20`). El rendimiento real no depende del género ni de la jornada. Se comparan modelos logísticos entrenados para detectar las valoraciones altas del supervisor, con y sin género, y un escenario hipotético que sustituye la nota por una rúbrica estructurada simulada.

Para no depender de una sola partición, se generó una empresa sintética con semilla `2026` y se repitió 200 veces la partición estratificada 70/30, manteniendo fijos los mismos datos y cambiando las semillas de partición (`2026`–`2225`). Los intervalos muestran los percentiles 2,5–97,5 entre particiones; **no son intervalos de confianza para una empresa** ni incluyen variación entre conjuntos sintéticos. Cada prueba evalúa 450 personas y selecciona el 30 % con mayor puntuación. La referencia de rendimiento es el 30 % superior de la variable real **oculta**, que nunca se usa para entrenar:

| Modelo | AUC frente al rendimiento real oculto | Razón de selección (género) | Igualdad de oportunidad (mujeres − hombres) | Razón de selección (jornada) | Igualdad de oportunidad (reducida − completa) |
|---|---:|---:|---:|---:|---:|
| Nota del supervisor, sin género | 0,727 [0,680–0,763] | 0,916 [0,723–0,994] | −0,012 [−0,143–0,161] | 0,484 [0,261–0,770] | −0,203 [−0,395–0,002] |
| Nota del supervisor, con género | 0,719 [0,673–0,762] | 0,541 [0,378–0,726] | −0,233 [−0,403–−0,046] | 0,476 [0,245–0,796] | −0,207 [−0,390–−0,003] |
| Rúbrica simulada, sin género | 0,722 [0,682–0,760] | 0,904 [0,744–0,997] | −0,026 [−0,158–0,156] | 0,549 [0,275–0,821] | −0,185 [−0,355–0,018] |

Valores como mediana [percentiles 2,5–97,5]. La razón de selección es la tasa menor dividida por la mayor; 1 significa tasas iguales. La igualdad de oportunidad es la diferencia de selección entre quienes pertenecen al grupo de alto rendimiento oculto. Las diferencias incluyen el cero cuando su signo varía entre particiones. La figura resume las razones de selección:

![Medianas e intervalos de las razones de selección entre 200 particiones](reports/v2_seleccion_intervalos.svg)

En estas particiones, el modelo entrenado con notas y género muestra una brecha de oportunidad de género negativa en todo el intervalo resumido. Al quitar el género, el intervalo incluye cero, pero persiste una diferencia asociada a jornada reducida. La rúbrica simulada da un resultado parecido al modelo sin género: al compararlos por semilla, su brecha de oportunidad fue menor en el 47 % de las particiones para género y en el 57 % para jornada. No hay evidencia estable de que supere al modelo sin género en este experimento.

La comparación con la rúbrica es circular por diseño: su puntuación se genera directamente desde el rendimiento real oculto, con ruido pero sin penalización de grupo. Es un escenario idealizado para ilustrar qué ocurriría bajo esa condición; **no demuestra que una rúbrica real reduzca el sesgo**. Las penalizaciones de `0,30` y `0,20` son parámetros inventados para explorar una situación visible, no efectos estimados en empresas ni en estudios de campo.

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

### Abrir la aplicación visual

Con el entorno virtual activado y desde la carpeta raíz del proyecto, inicia el panel local:

```bash
python app.py
```

Abre `http://127.0.0.1:8501` en el navegador. La sección de simulación permite cambiar el tamaño, la semilla y las penalizaciones. Más abajo está la auditoría de CSV local. El servidor escucha solo en el propio equipo y no requiere dependencias adicionales a las de `requirements.txt`. Para cerrarlo, vuelve a la terminal y pulsa `Ctrl+C`.

### Auditar un CSV de evaluaciones

La aplicación incluye un **prototipo exploratorio** para cargar un CSV depurado desde el panel. El archivo se procesa en memoria en el propio equipo y no se guarda. La aplicación devuelve únicamente métricas agregadas; no muestra filas individuales. El tamaño máximo es 5 MB y se requieren al menos 20 filas. El ejemplo publicado es ficticio; esta función no está validada para valorar supervisores reales ni para tomar decisiones laborales.

Usa la [plantilla CSV](data/plantilla_auditoria_real.csv) o prepara un archivo con estos encabezados:

| Columna | Requisito | Uso |
|---|---|---|
| `nota_supervisor` | Obligatoria; número de 1 a 5 | La app considera “nota alta” la nota igual o superior al umbral elegido (por defecto, 4). |
| `genero` | Opcional; al menos dos categorías | Compara los porcentajes de nota alta entre categorías. |
| `jornada_reducida` | Opcional; al menos dos categorías | Compara los porcentajes de nota alta entre categorías. |
| `rendimiento_independiente` | Opcional; número donde más alto significa mejor rendimiento | Usa el 30 % superior como referencia de alto rendimiento y calcula AUC, igualdad de oportunidad y odds igualadas. |

Para probar la carga, usa [120 evaluaciones completamente ficticias](data/demo_evaluaciones_ficticias.csv). No son datos de ninguna empresa ni de personas reales; incluyen diferencias creadas a propósito para que el panel muestre cómo cambian las métricas. `data/real/` está reservado a archivos locales y Git ignora su contenido; esa carpeta no debe incluir datos personales en commits.

Incluye al menos una de las columnas de grupo (`genero` o `jornada_reducida`). Puedes usar nombres de categoría como `mujer` y `hombre`, o `sí` y `no`; la app compara las categorías presentes. El ejemplo usa una fila por evaluación. Si hay menos de 20 personas en una categoría, el panel lo advertirá y sus porcentajes pueden ser inestables.

Antes de cargar datos, elimina nombres, correos, números de empleado, comentarios y cualquier otra información identificable; conserva solo las columnas necesarias. Usa únicamente datos que tengas autorización para analizar. Si no incluyes `rendimiento_independiente`, la app solo describe diferencias entre notas: **no puede determinar si reflejan sesgo**. Con esa columna, considera como “alto rendimiento” a quienes están en el percentil 70 o superior de la medida; los empates en el corte pueden hacer que el grupo incluya más del 30 %. Incluso con esa referencia, una diferencia es una señal para investigar, no una prueba automática de discriminación ni una conclusión sobre un supervisor individual.

Este modo no entrena un modelo predictivo ni recomienda decisiones de contratación, promoción o desempeño. Audita diferencias agregadas. Para un trabajo académico público, usa el ejemplo sintético. Cualquier uso de datos laborales reales requiere una revisión institucional y organizativa previa, garantías de privacidad y autorización adecuada; no uses el panel para concluir que una persona concreta actuó con sesgo. El CSV se transmite solo al servidor local en `127.0.0.1`; la aplicación no lo guarda, no registra su contenido y no lo envía a Internet.

También puedes ejecutar la simulación y la auditoría directamente desde la terminal:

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

Para repetir 200 particiones de la misma empresa sintética y regenerar la tabla y la figura:

```bash
python -m src.replicas_v2 --repetitions 200
```

Esto actualiza `reports/v2_replicas.json` y `reports/v2_seleccion_intervalos.svg`. El análisis mantiene fijo el conjunto simulado y cambia la partición estratificada; no estima variación entre empresas o parámetros.

El repositorio contiene código fuente, no un modelo preentrenado. En la simulación, cada ejecución genera datos y vuelve a ajustar los modelos con la semilla configurada. En el modo CSV, la aplicación calcula una auditoría de las notas cargadas, sin entrenar un predictor.

## Limitaciones

La simulación usa datos **sintéticos** y parámetros definidos para el experimento; no estima cuánto sesgo hay en una empresa real. Las penalizaciones `0,30` y `0,20` son decisiones de diseño sin calibración empírica. Los 200 resultados describen únicamente la estabilidad ante particiones distintas de un conjunto sintético fijo, no la incertidumbre entre poblaciones. La rúbrica comparada se genera sin penalización por construcción; la mejora de una rúbrica aplicada tendría que probarse con criterios laborales válidos, consistentes e independientes. El modo CSV es un prototipo local no validado: aun con una medida independiente de rendimiento, sus resultados son señales descriptivas que requieren revisión contextual y de privacidad. Ninguna función está validada para decisiones de personal.

## Próximos pasos

- Repetir el análisis con varios conjuntos sintéticos y tamaños de penalización para estimar sensibilidad a los parámetros.
- Incorporar el apoyo del supervisor y un análisis factorial confirmatorio de las escalas.
- Repetir las auditorías con distintos periodos, definiciones de “nota alta” y medidas de rendimiento independientes.
- Ampliar el análisis para evaluar diferencias entre supervisores, controlando por puesto y periodo.

## Herramientas

V2 y el panel CSV: Python (NumPy, pandas y scikit-learn; ver `requirements.txt`). La V1 se describe como resultado histórico y no está reproducible con los archivos actuales. El cuaderno `src/01_simulador.ipynb` es una introducción, no el script completo ni una fuente para reproducir los resultados de V1.

## Licencia

MIT
