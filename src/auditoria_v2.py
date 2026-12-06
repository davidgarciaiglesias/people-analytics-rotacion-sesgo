"""Simulación reproducible de sesgo en evaluaciones de supervisión.

La función de entrenamiento recibe exclusivamente el conjunto visible. La
verdad oculta se usa después, en la auditoría, para evaluar el rendimiento.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


@dataclass(frozen=True)
class SimulationConfig:
    n_employees: int = 1500
    seed: int = 2026
    penalty_women: float = 0.30
    penalty_reduced_hours: float = 0.20
    supervisor_noise_sd: float = 0.60
    structured_measure_noise_sd: float = 0.75
    test_size: float = 0.30


NUMERIC_FEATURES = [
    "edad", "jornada_reducida", "burn_1", "burn_2", "burn_3", "burn_4", "burn_5",
    "eng_1", "eng_2", "eng_3", "eng_4", "eng_5", "dem_1", "dem_2", "dem_3", "dem_4",
    "aut_1", "aut_2", "aut_3", "aut_4",
]
BASE_CATEGORICAL_FEATURES = ["departamento"]


def _scale_items(rng: np.random.Generator, latent: np.ndarray, prefix: str,
                 n_items: int, loading: float) -> pd.DataFrame:
    z = (latent - latent.mean()) / latent.std(ddof=0)
    values: dict[str, np.ndarray] = {}
    for i in range(1, n_items + 1):
        error = rng.normal(0, np.sqrt(1 - loading**2), len(z))
        values[f"{prefix}_{i}"] = np.digitize(loading * z + error, [-1.2, -0.4, 0.4, 1.2]) + 1
    return pd.DataFrame(values)


def simulate_data(config: SimulationConfig = SimulationConfig()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Devuelve (visible, oculta), con el mismo ID para unirlos solo al auditar."""
    if config.n_employees < 100:
        raise ValueError("n_employees debe ser al menos 100 para crear particiones estables")
    if min(config.penalty_women, config.penalty_reduced_hours,
           config.supervisor_noise_sd, config.structured_measure_noise_sd) < 0:
        raise ValueError("Las penalizaciones y desviaciones de ruido no pueden ser negativas")
    if not 0 < config.test_size < 0.5:
        raise ValueError("test_size debe estar entre 0 y 0.5")

    rng = np.random.default_rng(config.seed)
    n = config.n_employees
    gender = rng.choice(["mujer", "hombre"], size=n, p=[0.58, 0.42])
    department = rng.choice(
        ["Atención", "Ventas", "Soporte", "Backoffice"], size=n,
        p=[0.50, 0.20, 0.20, 0.10],
    )
    reduced_probability = np.where(gender == "mujer", 0.25, 0.08)
    reduced_hours = (rng.random(n) < reduced_probability).astype(int)
    age = rng.normal(34, 8, n).round().clip(20, 60).astype(int)

    demand_effect = {"Atención": 0.30, "Ventas": 0.20, "Soporte": 0.10, "Backoffice": -0.20}
    autonomy_effect = {"Atención": -0.30, "Ventas": -0.10, "Soporte": 0.0, "Backoffice": 0.20}
    demands = pd.Series(department).map(demand_effect).to_numpy() + rng.normal(0, 1, n)
    autonomy = pd.Series(department).map(autonomy_effect).to_numpy() + rng.normal(0, 1, n)
    burnout = 0.50 * demands - 0.35 * autonomy + rng.normal(0, 0.7, n)
    engagement = 0.45 * autonomy - 0.30 * burnout + rng.normal(0, 0.7, n)
    true_performance = -0.30 * burnout + 0.35 * engagement + rng.normal(0, 0.85, n)

    supervisor_score = (
        true_performance
        - config.penalty_women * (gender == "mujer")
        - config.penalty_reduced_hours * reduced_hours
        + rng.normal(0, config.supervisor_noise_sd, n)
    )
    structured_score = true_performance + rng.normal(0, config.structured_measure_noise_sd, n)
    rating_cuts = np.quantile(supervisor_score, [0.10, 0.30, 0.70, 0.90])
    supervisor_rating = np.digitize(supervisor_score, rating_cuts) + 1

    burnout_items = _scale_items(rng, burnout, "burn", 5, 0.75)
    engagement_items = _scale_items(rng, engagement, "eng", 5, 0.75)
    demand_items = _scale_items(rng, demands, "dem", 4, 0.70)
    autonomy_items = _scale_items(rng, autonomy, "aut", 4, 0.70)

    z_burnout = (burnout - burnout.mean()) / burnout.std(ddof=0)
    z_engagement = (engagement - engagement.mean()) / engagement.std(ddof=0)
    monthly_hazard = 0.024 * np.exp(0.50 * z_burnout - 0.40 * z_engagement)
    time_to_exit_raw = rng.exponential(1 / monthly_hazard)

    visible = pd.concat([
        pd.DataFrame({
            "id": np.arange(1, n + 1), "edad": age, "genero": gender,
            "departamento": department, "jornada_reducida": reduced_hours,
            "evaluacion_supervisor": supervisor_score,
            "evaluacion_1_5": supervisor_rating,
            # Criterio alternativo: rúbrica estructurada, simulada como señal
            # observable del rendimiento y sin penalización de grupo.
            "criterio_estructurado": structured_score,
            "salio": (time_to_exit_raw <= 24).astype(int),
            "tiempo_hasta_salida": np.minimum(time_to_exit_raw, 24).round(1),
        }), burnout_items, engagement_items, demand_items, autonomy_items,
    ], axis=1)

    hidden = pd.DataFrame({
        "id": np.arange(1, n + 1), "demandas": demands, "autonomia": autonomy,
        "burnout": burnout, "engagement": engagement,
        "rendimiento_real": true_performance,
    })
    return visible, hidden


def selection_at_top_fraction(scores: pd.Series | np.ndarray, fraction: float = 0.30) -> np.ndarray:
    """Selecciona exactamente la fracción superior, con desempate estable."""
    values = np.asarray(scores, dtype=float)
    if values.ndim != 1 or len(values) == 0:
        raise ValueError("scores debe ser un vector no vacío")
    if not 0 < fraction <= 1:
        raise ValueError("fraction debe estar en (0, 1]")
    count = max(1, int(np.ceil(len(values) * fraction)))
    chosen = np.argsort(-values, kind="stable")[:count]
    mask = np.zeros(len(values), dtype=int)
    mask[chosen] = 1
    return mask


def _group_rates(y_true: np.ndarray, y_selected: np.ndarray,
                 group: np.ndarray, first: str, second: str) -> dict[str, Any]:
    rates: dict[str, dict[str, float | int | None]] = {}
    for label in (first, second):
        mask = group == label
        positives = mask & (y_true == 1)
        negatives = mask & (y_true == 0)
        rates[label] = {
            "n": int(mask.sum()),
            "selection_rate": float(y_selected[mask].mean()) if mask.any() else None,
            "true_positive_rate": float(y_selected[positives].mean()) if positives.any() else None,
            "false_positive_rate": float(y_selected[negatives].mean()) if negatives.any() else None,
        }
    a, b = rates[first], rates[second]
    selection_gap = a["selection_rate"] - b["selection_rate"]
    tpr_gap = a["true_positive_rate"] - b["true_positive_rate"]
    fpr_gap = a["false_positive_rate"] - b["false_positive_rate"]
    ratio = (min(a["selection_rate"], b["selection_rate"]) /
             max(a["selection_rate"], b["selection_rate"])) if max(a["selection_rate"], b["selection_rate"]) else None
    return {
        "groups": rates,
        "selection_rate_ratio": float(ratio) if ratio is not None else None,
        "demographic_parity_difference": float(selection_gap),
        "equal_opportunity_difference": float(tpr_gap),
        "equalized_odds_difference": float(max(abs(tpr_gap), abs(fpr_gap))),
        "false_positive_rate_difference": float(fpr_gap),
    }


def _fit_model(train: pd.DataFrame, target: np.ndarray, include_gender: bool) -> Any:
    numeric = NUMERIC_FEATURES.copy()
    categorical = BASE_CATEGORICAL_FEATURES.copy()
    if include_gender:
        categorical.append("genero")
    transform = ColumnTransformer([
        ("numeric", StandardScaler(), numeric),
        ("categorical", OneHotEncoder(handle_unknown="ignore"), categorical),
    ])
    model = make_pipeline(transform, LogisticRegression(max_iter=1000, random_state=2026))
    model.fit(train[numeric + categorical], target)
    return model


def _audit_one_model(name: str, model: Any, visible: pd.DataFrame, hidden: pd.DataFrame,
                     train_ids: np.ndarray, test_ids: np.ndarray,
                     target_column: str) -> dict[str, Any]:
    is_mitigated = target_column == "target_estructurado"
    include_gender = False if is_mitigated else name.endswith("con_genero")
    features = NUMERIC_FEATURES + BASE_CATEGORICAL_FEATURES + (["genero"] if include_gender else [])
    test_visible = visible.set_index("id").loc[test_ids]
    test_hidden = hidden.set_index("id").loc[test_ids]
    scores = model.predict_proba(test_visible[features])[:, 1]
    selected = selection_at_top_fraction(scores, 0.30)

    # La etiqueta real solo se crea después de predecir; nunca entra en el ajuste.
    true_cut = test_hidden["rendimiento_real"].quantile(0.70)
    true_high_performance = (test_hidden["rendimiento_real"].to_numpy() >= true_cut).astype(int)
    supervisor_auc = None
    if target_column == "target_supervisor":
        supervisor_auc = float(roc_auc_score(
            (test_visible["evaluacion_1_5"].to_numpy() >= 4).astype(int), scores
        ))
    else:
        structured_cut = visible.set_index("id").loc[train_ids, "criterio_estructurado"].quantile(0.70)
        structured_auc = float(roc_auc_score(
            (test_visible["criterio_estructurado"].to_numpy() >= structured_cut).astype(int), scores
        ))

    return {
        "modelo": name,
        "auc_objetivo_supervisor": supervisor_auc,
        "auc_criterio_estructurado": structured_auc if is_mitigated else None,
        "auc_rendimiento_real_oculto": float(roc_auc_score(true_high_performance, scores)),
        "fraccion_seleccionada": float(selected.mean()),
        "auditorias": {
            "genero_mujer_vs_hombre": _group_rates(
                true_high_performance, selected, test_visible["genero"].to_numpy(), "mujer", "hombre"
            ),
            "jornada_reducida_si_vs_no": _group_rates(
                true_high_performance, selected, test_visible["jornada_reducida"].to_numpy(), 1, 0
            ),
        },
    }


def run_audit(
    config: SimulationConfig = SimulationConfig(), *, split_seed: int | None = None,
    dataset: tuple[pd.DataFrame, pd.DataFrame] | None = None,
) -> dict[str, Any]:
    """Audita una simulación; ``dataset`` permite repetir particiones del mismo conjunto."""
    visible, hidden = simulate_data(config) if dataset is None else dataset
    # El objetivo supervisor es la categoría 4 o 5; el criterio alternativo
    # se etiqueta desde el conjunto de entrenamiento para evitar fuga del test.
    y_supervisor = (visible["evaluacion_1_5"] >= 4).astype(int).to_numpy()
    all_ids = visible["id"].to_numpy()
    train_ids, test_ids = train_test_split(
        all_ids, test_size=config.test_size,
        random_state=config.seed if split_seed is None else split_seed,
        stratify=y_supervisor,
    )
    visible_by_id = visible.set_index("id")
    train = visible_by_id.loc[train_ids]
    y_train = (train["evaluacion_1_5"] >= 4).astype(int).to_numpy()

    no_gender = _fit_model(train, y_train, include_gender=False)
    with_gender = _fit_model(train, y_train, include_gender=True)
    structured_cut = train["criterio_estructurado"].quantile(0.70)
    y_structured = (train["criterio_estructurado"] >= structured_cut).astype(int).to_numpy()
    mitigated = _fit_model(train, y_structured, include_gender=False)

    models = [
        _audit_one_model("supervisor_sin_genero", no_gender, visible, hidden,
                         train_ids, test_ids, "target_supervisor"),
        _audit_one_model("supervisor_con_genero", with_gender, visible, hidden,
                         train_ids, test_ids, "target_supervisor"),
        _audit_one_model("mitigacion_criterio_estructurado_sin_genero", mitigated,
                         visible, hidden, train_ids, test_ids, "target_estructurado"),
    ]
    return {
        "version": "2.0-stage-2",
        "configuracion": asdict(config),
        "semilla_particion": config.seed if split_seed is None else split_seed,
        "n_visible": int(len(visible)),
        "n_oculta": int(len(hidden)),
        "n_train": int(len(train_ids)),
        "n_test": int(len(test_ids)),
        "separacion_validada": bool(
            set(visible.columns).isdisjoint({"rendimiento_real", "burnout", "engagement", "demandas", "autonomia"})
            and set(visible["id"]) == set(hidden["id"])
        ),
        "modelos": models,
        "nota_metodologica": (
            "El criterio estructurado es una señal sintética, observable y sin penalización de grupo; "
            "representa una evaluación laboral basada en rúbrica. La verdad oculta se reserva para auditoría."
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Auditoría reproducible de sesgo en Atlántica Contact")
    parser.add_argument("--n-employees", type=int, default=1500)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--penalty-women", type=float, default=0.30)
    parser.add_argument("--penalty-reduced-hours", type=float, default=0.20)
    args = parser.parse_args()
    result = run_audit(SimulationConfig(
        n_employees=args.n_employees,
        seed=args.seed,
        penalty_women=args.penalty_women,
        penalty_reduced_hours=args.penalty_reduced_hours,
    ))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
