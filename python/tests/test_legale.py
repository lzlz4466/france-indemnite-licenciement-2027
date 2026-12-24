import unittest

from france_indemnite_licenciement import compute_legal_indemnity


def amount(years, months=0, salary12=3_000, salary3=0):
    return compute_legal_indemnity(salary12, years, months, salary3).amount


class LegalIndemnityTest(unittest.TestCase):
    def test_eight_month_threshold(self):
        below = compute_legal_indemnity(3_000, 0, 7)
        self.assertEqual((below.eligible, below.amount), (False, 0))
        self.assertTrue(compute_legal_indemnity(3_000, 0, 8).eligible)
        self.assertAlmostEqual(amount(0, 8), 500)

    def test_quarter_then_third(self):
        for years, months, expected in [(10, 0, 7_500), (12, 0, 9_500), (9, 6, 7_125), (10, 6, 8_000)]:
            with self.subTest(years=years, months=months):
                self.assertAlmostEqual(amount(years, months), expected)
        self.assertAlmostEqual(amount(12, salary12=4_500), 14_250)

    def test_most_favourable_reference_salary(self):
        higher = compute_legal_indemnity(3_000, 10, salary3=3_600)
        self.assertEqual((higher.reference_salary, higher.reference_basis, higher.amount), (3_600, "3-mois", 9_000))
        lower = compute_legal_indemnity(3_000, 10, salary3=2_400)
        self.assertEqual((lower.reference_salary, lower.reference_basis, lower.amount), (3_000, "12-mois", 7_500))

    def test_only_complete_months_count(self):
        self.assertEqual(amount(5, 3.9), amount(5, 3))

    def test_invalid_input_is_neutralised(self):
        for bad in (-1, float("nan"), float("inf"), "abc", "", None, "1_000", 10**400):
            with self.subTest(value=bad):
                self.assertEqual(amount(10, salary12=bad), 0)


if __name__ == "__main__":
    unittest.main()
