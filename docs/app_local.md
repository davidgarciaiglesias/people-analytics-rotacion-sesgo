# Guía de la aplicación local

## Iniciar el panel

Instala las dependencias desde la raíz del proyecto y ejecuta:

```bash
python app.py
```

Abre `http://127.0.0.1:8501`. El panel incluye la simulación V2 y un prototipo para probar resúmenes de equidad con un CSV. Se ejecuta localmente; para detenerlo, pulsa `Ctrl+C` en la terminal.

## Probar la carga CSV

Usa el [ejemplo con 120 evaluaciones ficticias](../data/demo_evaluaciones_ficticias.csv). No contiene datos de una empresa ni de personas reales; las diferencias entre grupos se incluyeron a propósito para comprobar la pantalla. También puedes descargar la [plantilla vacía](../data/plantilla_auditoria_real.csv).

| Columna | Requisito | Uso |
|---|---|---|
| `nota_supervisor` | Obligatoria; nota numérica de 1 a 5 | La app considera alta la nota igual o superior al umbral elegido (por defecto, 4). |
| `genero` | Opcional; al menos dos categorías | Compara las tasas de nota alta entre categorías. |
| `jornada_reducida` | Opcional; al menos dos categorías | Compara las tasas de nota alta entre categorías. Puedes usar `0` y `1`. |
| `rendimiento_independiente` | Opcional; valor numérico, más alto significa mejor rendimiento | Toma el percentil 70 como referencia de alto rendimiento y calcula AUC, igualdad de oportunidad y odds igualadas. |

Se requiere una fila por evaluación y al menos 20 filas. Si no incluyes la medida independiente, el panel solo describe las notas. Aun incluyéndola, sus métricas son descriptivas y no prueban que exista sesgo.

El prototipo no está validado para analizar datos laborales reales ni para evaluar supervisores o apoyar decisiones de empleo. Para la demostración pública, usa únicamente el archivo ficticio. La aplicación no muestra filas individuales ni guarda el contenido del CSV; Git ignora los archivos que se coloquen en `data/real/` o los CSV de salida de V1 en `data/v1/`.

