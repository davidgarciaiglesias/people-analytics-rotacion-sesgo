"""Auditoría agregada de evaluaciones desde un CSV local.

El archivo se procesa en memoria. Solo se devuelve un resumen por grupo;
no se conservan identificadores ni filas individuales.
"""

from __future__ import annotations

import csv
import io
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score


MAX_ROWS = 100_000
MIN_ROWS = 20
RATING_COLUMN = "nota_supervisor"
GROUP_COLUMNS = ("genero", "jornada_reducida")
PERFORMANCE_COLUMN = "rendimiento_independiente"


def _read_csv(csv_text: str) -> pd.DataFrame:
    if not csv_text.strip():
        raise ValueError("El CSV está vacío.")
    try:
        sample = csv_text[:8192]
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
        except csv.Error:
            delimiter = ","
        raw_headers = next(csv.reader(io.StringIO(sample), delimiter=delimiter), [])
        normalized_headers = [header.strip().lstrip("\ufeff") for header in raw_headers]
        if len(set(normalized_headers)) != len(normalized_headers):
            raise ValueError("Hay nombres de columna repetidos; cámbialos antes de cargar el archivo.")
        frame = pd.read_csv(
            io.StringIO(csv_text), sep=delimiter,
            decimal="," if delimiter == ";" else ".",
        )
    except (pd.errors.ParserError, UnicodeDecodeError) as error:
        raise ValueError("No se pudo leer el CSV. Guarda el archivo como CSV UTF-8.") from error
    frame.columns = [str(column).strip().lstrip("\ufeff") for column in frame.columns]
    if len(set(frame.columns)) != len(frame.columns):
        raise ValueError("Hay nombres de columna repetidos; cámbialos antes de cargar el archivo.")
    frame = frame.dropna(how="all")
    if len(frame) < MIN_ROWS:
        raise ValueError(f"El archivo debe tener al menos {MIN_ROWS} filas para un resumen básico.")
    if len(frame) > MAX_ROWS:
        raise ValueError(f"El archivo supera el límite de {MAX_ROWS:,} filas.")
    return frame


def _group_audit(group: pd.Series, selected: np.ndarray,
                 high_performance: np.ndarray | None) -> dict[str, Any]:
    values = group.astype(str).str.strip()
    labels = sorted(values.unique().tolist())
    if len(labels) < 2:
        raise ValueError(f"La columna '{group.name}' debe contener al menos dos grupos.")
    if len(labels) > 20:
        raise ValueError(
            f"La columna '{group.name}' tiene más de 20 categorías; usa una variable de grupo, no identificadores."
        )

    rates: dict[str, dict[str, Any]] = {}
    for label in labels:
        mask = values.to_numpy() == label
        record: dict[str, Any] = {
            "n": int(mask.sum()),
            "seleccionados": int(selected[mask].sum()),
            "porcentaje_seleccion": float(selected[mask].mean()),
        }
        if high_performance is not None:
            positive = mask & high_performance
            negative = mask & ~high_performance
            record["alto_rendimiento_n"] = int(positive.sum())
            record["seleccionados_alto_rendimiento"] = int(selected[positive].sum())
            record["oportunidad"] = float(selected[positive].mean()) if positive.any() else None
            record["seleccion_no_alto_rendimiento"] = (
                float(selected[negative].mean()) if negative.any() else None
            )
        rates[label] = record

    selection_by_label = {label: rates[label]["porcentaje_seleccion"] for label in labels}
    selection_low = min(labels, key=selection_by_label.get)
    selection_high = max(labels, key=selection_by_label.get)
    low_rate = selection_by_label[selection_low]
    high_rate = selection_by_label[selection_high]
    result: dict[str, Any] = {
        "columna": str(group.name),
        "grupos": rates,
        "grupo_menor_seleccion": selection_low,
        "grupo_mayor_seleccion": selection_high,
        "razon_seleccion_min_max": float(low_rate / high_rate) if high_rate else None,
        "diferencia_seleccion_menor_mayor": float(low_rate - high_rate),
    }

    if high_performance is not None:
        opportunity = {label: rates[label]["oportunidad"] for label in labels}
        valid_opportunity = [label for label in labels if opportunity[label] is not None]
        if len(valid_opportunity) >= 2:
            opportunity_low = min(valid_opportunity, key=opportunity.get)
            opportunity_high = max(valid_opportunity, key=opportunity.get)
            result["grupo_menor_oportunidad"] = opportunity_low
            result["grupo_mayor_oportunidad"] = opportunity_high
            result["diferencia_oportunidad_menor_mayor"] = float(
                opportunity[opportunity_low] - opportunity[opportunity_high]
            )
        else:
            result["grupo_menor_oportunidad"] = None
            result["grupo_mayor_oportunidad"] = None
            result["diferencia_oportunidad_menor_mayor"] = None

        tprs = [rates[label]["oportunidad"] for label in labels
                if rates[label]["oportunidad"] is not None]
        fprs = [rates[label]["seleccion_no_alto_rendimiento"] for label in labels
                if rates[label]["seleccion_no_alto_rendimiento"] is not None]
        result["diferencia_odds_igualadas"] = (
            float(max(max(tprs) - min(tprs), max(fprs) - min(fprs)))
            if len(tprs) >= 2 and len(fprs) >= 2 else None
        )
    return result


def audit_real_csv(csv_text: str, rating_threshold: float = 4.0) -> dict[str, Any]:
    """Resume brechas de selección en notas reales sin devolver datos individuales."""
    frame = _read_csv(csv_text)
    missing = [column for column in (RATING_COLUMN,) if column not in frame.columns]
    groups = [column for column in GROUP_COLUMNS if column in frame.columns]
    if missing:
        raise ValueError(
            "Falta la columna obligatoria 'nota_supervisor'. Usa la plantilla CSV del panel."
        )
    if not groups:
        raise ValueError("Incluye al menos una columna de grupo: 'genero' o 'jornada_reducida'.")
    if not 1 <= rating_threshold <= 5:
        raise ValueError("El umbral de nota debe estar entre 1 y 5.")

    rating = pd.to_numeric(frame[RATING_COLUMN], errors="coerce")
    if rating.isna().any() or not rating.between(1, 5).all():
        raise ValueError("'nota_supervisor' debe contener notas numéricas entre 1 y 5, sin celdas vacías.")
    selected = rating.to_numpy(dtype=float) >= rating_threshold
    if not selected.any() or selected.all():
        raise ValueError("Con ese umbral deben quedar personas seleccionadas y no seleccionadas; prueba otro umbral.")

    for column in groups:
        if frame[column].isna().any() or frame[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"La columna '{column}' contiene grupos vacíos.")

    high_performance: np.ndarray | None = None
    auc: float | None = None
    if PERFORMANCE_COLUMN in frame.columns:
        performance = pd.to_numeric(frame[PERFORMANCE_COLUMN], errors="coerce")
        if performance.isna().any():
            raise ValueError(
                "'rendimiento_independiente' debe tener un valor numérico en cada fila o quitar esa columna."
            )
        if performance.nunique() < 2:
            raise ValueError("'rendimiento_independiente' debe variar entre personas.")
        cutoff = float(performance.quantile(0.70))
        high_performance = performance.to_numpy(dtype=float) >= cutoff
        if len(np.unique(high_performance)) == 2:
            auc = float(roc_auc_score(high_performance, rating.to_numpy(dtype=float)))

    warnings = []
    if not 0.05 <= selected.mean() <= 0.95:
        warnings.append("El umbral selecciona una proporción muy pequeña o muy grande del conjunto.")
    for column in groups:
        sizes = frame[column].astype(str).str.strip().value_counts()
        if (sizes < 20).any():
            warnings.append(
                f"En '{column}' hay grupos con menos de 20 personas; sus porcentajes pueden variar mucho."
            )
    if high_performance is None:
        warnings.append(
            "Sin una medida independiente de rendimiento, las diferencias son descriptivas y no prueban sesgo."
        )

    return {
        "tipo": "auditoria_datos_reales",
        "n": int(len(frame)),
        "nota_umbral": float(rating_threshold),
        "n_seleccionados": int(selected.sum()),
        "porcentaje_seleccionado": float(selected.mean()),
        "auc_rendimiento_independiente": auc,
        "referencia_independiente": high_performance is not None,
        "grupos_auditados": [_group_audit(frame[column], selected, high_performance)
                            for column in groups],
        "advertencias": warnings,
        "nota_metodologica": (
            "El archivo se procesa en memoria local. Se devuelve solo este resumen agregado; "
            "no se conservan filas ni identificadores."
        ),
    }
