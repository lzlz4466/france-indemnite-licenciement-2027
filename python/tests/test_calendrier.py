import unittest
from datetime import date, datetime, timedelta, timezone

from france_indemnite_licenciement import (
    REGION_BASIS,
    add_months,
    build_ics,
    compute_backward,
    compute_forward,
    easter_sunday,
    extend_deadline,
    holiday_name,
    is_supported_date,
    public_holidays,
)

REGIONS = ("metropole", "alsace-sans-vs", "alsace-avec-vs")
D = date.fromisoformat
DAY = timedelta(days=1)


def days(first, last):
    return [first + DAY * i for i in range((last - first).days + 1)]


class HolidayTest(unittest.TestCase):
    def test_easter(self):
        for expected in ("2025-04-20", "2026-04-05", "2027-03-28", "2028-04-16", "2029-04-01"):
            self.assertEqual(easter_sunday(int(expected[:4])), D(expected))

    def test_three_regions(self):
        for year in range(2025, 2030):
            sets = [{h.date for h in public_holidays(year, region)} for region in REGIONS]
            good_friday = easter_sunday(year) - 2 * DAY
            with self.subTest(year=year):
                self.assertEqual([len(s) for s in sets], [11, 12, 13])
                self.assertEqual(sets[1] - sets[0], {date(year, 12, 26)})
                self.assertEqual(sets[2] - sets[1], {good_friday})
                self.assertEqual(holiday_name(good_friday, "alsace-avec-vs"), "Vendredi saint")

    def test_2027_list(self):
        expected = "01-01 03-29 05-01 05-06 05-08 05-17 07-14 08-15 11-01 11-11 12-25".split()
        self.assertEqual([h.date.strftime("%m-%d") for h in public_holidays(2027)], expected)


class DateTest(unittest.TestCase):
    def test_supported_dates(self):
        self.assertTrue(all(map(is_supported_date, ("2025-01-01", "2028-02-29", "2029-12-31"))))
        self.assertFalse(any(map(is_supported_date, ("", "2027-02-29", "2024-12-31", "2030-01-01", "01/02/2027", "20270104"))))

    def test_add_months(self):
        self.assertEqual(add_months("2026-12-31", 2), D("2027-02-28"))
        self.assertEqual(add_months("2027-12-31", 2), D("2028-02-29"))

    def test_accepted_types(self):
        expected = compute_forward("2027-01-04")
        self.assertEqual(compute_forward(date(2027, 1, 4)), expected)
        self.assertEqual(compute_forward(datetime(2027, 1, 4, 15)), expected)

    def test_invalid_arguments(self):
        for args in (("2027-02-29",), ("2027-01-04", "corse"), ("2027-01-04", "metropole", "autre")):
            with self.subTest(args), self.assertRaises(ValueError):
                compute_forward(*args)


class ForwardTest(unittest.TestCase):
    def test_hand_checked_example(self):
        c = compute_forward("2027-01-04")
        self.assertEqual((c.retraction_end, c.send_date), (D("2027-01-19"), D("2027-01-20")))
        self.assertEqual((c.decision_theoretical, c.decision_date), (D("2027-02-06"), D("2027-02-08")))
        self.assertEqual([s.reason for s in c.decision_skipped], ["samedi", "dimanche"])
        self.assertEqual((c.earliest_end, c.total_days), (D("2027-02-09"), 36))

    def test_good_friday_depends_on_the_town(self):
        # Le 15e jour après le 11 mars 2027 est le Vendredi saint.
        for region, retraction_end, earliest_end, latest in [
            ("metropole", "2027-03-26", "2027-04-16", "2027-03-11"),
            ("alsace-sans-vs", "2027-03-26", "2027-04-16", "2027-03-11"),
            ("alsace-avec-vs", "2027-03-30", "2027-04-20", "2027-03-16"),
        ]:
            with self.subTest(region=region):
                c = compute_forward("2027-03-11", region)
                self.assertEqual((c.retraction_end, c.earliest_end), (D(retraction_end), D(earliest_end)))
                self.assertEqual(compute_backward(earliest_end, region), compute_forward(latest, region))

    def test_chained_closed_days(self):
        self.assertEqual(extend_deadline("2026-04-03").date, D("2026-04-03"))
        deadline = extend_deadline("2026-04-03", "alsace-avec-vs")
        self.assertEqual(deadline.date, D("2026-04-07"))
        self.assertEqual(
            [s.reason for s in deadline.skipped], ["Vendredi saint", "samedi", "dimanche", "Lundi de Pâques"]
        )
        self.assertEqual(
            [extend_deadline("2025-12-25", r).date.day for r in REGIONS],
            [26, 29, 29],
        )

    def test_holidays_extend_the_review(self):
        c = compute_forward("2026-04-14")
        self.assertEqual([h.date.isoformat() for h in c.instruction_holidays], ["2026-05-01", "2026-05-08", "2026-05-14"])
        self.assertEqual(c.decision_theoretical, D("2026-05-21"))

    def test_employer_delay_is_bounded(self):
        for delay, expected in [(5, "2027-01-25"), (-3, "2027-01-20"), (float("nan"), "2027-01-20"), (99, "2027-02-19")]:
            with self.subTest(delay=delay):
                self.assertEqual(compute_forward("2027-01-04", delay_days=delay).send_date, D(expected))

    def test_protected_employee(self):
        c = compute_forward("2027-01-04", employee="protege")
        self.assertEqual((c.decision_date, c.earliest_end), (D("2027-03-20"), D("2027-03-21")))

    def test_deadlines_always_end_on_a_working_day(self):
        for region in REGIONS:
            for day in days(D("2025-01-01"), D("2029-12-31")):
                c = compute_forward(day, region)
                for end in (c.retraction_end, c.decision_date):
                    if end.weekday() >= 5 or holiday_name(end, region):
                        self.fail(f"{region}, {day} : {end} n'est pas ouvré")


class BackwardTest(unittest.TestCase):
    def test_latest_possible_signature(self):
        """Pour chaque départ de 2025 à 2029, compare avec une recherche exhaustive."""
        options = [(r, "classique", 0) for r in REGIONS]
        options += [("metropole", "classique", 2), ("alsace-avec-vs", "classique", 5), ("metropole", "protege", 0)]
        for option in options:
            with self.subTest(option=option):
                signatures = days(D("2024-08-01"), D("2029-12-31"))
                ends = [compute_forward(s, *option).earliest_end for s in signatures]
                self.assertEqual(ends, sorted(ends))
                index = 0
                for target in days(D("2025-01-01"), D("2029-12-31")):
                    while index + 1 < len(ends) and ends[index + 1] <= target:
                        index += 1
                    if compute_backward(target, *option).signature != signatures[index]:
                        self.fail(f"{target} : la dernière signature possible est {signatures[index]}")

    def test_year_end_departure(self):
        c = compute_backward("2026-12-31")
        self.assertEqual((c.signature, c.earliest_end), (D("2026-11-25"), D("2026-12-31")))


class IcsTest(unittest.TestCase):
    NOW = datetime(2026, 12, 24, 10, 11, 12, tzinfo=timezone.utc)

    def unfolded(self, **options):
        return build_ics(compute_forward("2027-01-04", **options), self.NOW).replace("\r\n ", "")

    def test_format(self):
        ics = build_ics(compute_forward("2027-01-04"), self.NOW)
        self.assertTrue(ics.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:"))
        self.assertTrue(ics.endswith("END:VCALENDAR\r\n"))
        self.assertNotRegex(ics.replace("\r\n", ""), r"[\r\n]")
        self.assertLessEqual(max(len(line.encode()) for line in ics.split("\r\n")), 75)

    def test_events(self):
        lines = self.unfolded().split("\r\n")
        starts = [line.split(":")[1] for line in lines if line.startswith("DTSTART")]
        self.assertEqual(starts, ["20270119", "20270120", "20270209"])
        self.assertEqual(lines.count("DTSTAMP:20261224T101112Z"), 3)

    def test_time_zone_is_converted(self):
        paris = self.NOW.astimezone(timezone(timedelta(hours=1)))
        c = compute_forward("2027-01-04")
        self.assertEqual(build_ics(c, paris), build_ics(c, self.NOW))

    def test_basis_and_protected_employee(self):
        for region in REGIONS:
            self.assertEqual(self.unfolded(region=region).count(REGION_BASIS[region].replace(",", "\\,")), 3)
        text = self.unfolded(employee="protege")
        self.assertIn("le silence vaut refus", text)
        self.assertNotIn("TéléRC", text)


if __name__ == "__main__":
    unittest.main()
