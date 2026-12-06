import unittest

from src.auditoria_real import audit_real_csv


def sample_csv(include_performance=False, delimiter=","):
    headers = ["nota_supervisor", "genero", "jornada_reducida"]
    if include_performance:
        headers.append("rendimiento_independiente")
    rows = [delimiter.join(headers)]
    for gender, high_count, low_count in (("mujer", 6, 14), ("hombre", 12, 8)):
        for index in range(high_count + low_count):
            rating = "4" if index < high_count else "3"
            performance = str(100 - index) if include_performance else None
            values = [rating, gender, "1" if index % 2 else "0"]
            if include_performance:
                values.append(performance)
            rows.append(delimiter.join(values))
    return "\n".join(rows)


class RealAuditTests(unittest.TestCase):
    def test_summarizes_ratings_without_claiming_performance_validity(self):
        result = audit_real_csv(sample_csv(), rating_threshold=4)
        self.assertEqual(result["n"], 40)
        self.assertFalse(result["referencia_independiente"])
        self.assertIsNone(result["auc_rendimiento_independiente"])
        gender = next(group for group in result["grupos_auditados"] if group["columna"] == "genero")
        self.assertAlmostEqual(gender["razon_seleccion_min_max"], 0.5)
        self.assertAlmostEqual(gender["diferencia_seleccion_menor_mayor"], -0.3)
        self.assertIsNone(gender.get("diferencia_oportunidad_menor_mayor"))

    def test_independent_performance_enables_auc_and_opportunity_metrics(self):
        result = audit_real_csv(sample_csv(include_performance=True), rating_threshold=4)
        self.assertTrue(result["referencia_independiente"])
        self.assertIsNotNone(result["auc_rendimiento_independiente"])
        for group in result["grupos_auditados"]:
            self.assertIn("diferencia_oportunidad_menor_mayor", group)
            self.assertIn("diferencia_odds_igualadas", group)

    def test_accepts_semicolon_csv_with_decimal_comma(self):
        content = sample_csv(include_performance=True, delimiter=";")
        content = content.replace("\n4;", "\n4,0;").replace("\n3;", "\n3,0;")
        result = audit_real_csv(content, rating_threshold=4)
        self.assertEqual(result["n"], 40)
        self.assertTrue(result["referencia_independiente"])

    def test_rejects_missing_group_or_too_few_rows(self):
        with self.assertRaisesRegex(ValueError, "al menos una columna de grupo"):
            audit_real_csv("nota_supervisor\n" + "4\n" * 25)
        with self.assertRaisesRegex(ValueError, "al menos 20 filas"):
            audit_real_csv("nota_supervisor,genero\n4,mujer\n4,hombre")


if __name__ == "__main__":
    unittest.main()
