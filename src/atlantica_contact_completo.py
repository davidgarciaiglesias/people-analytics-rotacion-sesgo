# ============================================================
# Atlántica Contact: simulación y análisis completo (sin sesgo de género)
# Ejecución: python src/atlantica_contact_completo.py  (o pegado en una celda de Colab).
# ============================================================
# Dependencias: ver requirements.txt (en Colab: !pip install lifelines)

import numpy as np
import pandas as pd
from pathlib import Path
import statsmodels.formula.api as smf
from lifelines import CoxPHFitter
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

try:
    ROOT = Path(__file__).resolve().parents[1]
except NameError:  # Al pegar el archivo en una celda de Google Colab.
    ROOT = Path.cwd()
OUTPUT_DIR = ROOT / "data" / "v1"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(2026)   # semilla: mismos datos cada vez
n = 1500                            # número de empleados


# ------------------------------------------------------------
# PARTE 1. Empleados y datos demográficos
# ------------------------------------------------------------
empresa = pd.DataFrame({
    "id": range(1, n + 1),
    "edad": rng.normal(34, 8, n).round().clip(20, 60).astype(int),
    "genero": rng.choice(["mujer", "hombre"], size=n, p=[0.58, 0.42]),
    "departamento": rng.choice(
        ["Atención", "Ventas", "Soporte", "Backoffice"],
        size=n, p=[0.50, 0.20, 0.20, 0.10],
    ),
})

# Jornada reducida: variable demográfica sin ningún efecto sobre las notas
empresa["jornada_reducida"] = (
    rng.random(n) < np.where(empresa["genero"] == "mujer", 0.25, 0.08)
).astype(int)


# ------------------------------------------------------------
# PARTE 2. Modelo verdadero (JD-R): lo que solo "sabe" el simulador
# ------------------------------------------------------------
efecto_demandas = {"Atención": 0.30, "Ventas": 0.20, "Soporte": 0.10, "Backoffice": -0.20}
efecto_autonomia = {"Atención": -0.30, "Ventas": -0.10, "Soporte": 0.0, "Backoffice": 0.20}

empresa["demandas"] = empresa["departamento"].map(efecto_demandas) + rng.normal(0, 1, n)
empresa["autonomia"] = empresa["departamento"].map(efecto_autonomia) + rng.normal(0, 1, n)

empresa["burnout"] = (
    0.50 * empresa["demandas"] - 0.35 * empresa["autonomia"] + rng.normal(0, 0.7, n)
)
empresa["engagement"] = (
    0.45 * empresa["autonomia"] - 0.30 * empresa["burnout"] + rng.normal(0, 0.7, n)
)
empresa["rendimiento_real"] = (
    -0.30 * empresa["burnout"] + 0.35 * empresa["engagement"] + rng.normal(0, 0.85, n)
)

# La nota del jefe refleja el rendimiento real más algo de ruido (sin sesgo)
empresa["evaluacion_supervisor"] = empresa["rendimiento_real"] + rng.normal(0, 0.6, n)
cortes = empresa["evaluacion_supervisor"].quantile([0.10, 0.30, 0.70, 0.90]).values
empresa["evaluacion_1_5"] = np.digitize(empresa["evaluacion_supervisor"], cortes) + 1


# ------------------------------------------------------------
# PARTE 3. Cuestionarios: de números exactos a ítems Likert 1-5
# ------------------------------------------------------------
def crear_escala(latente, prefijo, n_items, carga):
    z = (latente - latente.mean()) / latente.std()
    items = pd.DataFrame(index=latente.index)
    for i in range(1, n_items + 1):
        ruido = rng.normal(0, np.sqrt(1 - carga**2), len(z))
        continuo = carga * z + ruido
        items[f"{prefijo}_{i}"] = np.digitize(continuo, [-1.2, -0.4, 0.4, 1.2]) + 1
    return items

def alfa_cronbach(items):
    k = items.shape[1]
    var_items = items.var(ddof=1).sum()
    var_total = items.sum(axis=1).var(ddof=1)
    return (k / (k - 1)) * (1 - var_items / var_total)

burn = crear_escala(empresa["burnout"], "burn", 5, 0.75)
eng = crear_escala(empresa["engagement"], "eng", 5, 0.75)
dem = crear_escala(empresa["demandas"], "dem", 4, 0.70)
aut = crear_escala(empresa["autonomia"], "aut", 4, 0.70)
empresa = pd.concat([empresa, burn, eng, dem, aut], axis=1)

print("=== FIABILIDAD DE LAS ESCALAS (alfa de Cronbach) ===")
for nombre, escala in [("Burnout", burn), ("Engagement", eng), ("Demandas", dem), ("Autonomía", aut)]:
    print(f"{nombre:<11}: {alfa_cronbach(escala):.3f}")


# ------------------------------------------------------------
# PARTE 4. Rotación (supervivencia con censura a los 24 meses)
# ------------------------------------------------------------
zb = (empresa["burnout"] - empresa["burnout"].mean()) / empresa["burnout"].std()
ze = (empresa["engagement"] - empresa["engagement"].mean()) / empresa["engagement"].std()

riesgo_mensual = 0.024 * np.exp(0.50 * zb - 0.40 * ze)
tiempo_salida = rng.exponential(1 / riesgo_mensual)

empresa["salio"] = (tiempo_salida <= 24).astype(int)
empresa["tiempo_hasta_salida"] = np.minimum(tiempo_salida, 24).round(1)

print("\nProporción que se fue en 24 meses:", round(empresa["salio"].mean(), 3))


# ------------------------------------------------------------
# PARTE 5. Separar lo visible de lo oculto y guardar los CSV
# ------------------------------------------------------------
columnas_visibles = (
    ["id", "edad", "genero", "departamento", "jornada_reducida"]
    + [c for c in empresa.columns if c.startswith(("burn_", "eng_", "dem_", "aut_"))]
    + ["evaluacion_1_5", "salio", "tiempo_hasta_salida"]
)
columnas_ocultas = ["id", "demandas", "autonomia", "burnout", "engagement",
                    "rendimiento_real", "evaluacion_supervisor"]

datos_visibles = empresa[columnas_visibles].copy()
verdad_oculta = empresa[columnas_ocultas].copy()

visible_path = OUTPUT_DIR / "datos_visibles.csv"
hidden_path = OUTPUT_DIR / "verdad_oculta.csv"
datos_visibles.to_csv(visible_path, index=False)
verdad_oculta.to_csv(hidden_path, index=False)
print("\nDatos visibles:", datos_visibles.shape, "| Verdad oculta:", verdad_oculta.shape)

# Descarga a tu ordenador (solo funciona dentro de Colab)
try:
    from google.colab import files
    files.download(str(visible_path))
    files.download(str(hidden_path))
except ImportError:
    pass


# ------------------------------------------------------------
# PARTE 6. Análisis: trabajamos SOLO con lo visible
# ------------------------------------------------------------
datos = datos_visibles.copy()
datos["burnout"] = datos[[f"burn_{i}" for i in range(1, 6)]].mean(axis=1)
datos["engagement"] = datos[[f"eng_{i}" for i in range(1, 6)]].mean(axis=1)
datos["demandas"] = datos[[f"dem_{i}" for i in range(1, 5)]].mean(axis=1)
datos["autonomia"] = datos[[f"aut_{i}" for i in range(1, 5)]].mean(axis=1)

for col in ["burnout", "engagement", "demandas", "autonomia"]:
    datos[col] = (datos[col] - datos[col].mean()) / datos[col].std()

print("\n=== REGRESIÓN: burnout ~ demandas + autonomía ===")
modelo = smf.ols("burnout ~ demandas + autonomia", data=datos).fit()
print(modelo.summary().tables[1])

print("\n=== REGRESIÓN: nota del jefe ~ burnout + engagement ===")
modelo_nota = smf.ols("evaluacion_1_5 ~ burnout + engagement + C(departamento)", data=datos).fit()
print(modelo_nota.summary().tables[1])


# ------------------------------------------------------------
# PARTE 7. Análisis de supervivencia (modelo de Cox)
# ------------------------------------------------------------
datos["tiempo_hasta_salida"] = datos["tiempo_hasta_salida"].clip(lower=0.1)

print("\n=== MODELO DE COX: rotación ===")
cox = CoxPHFitter()
cox.fit(
    datos[["tiempo_hasta_salida", "salio", "burnout", "engagement"]],
    duration_col="tiempo_hasta_salida",
    event_col="salio",
)
cox.print_summary()


# ------------------------------------------------------------
# PARTE 8. Algoritmo: predecir "alto potencial" (nota 4 o 5)
# ------------------------------------------------------------
datos["alto_potencial"] = (datos["evaluacion_1_5"] >= 4).astype(int)
y = datos["alto_potencial"]

base = ["edad", "jornada_reducida", "burnout", "engagement", "demandas", "autonomia"]
X = pd.get_dummies(datos[base + ["departamento"]], drop_first=True, dtype=int)

idx_tr, idx_te = train_test_split(datos.index, test_size=0.3, random_state=2026, stratify=y)

algoritmo = LogisticRegression(max_iter=1000).fit(X.loc[idx_tr], y.loc[idx_tr])
puntuacion = algoritmo.predict_proba(X.loc[idx_te])[:, 1]

print("\n=== ALGORITMO DE ALTO POTENCIAL ===")
print("AUC (frente a las notas del jefe):", round(roc_auc_score(y.loc[idx_te], puntuacion), 3))

# Comparación con la verdad oculta: ¿acierta con el rendimiento REAL?
verdad = verdad_oculta.set_index("id")["rendimiento_real"]
real = datos["id"].map(verdad)
top_real = (real >= real.quantile(0.70)).astype(int)

seleccionado = pd.Series(puntuacion >= np.quantile(puntuacion, 0.70), index=idx_te)
print("Entre los seleccionados, % que es top de verdad:",
      round(top_real.loc[idx_te][seleccionado].mean(), 3), "(al azar saldría ~0.30)")
