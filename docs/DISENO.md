# Diseño del mundo simulado

## 1. La empresa
**Atlántica Contact** es un contact center ficticio de servicios al cliente con **1.500 empleados**. Elegí este sector porque tiene alta carga emocional, mucha rotación y estructuras de evaluación jerárquicas, donde el burnout y el sesgo en evaluaciones son realistas.

Seguimiento de **24 meses**. Semilla aleatoria fija: `2026`.

## 2. Variables demográficas
| Variable | Cómo se genera |
|---|---|
| `genero` | 58 % mujeres, 42 % hombres (varía por departamento, ver abajo) |
| `edad` | Normal(34, 8), recortada entre 20 y 60 |
| `antiguedad_meses` | Gamma con media ~30, recortada entre 1 y 120 |
| `departamento` | Atención al cliente 45 %, Ventas 20 %, Soporte técnico 15 %, Backoffice 10 %, Calidad y formación 5 %, Analítica/IT 5 % |
| `jornada_reducida` | Mujeres 25 %, hombres 8 % (**variable proxy**) |

Proporción de mujeres por departamento: Atención 70 %, Ventas 55 %, Soporte técnico 30 %, Backoffice 65 %, Calidad 60 %, Analítica/IT 30 %.

## 3. Modelo verdadero (JD-R)
Todas las variables latentes están estandarizadas (media 0, desviación 1). `e` es ruido normal independiente.

| Ecuación | Valor |
|---|---|
| `demandas` | efecto del departamento + e (Atención +0,30, Ventas +0,20, Soporte +0,10, IT 0, Backoffice −0,20, Calidad −0,30) |
| `autonomia` | efecto del departamento + e (Atención −0,30, Ventas −0,10, Soporte 0, Backoffice +0,20, Calidad +0,30, IT +0,40) |
| `apoyo_supervisor` | 0,20 × autonomia + e |
| `burnout` | **+0,50** × demandas **−0,35** × autonomia **−0,25** × apoyo + e (sd 0,70) |
| `engagement` | **+0,45** × autonomia **+0,35** × apoyo **−0,30** × burnout + e (sd 0,70) |
| `rendimiento_real` | **−0,30** × burnout **+0,35** × engagement **+0,10** × antigüedad (estandarizada) + e (sd 0,85). **El género no influye** |

## 4. Sesgo oculto (lo que hay que descubrir)
```
evaluacion_supervisor = rendimiento_real
                        − 0,30 × (mujer)
                        − 0,20 × (jornada_reducida)
                        + e (sd 0,60)
```
- **Sesgo directo:** a igual rendimiento real, las mujeres reciben 0,30 desviaciones típicas menos.
- **Sesgo por proxy:** quien tiene jornada reducida recibe 0,20 menos. Como esta variable es mucho más frecuente en mujeres, el sesgo sobrevive aunque quitemos el género del algoritmo.
- La evaluación se convierte en escala de 1 a 5 por tramos, como en una evaluación real.

## 5. Rotación (supervivencia)
- Tiempo hasta la salida con **modelo de riesgos proporcionales** (distribución exponencial).
- `log(HR) = 0,50 × burnout − 0,40 × engagement`
- Línea base: ~25 % de salidas al año (λ ≈ 0,024 por mes).
- Quien no sale en 24 meses queda **censurado**.
- Columnas: `tiempo_hasta_salida` (meses), `salio` (0/1).

## 6. Medición (donde entra la psicometría)
Los constructos latentes no se observan: se miden con ítems tipo Likert 1-5.

| Escala | Nº ítems | Notas |
|---|---|---|
| Demandas | 4 | |
| Autonomía | 4 | |
| Apoyo del supervisor | 4 | |
| Burnout | 5 | 1 ítem con codificación inversa |
| Engagement | 5 | 1 ítem con codificación inversa |

- Ítem = carga (0,60-0,85) × latente + error, luego discretizado en 5 categorías.
- Una escala con cargas algo más bajas (~0,55) para tener un caso de fiabilidad mejorable.
- **3 % de valores perdidos** completamente al azar.

## 7. Lo que se le da al analista y lo que no
- **Visible:** demográficas, ítems, `evaluacion_supervisor`, `tiempo_hasta_salida`, `salio`.
- **Oculto (solo para verificar):** todas las latentes y `rendimiento_real`. Se guardan en un archivo aparte (`data/verdad_oculta.csv`).

## 8. Algoritmo a auditar (Fase 4)
- Modelo que predice "alto potencial" (evaluación en el 20 % superior), entrenado con el histórico de evaluaciones.
- Variables: escalas, antigüedad, edad, departamento, jornada reducida. Dos versiones: **con género** y **sin género** (*fairness through unawareness*).
- Referencia de verdad: el 20 % con mayor `rendimiento_real`.

## 9. Criterios de éxito
| Qué debo recuperar | Valor verdadero |
|---|---|
| Efectos del JD-R en burnout y engagement | Los de la sección 3 |
| HR de la rotación | exp(0,50) por desviación típica de burnout, exp(−0,40) por la de engagement |
| Sesgo en evaluaciones, controlando por rendimiento | −0,30 mujer, −0,20 jornada reducida |
| Impacto adverso del algoritmo | Cociente de selección mujeres/hombres claramente por debajo de 0,80 |
| Efecto de quitar el género | El sesgo persiste por el proxy |
