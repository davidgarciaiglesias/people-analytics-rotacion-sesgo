import unittest

import numpy as np
import pandas as pd

from src.auditoria_v2 import SimulationConfig, _group_rates, run_audit, simulate_data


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


if __name__ == "__main__":
    unittest.main()
