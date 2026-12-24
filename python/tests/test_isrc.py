import unittest

from france_indemnite_licenciement import (
    PASS_BY_YEAR,
    SCALE_2019,
    SCALE_2026,
    IsrcRange,
    compute_isrc,
    isrc_range,
    isrc_tax,
    negotiated_amount,
)


class ScaleTest(unittest.TestCase):
    def test_floor_2026_versus_2019(self):
        # Nombre de mois de salaire calculé à la main, pour 3 000 € par mois.
        cases = [
            (1, 1 / 6, 1 / 4),
            (10, 10 / 6, 2.5),
            (12, 10 / 6 + 2 / 5, 3.3),
            (15, 10 / 6 + 1, 4.5),
            (20, 10 / 6 + 2.25, 7),
            (24, 10 / 6 + 2.25 + 4 / 3, 9.4),
        ]
        for years, now, before in cases:
            with self.subTest(years=years):
                self.assertAlmostEqual(isrc_range(36_000, years, SCALE_2026).floor, 3_000 * now)
                self.assertAlmostEqual(isrc_range(36_000, years, SCALE_2019).floor, 3_000 * before)

    def test_ceiling_12_months_versus_24(self):
        self.assertAlmostEqual(isrc_range(36_000, 24, SCALE_2026).ceiling, 36_000)
        self.assertAlmostEqual(isrc_range(36_000, 24, SCALE_2019).ceiling, 72_000)

    def test_official_example(self):
        # Circulaire CPPF2619494C : 15 ans et 6 mois, RBA de 50 000 €.
        result = compute_isrc("titulaire", 50_000, 15, 6)
        self.assertEqual((round(result.current.floor), round(result.current.ceiling)), (11_111, 31_250))
        self.assertEqual((result.counted_years, result.ignored_months), (15, 6))

    def test_only_complete_years_count(self):
        partial = compute_isrc("titulaire", 36_000, 12, 11)
        self.assertEqual(partial.current, compute_isrc("titulaire", 36_000, 12).current)
        self.assertEqual(partial.next_year, compute_isrc("titulaire", 36_000, 13).current)

    def test_24_year_cap(self):
        result = compute_isrc("titulaire", 36_000, 30, 6)
        self.assertEqual(result.current, compute_isrc("titulaire", 36_000, 24).current)
        self.assertEqual((result.counted_years, result.capped, result.next_year), (24, True, None))


class StatusTest(unittest.TestCase):
    def test_cdi_like_titulaire(self):
        self.assertEqual(compute_isrc("cdi", 36_000, 12).current, compute_isrc("titulaire", 36_000, 12).current)

    def test_cdd_not_eligible(self):
        result = compute_isrc("cdd", 36_000, 12)
        self.assertFalse(result.eligible)
        self.assertEqual((result.current, result.former, result.next_year), (IsrcRange(0, 0), IsrcRange(0, 0), None))

    def test_unknown_status(self):
        with self.assertRaises(ValueError):
            compute_isrc("stagiaire", 36_000, 12)


class NegotiationTest(unittest.TestCase):
    def test_stays_within_legal_range(self):
        bounds = isrc_range(37_777, 13)
        self.assertEqual(negotiated_amount(bounds, 0), bounds.floor)
        self.assertEqual(negotiated_amount(bounds, 9), bounds.ceiling)
        for step in range(201):
            self.assertTrue(bounds.floor <= negotiated_amount(bounds, step / 200) <= bounds.ceiling)


class TaxTest(unittest.TestCase):
    def test_below_one_pass(self):
        tax = isrc_tax(18_000, 36_000)
        self.assertEqual((tax.csg_amount, tax.new_tax.quotient, tax.net), (0, 0, 18_000))

    def test_no_csg_up_to_two_pass(self):
        limit = 2 * PASS_BY_YEAR[2027]
        self.assertEqual(isrc_tax(limit, limit).csg_amount, 0)
        self.assertGreater(isrc_tax(limit, limit).new_tax.quotient, 0)
        self.assertAlmostEqual(isrc_tax(120_000, 120_000).csg_amount, (120_000 - limit) * 0.097)


if __name__ == "__main__":
    unittest.main()
