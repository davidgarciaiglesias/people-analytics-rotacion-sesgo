"""Repite la auditoría V2 en particiones distintas del mismo conjunto.

Los intervalos son percentiles entre particiones; no son intervalos de confianza
para una empresa ni abarcan la variación entre conjuntos sintéticos.
"""

from __future__ import annotations

import argparse
import json
import platform
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn

try:  # Permite ejecutar como módulo y como script desde la carpeta src.
    from .auditoria_v2 import SimulationConfig, run_audit, simulate_data
except ImportError:  # pragma: no cover - ruta de ejecución directa documentada
    from auditoria_v2 import SimulationConfig, run_audit, simulate_data


METRIC_KEYS = {
    "auc_rendimiento_real_oculto": ("auc_rendimiento_real_oculto",),
    "razon_seleccion_genero": (
        "auditorias", "genero_mujer_vs_hombre", "selection_rate_ratio",
    ),
    "diferencia_oportunidad_genero": (
        "auditorias", "genero_mujer_vs_hombre", "equal_opportunity_difference",
    ),
    "razon_seleccion_jornada": (
        "auditorias", "jornada_reducida_si_vs_no", "selection_rate_ratio",
    ),
    "diferencia_oportunidad_jornada": (
        "auditorias", "jornada_reducida_si_vs_no", "equal_opportunity_difference",
    ),
}

MODEL_NAMES = (
    "supervisor_sin_genero",
    "supervisor_con_genero",
    "mitigacion_criterio_estructurado_sin_genero",
)


def _at_path(value: dict[str, Any], path: tuple[str, ...]) -> float:
    for key in path:
        value = value[key]
    return float(value)


def _summarize(values: list[float]) -> dict[str, float]:
    q025, median, q975 = np.quantile(values, [0.025, 0.50, 0.975])
    return {
        "mediana": float(median),
        "percentil_2_5": float(q025),
        "percentil_97_5": float(q975),
    }


def run_repeated_audit(
    config: SimulationConfig = SimulationConfig(), repetitions: int = 200,
    vary_dataset: bool = False,
) -> dict[str, Any]:
    """Resume particiones repetidas, con conjunto fijo o nuevos datos por réplica."""
    if repetitions < 2:
        raise ValueError("repetitions debe ser al menos 2")

    values: dict[str, dict[str, list[float]]] = {
        model: {metric: [] for metric in METRIC_KEYS} for model in MODEL_NAMES
    }
    for offset in range(repetitions):
        replicate_config = replace(config, seed=config.seed + offset) if vary_dataset else config
        dataset = simulate_data(replicate_config)
        split_seed = (config.seed + repetitions + offset) if vary_dataset else (config.seed + offset)
        result = run_audit(
            replicate_config,
            split_seed=split_seed,
            dataset=dataset,
        )
        for model_result in result["modelos"]:
            name = model_result["modelo"]
            for metric, path in METRIC_KEYS.items():
                values[name][metric].append(_at_path(model_result, path))

    summaries = {
        model: {metric: _summarize(series) for metric, series in metrics.items()}
        for model, metrics in values.items()
    }
    threshold = 0.80
    rule_80_violations = {
        model: {
            "genero": float(np.mean(np.asarray(metrics["razon_seleccion_genero"]) < threshold)),
            "jornada_reducida": float(np.mean(np.asarray(metrics["razon_seleccion_jornada"]) < threshold)),
        }
        for model, metrics in values.items()
    }

    # Comparación emparejada por semilla. Una diferencia negativa en la
    # magnitud de brecha indica una brecha menor con la rúbrica simulada.
    comparisons: dict[str, Any] = {}
    reference = "supervisor_sin_genero"
    candidate = "mitigacion_criterio_estructurado_sin_genero"
    for comparison_name, comparator in (
        ("rubrica_vs_supervisor_sin_genero", reference),
        ("rubrica_vs_supervisor_con_genero", "supervisor_con_genero"),
    ):
        comparisons[comparison_name] = {}
        for label, metric in (
            ("auc_rendimiento_real_oculto", "auc_rendimiento_real_oculto"),
            ("magnitud_brecha_oportunidad_genero", "diferencia_oportunidad_genero"),
            ("magnitud_brecha_oportunidad_jornada", "diferencia_oportunidad_jornada"),
        ):
            baseline_values = values[comparator][metric]
            candidate_values = values[candidate][metric]
            if label == "auc_rendimiento_real_oculto":
                deltas = [new - old for new, old in zip(candidate_values, baseline_values)]
            else:
                deltas = [abs(new) - abs(old) for new, old in zip(candidate_values, baseline_values)]
            comparisons[comparison_name][label] = _summarize(deltas)
            if label != "auc_rendimiento_real_oculto":
                comparisons[comparison_name][label]["proporcion_replicas_con_brecha_menor"] = float(
                    np.mean(np.asarray(deltas) < 0)
                )
                comparisons[comparison_name][label]["proporcion_replicas_con_diferencia_mas_favorable"] = float(
                    np.mean(np.asarray(candidate_values) > np.asarray(baseline_values))
                )

    return {
        "version": "2.0-stage-2",
        "entorno": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "metodo_particion": (
            "train/test estratificado 70/30 por nota alta del supervisor; "
            + ("se genera un conjunto sintético nuevo en cada réplica"
               if vary_dataset else
               "se mantiene fijo el mismo conjunto sintético")
        ),
        "configuracion_base": {
            **config.__dict__,
            "repeticiones": repetitions,
            "modo": "nuevos_datos_por_repeticion" if vary_dataset else "conjunto_fijo_particiones_repetidas",
            "semilla_datos_inicial": config.seed,
            "semilla_datos_final": config.seed + repetitions - 1 if vary_dataset else config.seed,
            "semilla_particion_inicial": config.seed + repetitions if vary_dataset else config.seed,
            "semilla_particion_final": config.seed + 2 * repetitions - 1 if vary_dataset else config.seed + repetitions - 1,
            "conjunto_sintetico_fijo": not vary_dataset,
        },
        "resumen_por_modelo": summaries,
        "regla_80_como_referencia_descriptiva": {
            "umbral": threshold,
            "proporcion_replicas_con_razon_inferior": rule_80_violations,
            "nota": (
                "Proporción de réplicas cuya razón observada de selección min/max es inferior a 0,80. "
                "Es un indicador descriptivo sujeto a variación muestral, no una prueba de sesgo ni una conclusión legal."
            ),
        },
        "diferencias_emparejadas_rubrica_vs_supervisor_sin_genero": comparisons,
        "interpretacion_intervalos": (
            "Los percentiles 2,5 y 97,5 resumen la distribución de las métricas entre réplicas. "
            + ("Cada réplica genera un nuevo conjunto sintético y una partición distinta; "
               "no son intervalos de confianza para una población real."
               if vary_dataset else
               "Se mantiene un conjunto sintético fijo y cambia la partición; no son intervalos "
               "de confianza para una población real ni incorporan variación entre conjuntos.")
        ),
        "limite_mitigacion": (
            "La rúbrica es una señal sintética generada desde el rendimiento real sin "
            "penalización de grupo. La comparación prueba una condición idealizada, "
            "no la eficacia de una rúbrica aplicada en una organización."
        ),
    }


def write_selection_ratio_svg(summary: dict[str, Any], path: Path) -> None:
    """Crea una figura SVG de medianas e intervalos percentiles de razón."""
    model_labels = {
        "supervisor_sin_genero": "Supervisor, sin género",
        "supervisor_con_genero": "Supervisor, con género",
        "mitigacion_criterio_estructurado_sin_genero": "Rúbrica simulada, sin género",
    }
    panels = (
        ("razon_seleccion_genero", "Género"),
        ("razon_seleccion_jornada", "Jornada reducida"),
    )
    width, height = 1000, 570
    left, right = 260, 880
    plot_width = right - left
    x_max = 1.25
    top = 140
    panel_height = 175
    colors = ("#3567a8", "#ca6a48", "#39846f")
    n_repetitions = summary["configuracion_base"]["repeticiones"]
    repetition_label = (
        "réplicas con datos nuevos" if not summary["configuracion_base"]["conjunto_sintetico_fijo"]
        else "particiones del mismo conjunto"
    )
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">Razón de selección en {n_repetitions} {repetition_label}</title>',
        '<desc id="desc">Medianas e intervalos del percentil 2,5 al 97,5 para tres modelos; la línea vertical en uno representa tasas iguales.</desc>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        '<style>text{font-family:Arial,sans-serif;fill:#25324a}.title{font-size:23px;font-weight:700}.subtitle{font-size:14px;fill:#53627b}.label{font-size:14px}.tick{font-size:12px;fill:#68758a}.panel{font-size:17px;font-weight:700}</style>',
        '<text x="52" y="42" class="title">Razón de selección entre grupos</text>',
        f'<text x="52" y="68" class="subtitle">Mediana e intervalo percentil 2,5–97,5 · {n_repetitions} {repetition_label}</text>',
    ]
    for panel_index, (metric, panel_title) in enumerate(panels):
        panel_top = top + panel_index * panel_height
        axis_y = panel_top + 126
        elements.append(f'<text x="52" y="{panel_top + 3}" class="panel">{panel_title}</text>')
        for tick in (0, 0.25, 0.5, 0.75, 1.0, 1.25):
            x = left + plot_width * tick / x_max
            color = "#53627b" if tick == 1 else "#e4e9f0"
            dash = ' stroke-dasharray="5 5"' if tick == 1 else ""
            elements.append(f'<line x1="{x:.1f}" y1="{panel_top + 14}" x2="{x:.1f}" y2="{axis_y}" stroke="{color}"{dash}/>')
            elements.append(f'<text x="{x:.1f}" y="{axis_y + 20}" class="tick" text-anchor="middle">{tick:g}</text>')
        for model_index, model in enumerate(MODEL_NAMES):
            y = panel_top + 36 + model_index * 29
            stat = summary["resumen_por_modelo"][model][metric]
            x_low = left + plot_width * stat["percentil_2_5"] / x_max
            x_mid = left + plot_width * stat["mediana"] / x_max
            x_high = left + plot_width * stat["percentil_97_5"] / x_max
            elements.append(f'<text x="52" y="{y + 5}" class="label">{model_labels[model]}</text>')
            elements.append(f'<line x1="{x_low:.1f}" y1="{y}" x2="{x_high:.1f}" y2="{y}" stroke="{colors[model_index]}" stroke-width="4" stroke-linecap="round"/>')
            elements.append(f'<line x1="{x_low:.1f}" y1="{y - 6}" x2="{x_low:.1f}" y2="{y + 6}" stroke="{colors[model_index]}" stroke-width="2"/>')
            elements.append(f'<line x1="{x_high:.1f}" y1="{y - 6}" x2="{x_high:.1f}" y2="{y + 6}" stroke="{colors[model_index]}" stroke-width="2"/>')
            elements.append(f'<circle cx="{x_mid:.1f}" cy="{y}" r="6" fill="{colors[model_index]}" stroke="#ffffff" stroke-width="2"/>')
    elements.extend([
        '<text x="570" y="552" class="subtitle" text-anchor="middle">Razón menor/mayor (1 = tasas observadas iguales)</text>',
        '</svg>',
    ])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(elements), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Resume la auditoría V2 entre múltiples particiones")
    parser.add_argument("--repetitions", type=int, default=200)
    parser.add_argument("--vary-dataset", action="store_true", help="Genera una empresa sintética nueva en cada réplica")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--n-employees", type=int, default=1500)
    parser.add_argument("--penalty-women", type=float, default=0.30)
    parser.add_argument("--penalty-reduced-hours", type=float, default=0.20)
    parser.add_argument("--output", type=Path, default=Path("reports/v2_replicas.json"))
    parser.add_argument("--figure", type=Path, default=Path("reports/v2_seleccion_intervalos.svg"))
    args = parser.parse_args()
    result = run_repeated_audit(
        SimulationConfig(
            n_employees=args.n_employees,
            seed=args.seed,
            penalty_women=args.penalty_women,
            penalty_reduced_hours=args.penalty_reduced_hours,
        ),
        repetitions=args.repetitions,
        vary_dataset=args.vary_dataset,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_selection_ratio_svg(result, args.figure)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"\nFigura: {args.figure}")
    print(f"Resumen: {args.output}")


if __name__ == "__main__":
    main()
