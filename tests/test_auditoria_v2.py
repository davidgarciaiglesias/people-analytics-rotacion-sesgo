import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

from src.auditoria_v2 import SimulationConfig, _group_rates, run_audit, simulate_data
from src.replicas_v2 import run_repeated_audit


class SimulationTests(unittest.TestCase):
    def test_seed_reproduces_both_data_sets(self):
        visible_a, hidden_a = simulate_data()
        visible_b, hidden_b = simulate_data()
        pd.testing.assert_frame_equal(visible_a, visible_b)
        pd.testing.assert_frame_equal(hidden_a, hidden_b)

    def test_hidden_truth_is_not_in_visible_data(self):
        visible, hidden = simulate_data(SimulationConfig(n_employees=400))
        self.assertTrue(set(visible.id) == set(hidden.id))
        self.assertTrue(set(visible.columns).isdisjoint(
            {"demandas", "autonomia", "burnout", "engagement", "rendimiento_real"}
        ))
        self.assertEqual(len(visible), 400)
        self.assertEqual(len(hidden), 400)

    def test_bias_parameters_change_ratings_not_true_performance(self):
        unbiased_visible, unbiased_hidden = simulate_data(SimulationConfig(
            n_employees=500, penalty_women=0, penalty_reduced_hours=0,
        ))
        biased_visible, biased_hidden = simulate_data(SimulationConfig(n_employees=500))
        pd.testing.assert_frame_equal(unbiased_hidden, biased_hidden)
        np.testing.assert_array_equal(
            unbiased_visible["criterio_estructurado"], biased_visible["criterio_estructurado"]
        )
        self.assertFalse(np.allclose(
            unbiased_visible["evaluacion_supervisor"], biased_visible["evaluacion_supervisor"]
        ))

    def test_gender_and_reduced_hours_penalties_are_separately_controlled(self):
        base_config = SimulationConfig(n_employees=500, penalty_women=0, penalty_reduced_hours=0)
        base_visible, base_hidden = simulate_data(base_config)
        gender_visible, gender_hidden = simulate_data(replace(base_config, penalty_women=0.30))
        hours_visible, hours_hidden = simulate_data(replace(base_config, penalty_reduced_hours=0.20))

        pd.testing.assert_frame_equal(base_hidden, gender_hidden)
        pd.testing.assert_frame_equal(base_hidden, hours_hidden)
        gender_change = gender_visible["evaluacion_supervisor"] - base_visible["evaluacion_supervisor"]
        hours_change = hours_visible["evaluacion_supervisor"] - base_visible["evaluacion_supervisor"]
        np.testing.assert_allclose(
            gender_change,
            np.where(gender_visible["genero"] == "mujer", -0.30, 0),
        )
        np.testing.assert_allclose(
            hours_change,
            -0.20 * hours_visible["jornada_reducida"].to_numpy(),
        )

    def test_audit_reports_three_models_and_hidden_performance_metrics(self):
        result = run_audit(SimulationConfig(n_employees=500))
        self.assertTrue(result["separacion_validada"])
        self.assertEqual([m["modelo"] for m in result["modelos"]], [
            "supervisor_sin_genero", "supervisor_con_genero",
            "mitigacion_criterio_estructurado_sin_genero",
        ])
        for model in result["modelos"]:
            self.assertGreaterEqual(model["auc_rendimiento_real_oculto"], 0)
            self.assertLessEqual(model["auc_rendimiento_real_oculto"], 1)
            self.assertAlmostEqual(model["fraccion_seleccionada"], 0.30, delta=0.01)
            self.assertIn("equalized_odds_difference", model["auditorias"]["genero_mujer_vs_hombre"])
            self.assertIn("equal_opportunity_difference", model["auditorias"]["jornada_reducida_si_vs_no"])

    def test_known_fairness_case_has_no_group_differences(self):
        metrics = _group_rates(
            y_true=np.array([1, 0, 1, 0]),
            y_selected=np.array([1, 0, 1, 0]),
            group=np.array(["a", "a", "b", "b"]),
            first="a", second="b",
        )
        self.assertEqual(metrics["selection_rate_ratio"], 1.0)
        self.assertEqual(metrics["demographic_parity_difference"], 0.0)
        self.assertEqual(metrics["equal_opportunity_difference"], 0.0)
        self.assertEqual(metrics["equalized_odds_difference"], 0.0)

    def test_known_unequal_case_reports_expected_gaps(self):
        metrics = _group_rates(
            y_true=np.array([1, 1, 0, 0, 1, 0, 1, 0]),
            y_selected=np.array([1, 0, 1, 0, 0, 1, 0, 0]),
            group=np.array(["a", "a", "a", "a", "b", "b", "b", "b"]),
            first="a", second="b",
        )
        self.assertEqual(metrics["selection_rate_ratio"], 0.5)
        self.assertEqual(metrics["demographic_parity_difference"], 0.25)
        self.assertEqual(metrics["equal_opportunity_difference"], 0.5)
        self.assertEqual(metrics["false_positive_rate_difference"], 0.0)
        self.assertEqual(metrics["equalized_odds_difference"], 0.5)

    def test_repeated_partitions_are_reproducible_and_return_percentile_ranges(self):
        config = SimulationConfig(n_employees=300, seed=18)
        first = run_repeated_audit(config, repetitions=3)
        second = run_repeated_audit(config, repetitions=3)
        self.assertEqual(first, second)
        self.assertEqual(first["configuracion_base"]["repeticiones"], 3)
        stats = first["resumen_por_modelo"]["supervisor_sin_genero"]["razon_seleccion_genero"]
        self.assertLessEqual(stats["percentil_2_5"], stats["mediana"])
        self.assertLessEqual(stats["mediana"], stats["percentil_97_5"])
        self.assertIn("no son intervalos de confianza", first["interpretacion_intervalos"])
        self.assertTrue(first["configuracion_base"]["conjunto_sintetico_fijo"])

    def test_repeated_audit_requires_at_least_two_repetitions(self):
        with self.assertRaisesRegex(ValueError, "al menos 2"):
            run_repeated_audit(SimulationConfig(n_employees=300), repetitions=1)

    def test_repeated_audit_can_generate_a_new_company_each_time(self):
        result = run_repeated_audit(
            SimulationConfig(n_employees=300, seed=30), repetitions=3, vary_dataset=True,
        )
        config = result["configuracion_base"]
        self.assertFalse(config["conjunto_sintetico_fijo"])
        self.assertEqual(config["semilla_datos_inicial"], 30)
        self.assertEqual(config["semilla_datos_final"], 32)
        self.assertEqual(config["semilla_particion_inicial"], 33)
        self.assertEqual(config["semilla_particion_final"], 35)
        self.assertIn("nuevo conjunto sintético", result["interpretacion_intervalos"])

    def test_repeated_audit_reports_descriptive_80_percent_reference(self):
        result = run_repeated_audit(
            SimulationConfig(
                n_employees=300, seed=41,
                penalty_women=0, penalty_reduced_hours=0,
            ),
            repetitions=3,
            vary_dataset=True,
        )
        reference = result["regla_80_como_referencia_descriptiva"]
        self.assertEqual(reference["umbral"], 0.80)
        self.assertIn("no una prueba de sesgo", reference["nota"])
        for model in reference["proporcion_replicas_con_razon_inferior"].values():
            self.assertGreaterEqual(model["genero"], 0)
            self.assertLessEqual(model["genero"], 1)
            self.assertGreaterEqual(model["jornada_reducida"], 0)
            self.assertLessEqual(model["jornada_reducida"], 1)


if __name__ == "__main__":
    unittest.main()
