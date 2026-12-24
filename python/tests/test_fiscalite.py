import unittest

from france_indemnite_licenciement import (
    EMPLOYER_CONTRIBUTION_RATE,
    PASS_BY_YEAR,
    NextBracket,
    compare_retroactivity,
    compute_exceptional_income_tax,
    compute_income_tax,
    compute_old_regime_exemption,
    compute_social,
    marginal_rate,
    next_bracket,
    simulate,
)

BASE = dict(
    year=2026,
    rupture_type="licenciement",
    total=65_000,
    annual_salary=55_000,
    legal_amount=15_000,
    household_income=45_000,
)


def run(**change):
    return simulate(**{**BASE, **change})


class PassTest(unittest.TestCase):
    def test_values(self):
        self.assertEqual(PASS_BY_YEAR, {2026: 48_060, 2027: 48_900})
        self.assertEqual(run().new_taxable, 16_940)
        self.assertEqual(run(year=2027).new_taxable, 16_100)

    def test_boundary(self):
        self.assertEqual(run(total=48_060).new_tax.quotient, 0)
        self.assertEqual(run(total=48_061).new_taxable, 1)


class OldRegimeTest(unittest.TestCase):
    def exempt(self, total, annual_salary, legal_amount, rupture_type="licenciement"):
        return compute_old_regime_exemption(
            rupture_type=rupture_type,
            total=total,
            annual_salary=annual_salary,
            legal_amount=legal_amount,
            pass_amount=48_060,
        )

    def test_highest_of_three_limits(self):
        self.assertEqual(self.exempt(100_000, 30_000, 20_000), 60_000)
        self.assertEqual(self.exempt(100_000, 20_000, 20_000), 50_000)
        self.assertEqual(self.exempt(100_000, 20_000, 70_000), 70_000)

    def test_six_pass_cap_spares_the_legal_amount(self):
        self.assertEqual(self.exempt(700_000, 200_000, 20_000), 6 * 48_060)
        self.assertEqual(self.exempt(700_000, 10_000, 20_000), 6 * 48_060)
        self.assertEqual(self.exempt(700_000, 200_000, 300_000), 300_000)

    def test_never_above_total(self):
        self.assertEqual(self.exempt(30_000, 55_000, 50_000), 30_000)

    def test_pse(self):
        sim = run(rupture_type="pse", total=400_000)
        self.assertEqual((sim.old_taxable, sim.old_tax.quotient), (0, 0))
        self.assertEqual((sim.new_exemption, sim.new_taxable), (48_060, 351_940))
        self.assertGreater(sim.extra_tax, 0)


class IncomeTaxTest(unittest.TestCase):
    def test_brackets(self):
        for income, tax in [(11_855, 0), (30_230, 2_021.25), (86_438, 18_883.65), (185_919, 59_670.86), (200_000, 66_007.31)]:
            with self.subTest(income=income):
                self.assertAlmostEqual(compute_income_tax(income), tax, 2)

    def test_household_shares(self):
        self.assertAlmostEqual(compute_income_tax(90_000, 2), 2 * compute_income_tax(45_000))

    def test_marginal_rate_and_next_bracket(self):
        self.assertEqual([marginal_rate(x) for x in (11_855, 11_856, 200_000)], [0, 0.11, 0.45])
        self.assertEqual(next_bracket(45_000, 2), NextBracket(0.3, 60_460))
        self.assertIsNone(next_bracket(200_000))

    def test_case_0xx(self):
        tax = compute_exceptional_income_tax(25_000, 40_000)
        self.assertAlmostEqual(tax.standard, 5_230 * 0.11 + 34_770 * 0.3)
        self.assertAlmostEqual(tax.quotient, 4 * (5_230 * 0.11 + 4_770 * 0.3))
        self.assertAlmostEqual(tax.saving, 2_981.1)
        self.assertAlmostEqual(compute_exceptional_income_tax(45_000, 16_940).saving, 0)


class RetroactivityTest(unittest.TestCase):
    ARGS = {**BASE, "rupture_type": "pse", "total": 100_000}

    def test_2026(self):
        result = compare_retroactivity(**self.ARGS)
        self.assertEqual(result.upheld.new_exemption, 48_060)
        self.assertTrue(result.censored.old_regime_restored)
        self.assertEqual((result.censored.new_taxable, result.censored.extra_tax), (0, 0))
        self.assertAlmostEqual(result.net_gain, result.upheld.new_tax.quotient)

    def test_no_effect_on_2027(self):
        self.assertEqual(compare_retroactivity(**{**self.ARGS, "year": 2027}).net_gain, 0)


class SocialTest(unittest.TestCase):
    def social(self, total, is_executive=False, legal_amount=15_000):
        return compute_social(total=total, legal_amount=legal_amount, pass_amount=48_060, is_executive=is_executive)

    def test_rate_without_allowance(self):
        self.assertEqual(self.social(65_000).csg_base, 50_000)
        self.assertAlmostEqual(self.social(65_000).csg_amount, 4_850)

    def test_two_pass(self):
        self.assertEqual(self.social(150_000, legal_amount=120_000).csg_exemption, 96_120)
        self.assertEqual(self.social(96_120).alert, "aucune")
        above = self.social(96_121)
        self.assertEqual((above.alert, above.amount_beyond_social_cap), ("plus-2-pass", 1))

    def test_full_liability(self):
        self.assertFalse(self.social(480_600).full_liability)
        above = self.social(480_601)
        self.assertEqual((above.alert, above.csg_base), ("plus-10-pass", 480_601))
        self.assertFalse(self.social(240_300, True).full_liability)
        executive = self.social(240_301, True)
        self.assertEqual((executive.alert, executive.csg_base), ("plus-5-pass-dirigeant", 240_301))
        self.assertFalse(self.social(240_301).full_liability)


class EmployerContributionTest(unittest.TestCase):
    def test_forty_percent_up_to_two_pass(self):
        def due(**change):
            return run(rupture_type="rupture_conventionnelle", **change).employer_contribution

        self.assertEqual(EMPLOYER_CONTRIBUTION_RATE, 0.4)
        self.assertAlmostEqual(due(total=30_000), 12_000)
        self.assertAlmostEqual(due(total=150_000), 96_120 * 0.4)
        self.assertEqual(due(total=500_000), 0)

    def test_only_for_mutual_terminations(self):
        self.assertEqual(run().employer_contribution, 0)
        self.assertEqual(run(rupture_type="pse").employer_contribution, 0)
        self.assertEqual(run(rupture_type="rupture_conventionnelle").net, run().net)


class SimulationTest(unittest.TestCase):
    def test_reference_case(self):
        self.assertAlmostEqual(run().new_tax.quotient, 5_082)
        self.assertAlmostEqual(run().net, 55_068)

    def test_invalid_input(self):
        self.assertEqual(run(total=float("nan")).net, 0)
        for change in ({"year": 2025}, {"rupture_type": "demission"}, {"scenario": "autre"}):
            with self.subTest(change), self.assertRaises(ValueError):
                run(**change)


if __name__ == "__main__":
    unittest.main()
