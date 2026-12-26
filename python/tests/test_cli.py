import contextlib
import io
import json
import unittest

from france_indemnite_licenciement.cli import main


def _run_cli(*argv: str):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(list(argv))
    return code, stdout.getvalue(), stderr.getvalue()


class CliTest(unittest.TestCase):
    def test_help_and_version(self):
        for flag in ("--help", "--version"):
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                with self.assertRaises(SystemExit) as ctx:
                    main([flag])
            self.assertEqual(ctx.exception.code, 0)
            self.assertTrue(stdout.getvalue().strip())

    def test_no_args_prints_help(self):
        code, out, err = _run_cli()
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("usage: france-indemnite", out)

    def test_demo_text_and_json(self):
        code, out, err = _run_cli("--demo")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("15,000.00 €", out)
        self.assertIn("76,173.00 €", out)
        self.assertIn("55,320.00 €", out)
        self.assertIn("11,111.11 €", out)
        self.assertIn("2027-04-16", out)
        self.assertNotIn("utm_", out.lower())

        for argv in (("--demo", "--json"), ("--json", "demo"), ("demo", "--json")):
            code, out, err = _run_cli(*argv)
            self.assertEqual(code, 0, argv)
            self.assertEqual(err, "")
            data = json.loads(out)
            self.assertEqual(data["legale"]["amount"], 15_000.0)
            self.assertEqual(round(data["fiscalite_2026_rupture_conventionnelle"]["upheld"]["net"], 2), 76_173.0)
            self.assertEqual(round(data["fiscalite_2026_rupture_conventionnelle"]["net_gain"], 2), 15_582.0)
            self.assertEqual(round(data["fiscalite_2027_licenciement"]["net"], 2), 55_320.0)
            self.assertEqual(round(data["isrc_decret_2026_746"]["range"]["current"]["floor"]), 11_111)
            self.assertEqual(round(data["isrc_decret_2026_746"]["range"]["current"]["ceiling"]), 31_250)
            self.assertEqual(data["calendrier_2027"]["earliest_end"], "2027-04-16")

    def test_legale_subcommand(self):
        code, out, err = _run_cli("legale", "--salary12", "4500", "--years", "12", "--months", "6", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertTrue(data["eligible"])
        self.assertEqual(data["amount"], 15_000.0)

        code, out, _ = _run_cli("legale", "--salary12", "4500", "--years", "12")
        self.assertEqual(code, 0)
        self.assertIn("14,250.00 €", out)

    def test_fiscalite_subcommand_and_compare(self):
        code, out, err = _run_cli(
            "fiscalite",
            "--year",
            "2026",
            "--type",
            "rupture_conventionnelle",
            "--total",
            "100000",
            "--annual-salary",
            "55000",
            "--legal-amount",
            "15000",
            "--household-income",
            "45000",
            "--json",
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertAlmostEqual(data["net"], 76_173.0, places=2)
        self.assertAlmostEqual(data["new_tax"]["saving"], 1_155.22, places=2)
        self.assertAlmostEqual(data["employer_contribution"], 38_448.0, places=2)

        code, out, err = _run_cli(
            "fiscalite",
            "--year",
            "2026",
            "--type",
            "licenciement",
            "--total",
            "65000",
            "--annual-salary",
            "55000",
            "--legal-amount",
            "15000",
            "--household-income",
            "45000",
            "--compare-retroactivity",
            "--json",
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        comp = json.loads(out)
        self.assertAlmostEqual(comp["net_gain"], 5_082.0, places=2)

    def test_isrc_subcommand(self):
        code, out, err = _run_cli(
            "isrc",
            "--status",
            "titulaire",
            "--rba",
            "50000",
            "--years",
            "15",
            "--months",
            "6",
            "--amount",
            "20000",
            "--json",
        )
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertEqual(round(data["isrc"]["current"]["floor"]), 11_111)
        self.assertEqual(round(data["isrc"]["current"]["ceiling"]), 31_250)
        self.assertAlmostEqual(data["tax_estimate"]["net"], 20_000.0, places=2)
        self.assertNotIn("employer_contribution", data["tax_estimate"])

        code, out, _ = _run_cli("isrc", "--status", "cdd", "--rba", "40000", "--years", "5", "--json")
        self.assertEqual(code, 0)
        cdd = json.loads(out)
        self.assertFalse(cdd["isrc"]["eligible"])
        self.assertEqual(cdd["isrc"]["current"]["ceiling"], 0.0)

    def test_calendrier_forward_backward_ics_and_errors(self):
        code, out, err = _run_cli("calendrier", "--signature", "2027-03-11", "--region", "alsace-avec-vs", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertEqual(data["retraction_end"], "2027-03-30")
        self.assertEqual(data["earliest_end"], "2027-04-20")

        code, out, err = _run_cli("calendrier", "--target", "2026-12-31", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out)["signature"], "2026-11-25")

        code, out, err = _run_cli("calendrier", "--signature", "2027-03-11", "--ics")
        self.assertEqual(code, 0)
        self.assertEqual(err, "")
        self.assertIn("BEGIN:VCALENDAR", out)
        self.assertIn("END:VCALENDAR", out)

        code, out, err = _run_cli("calendrier", "--signature", "not-a-date")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("error:", err)

        code, out, err = _run_cli("calendrier", "--signature", "2027-03-11", "--ics", "--json")
        self.assertEqual(code, 2)
        self.assertIn("--ics", err)


if __name__ == "__main__":
    unittest.main()
