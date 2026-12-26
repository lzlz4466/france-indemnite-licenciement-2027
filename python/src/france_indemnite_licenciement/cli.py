"""Interface en ligne de commande pour france-indemnite-licenciement.

Zéro dépendance externe (bibliothèque standard uniquement).
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import date
from typing import Any, Dict, Optional, Sequence

from . import (
    __version__,
    build_ics,
    compare_retroactivity,
    compute_backward,
    compute_forward,
    compute_isrc,
    compute_legal_indemnity,
    isrc_tax,
    negotiated_amount,
    simulate,
)


def _json_default(value: Any) -> Any:
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serializable")


def _dump_json(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, default=_json_default)


def _eur(amount: float) -> str:
    return f"{amount:,.2f} €"


def _isrc_tax_payload(amount: float, rba: float) -> Dict[str, Any]:
    res = isrc_tax(amount, rba=rba)
    return {
        "amount": res.input.total,
        "pass_year": res.input.year,
        "pass_amount": res.pass_amount,
        "tax_exemption": res.new_exemption,
        "taxable": res.new_taxable,
        "income_tax_standard": res.new_tax.standard,
        "income_tax_quotient": res.new_tax.quotient,
        "case_0xx_saving": res.new_tax.saving,
        "csg_exemption": res.csg_exemption,
        "csg_base": res.csg_base,
        "csg_amount": res.csg_amount,
        "social_alert": res.alert,
        "amount_beyond_social_cap": res.amount_beyond_social_cap,
        "net": res.net,
    }


def _run_demo(as_json: bool) -> str:
    legal = compute_legal_indemnity(salary12=4_500, years=12, months=6)
    rc_2026 = compare_retroactivity(
        year=2026,
        rupture_type="rupture_conventionnelle",
        total=100_000,
        annual_salary=55_000,
        legal_amount=15_000,
        household_income=45_000,
        parts=1,
    )
    lic_2027 = simulate(
        year=2027,
        rupture_type="licenciement",
        total=65_000,
        annual_salary=55_000,
        legal_amount=15_000,
        household_income=45_000,
        parts=1,
    )
    isrc = compute_isrc("titulaire", rba=50_000, years=15, months=6)
    isrc_net = _isrc_tax_payload(20_000, rba=50_000)
    cal = compute_forward("2027-03-11", region="metropole")

    if as_json:
        return _dump_json(
            {
                "version": __version__,
                "legale": asdict(legal),
                "fiscalite_2026_rupture_conventionnelle": asdict(rc_2026),
                "fiscalite_2027_licenciement": asdict(lic_2027),
                "isrc_decret_2026_746": {
                    "range": asdict(isrc),
                    "tax_example_20000": isrc_net,
                },
                "calendrier_2027": asdict(cal),
            }
        )

    upheld = rc_2026.upheld
    censored = rc_2026.censored
    lines = [
        f"france-indemnite-licenciement {__version__} — 2026-2027 Reference Scenarios",
        "",
        "1. Indemnite legale de licenciement (4,500 EUR/mo, 12y 6m):",
        f"   Eligible: {legal.eligible} | Reference salary: {_eur(legal.reference_salary)} ({legal.reference_basis})",
        f"   Statutory minimum: {_eur(legal.amount)}",
        "",
        "2. 2026 Rupture conventionnelle (100,000 EUR gross, 55k N-1 salary, 45k household, 1 part, 15k legal):",
        f"   Budget 2027 (1 PASS = {_eur(upheld.pass_amount)}): "
        f"Taxable {_eur(upheld.new_taxable)} | Tax (case 0XX) {_eur(upheld.new_tax.quotient)} "
        f"(saving {_eur(upheld.new_tax.saving)}) | CSG/CRDS {_eur(upheld.csg_amount)} | Net {_eur(upheld.net)}",
        f"   If 2026-919 DC censors retroactivity: Net {_eur(censored.net)} (net gain {_eur(rc_2026.net_gain)})",
        f"   Employer contribution (40%): {_eur(upheld.employer_contribution)}",
        "",
        "3. 2027 Licenciement (65,000 EUR gross, 55k N-1 salary, 45k household, 1 part, 15k legal):",
        f"   1 PASS = {_eur(lic_2027.pass_amount)} | Taxable {_eur(lic_2027.new_taxable)} | "
        f"Tax (case 0XX) {_eur(lic_2027.new_tax.quotient)} | CSG/CRDS {_eur(lic_2027.csg_amount)} | "
        f"Net {_eur(lic_2027.net)}",
        "",
        "4. ISRC agents publics — Decret 2026-746 (titulaire, RBA 50,000 EUR, 15y 6m -> 15 counted years):",
        f"   2026-746 range: {_eur(isrc.current.floor)} to {_eur(isrc.current.ceiling)} "
        f"(former 2019 scale: {_eur(isrc.former.floor)} to {_eur(isrc.former.ceiling)})",
        f"   Estimated net for 20,000 EUR ISRC (2027): {_eur(isrc_net['net'])} "
        f"(tax {_eur(isrc_net['income_tax_quotient'])}, CSG/CRDS {_eur(isrc_net['csg_amount'])})",
        "",
        "5. Calendrier rupture conventionnelle (signature 2027-03-11, metropole):",
        f"   Retraction end: {cal.retraction_end.isoformat()} | Send (TeleRC): {cal.send_date.isoformat()} | "
        f"Earliest departure: {cal.earliest_end.isoformat()} ({cal.total_days} days)",
        "",
        "Estimates only, not legal or tax advice. Online simulators: https://licenciementnet.com/",
    ]
    return "\n".join(lines)


def _run_legale(args: argparse.Namespace, as_json: bool) -> str:
    res = compute_legal_indemnity(
        salary12=args.salary12,
        years=args.years,
        months=args.months,
        salary3=args.salary3,
    )
    if as_json:
        return _dump_json(asdict(res))
    return "\n".join(
        [
            "Indemnite legale de licenciement",
            f"  Eligible (>= 8 months): {res.eligible}",
            f"  Total service:          {res.total_months} months "
            f"({res.years_up_to_10:.2f}y <=10y, {res.years_beyond_10:.2f}y >10y)",
            f"  Reference salary:       {_eur(res.reference_salary)} ({res.reference_basis})",
            f"  Legal indemnity:        {_eur(res.amount)}",
        ]
    )


def _run_fiscalite(args: argparse.Namespace, as_json: bool) -> str:
    common = dict(
        year=args.year,
        rupture_type=args.rupture_type,
        total=args.total,
        annual_salary=args.annual_salary,
        legal_amount=args.legal_amount,
        household_income=args.household_income,
        parts=args.parts,
        is_executive=args.executive,
    )
    if args.compare_retroactivity:
        comp = compare_retroactivity(**common)
        if as_json:
            return _dump_json(asdict(comp))
        u, c = comp.upheld, comp.censored
        return "\n".join(
            [
                f"Fiscalite {args.year} ({args.rupture_type}) — Retroactivity comparison (2026-919 DC)",
                f"  Gross severance:        {_eur(u.input.total)} (PASS: {_eur(u.pass_amount)})",
                f"  Budget 2027 (upheld):   Taxable {_eur(u.new_taxable)} | Tax 0XX {_eur(u.new_tax.quotient)} "
                f"(saving {_eur(u.new_tax.saving)}) | CSG/CRDS {_eur(u.csg_amount)} | Net {_eur(u.net)}",
                f"  Censored (old regime):  Taxable {_eur(c.new_taxable)} | Tax 0XX {_eur(c.new_tax.quotient)} "
                f"(saving {_eur(c.new_tax.saving)}) | CSG/CRDS {_eur(c.csg_amount)} | Net {_eur(c.net)}",
                f"  Net gain if censored:   {_eur(comp.net_gain)}",
                f"  Employer contribution:  {_eur(u.employer_contribution)}",
                f"  Social alert:           {u.alert}",
            ]
        )

    res = simulate(**common, scenario=args.scenario)
    if as_json:
        return _dump_json(asdict(res))
    lines = [
        f"Fiscalite {res.input.year} ({res.input.rupture_type}, scenario={res.input.scenario})",
        f"  Gross severance:        {_eur(res.input.total)} (PASS: {_eur(res.pass_amount)})",
        f"  Tax-exempt share:       {_eur(res.new_exemption)}",
        f"  Taxable share:          {_eur(res.new_taxable)}",
        f"  Income tax (standard):  {_eur(res.new_tax.standard)}",
        f"  Income tax (case 0XX):  {_eur(res.new_tax.quotient)} (saving: {_eur(res.new_tax.saving)})",
        f"  CSG/CRDS (9.70%):       {_eur(res.csg_amount)} (base: {_eur(res.csg_base)})",
        f"  Estimated net:          {_eur(res.net)}",
        f"  Employer contribution:  {_eur(res.employer_contribution)} (base: {_eur(res.employer_contribution_base)})",
        f"  Social alert:           {res.alert}",
    ]
    if res.amount_beyond_social_cap > 0:
        lines.append(f"  Beyond 2 PASS (social): {_eur(res.amount_beyond_social_cap)} (contributions not deducted)")
    return "\n".join(lines)


def _run_isrc(args: argparse.Namespace, as_json: bool) -> str:
    res = compute_isrc(args.status, rba=args.rba, years=args.years, months=args.months)
    selected_amount: Optional[float] = args.amount
    if selected_amount is None and args.share is not None and res.eligible:
        selected_amount = negotiated_amount(res.current, args.share)
    tax_info = _isrc_tax_payload(selected_amount, rba=res.rba) if selected_amount is not None else None

    if as_json:
        payload: Dict[str, Any] = {"isrc": asdict(res)}
        if tax_info is not None:
            payload["tax_estimate"] = tax_info
        return _dump_json(payload)

    lines = [
        f"ISRC agents publics ({args.status}, RBA {_eur(res.rba)}, {res.years}y {res.ignored_months}m)",
        f"  Eligible:               {res.eligible}",
        f"  Counted years (max 24): {res.counted_years} (capped: {res.capped})",
        f"  Decret 2026-746 range:  {_eur(res.current.floor)} to {_eur(res.current.ceiling)}",
        f"  Former 2019-1596 range: {_eur(res.former.floor)} to {_eur(res.former.ceiling)}",
    ]
    if res.next_year is not None:
        lines.append(
            f"  Next full year range:   {_eur(res.next_year.floor)} to {_eur(res.next_year.ceiling)}"
        )
    if tax_info is not None:
        lines += [
            f"  Selected ISRC amount:   {_eur(tax_info['amount'])}",
            f"  Taxable (2027 1 PASS):  {_eur(tax_info['taxable'])}",
            f"  Income tax (case 0XX):  {_eur(tax_info['income_tax_quotient'])}",
            f"  CSG/CRDS:               {_eur(tax_info['csg_amount'])}",
            f"  Estimated net:          {_eur(tax_info['net'])}",
        ]
    return "\n".join(lines)


def _run_calendrier(args: argparse.Namespace, as_json: bool) -> str:
    if args.ics and as_json:
        raise ValueError("--ics cannot be combined with --json")
    if args.signature is not None:
        cal = compute_forward(
            args.signature,
            region=args.region,
            employee=args.employee,
            delay_days=args.delay_days,
        )
        mode = "forward"
    else:
        cal = compute_backward(
            args.target,
            region=args.region,
            employee=args.employee,
            delay_days=args.delay_days,
        )
        mode = "backward"

    if args.ics:
        return build_ics(cal).rstrip("\r\n")
    if as_json:
        payload = asdict(cal)
        payload["mode"] = mode
        return _dump_json(payload)
    return "\n".join(
        [
            f"Calendrier rupture conventionnelle ({mode}, region={cal.region}, employee={cal.employee})",
            f"  Signature:              {cal.signature.isoformat()}",
            f"  Retraction end:         {cal.retraction_end.isoformat()}",
            f"  Send date (TeleRC):     {cal.send_date.isoformat()}",
            f"  Decision date:          {cal.decision_date.isoformat()}",
            f"  Earliest departure:     {cal.earliest_end.isoformat()}",
            f"  Total duration:         {cal.total_days} days",
        ]
    )


def _add_json_option(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--json",
        dest="sub_json",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Output machine-readable JSON.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="france-indemnite",
        description=(
            "CLI calculator for 2026-2027 French severance pay (indemnite legale), "
            "income tax / case 0XX / CSG-CRDS / 40% employer contribution, "
            "public-sector ISRC (decree 2026-746), and rupture conventionnelle timelines."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run the 2026-2027 reference scenarios (legal severance, tax, ISRC, calendar).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON.",
    )

    subparsers = parser.add_subparsers(dest="command", metavar="command")

    p_demo = subparsers.add_parser("demo", help="Run the 2026-2027 reference scenarios.")
    _add_json_option(p_demo)

    p_legale = subparsers.add_parser("legale", help="Statutory severance pay (Code du travail art. R1234-2).")
    p_legale.add_argument("--salary12", type=float, required=True, help="12-month gross monthly average (EUR).")
    p_legale.add_argument("--years", type=float, required=True, help="Complete years of service.")
    p_legale.add_argument("--months", type=float, default=0, help="Additional complete months (0-11).")
    p_legale.add_argument("--salary3", type=float, default=0, help="3-month gross monthly average (EUR).")
    _add_json_option(p_legale)

    p_fisc = subparsers.add_parser("fiscalite", help="2026-2027 income tax, case 0XX, CSG/CRDS, and net estimate.")
    p_fisc.add_argument("--year", type=int, choices=(2026, 2027), default=2026, help="Payment year (default: 2026).")
    p_fisc.add_argument(
        "--type",
        dest="rupture_type",
        choices=("licenciement", "rupture_conventionnelle", "pse"),
        default="licenciement",
        help="Termination type (default: licenciement).",
    )
    p_fisc.add_argument("--total", type=float, required=True, help="Gross severance amount (EUR).")
    p_fisc.add_argument("--annual-salary", type=float, required=True, help="Previous year gross annual salary (EUR).")
    p_fisc.add_argument("--legal-amount", type=float, required=True, help="Statutory or CBA severance amount (EUR).")
    p_fisc.add_argument(
        "--household-income",
        type=float,
        required=True,
        help="Taxable household income excluding severance (EUR).",
    )
    p_fisc.add_argument("--parts", type=float, default=1.0, help="Family quotient shares (default: 1).")
    p_fisc.add_argument("--executive", action="store_true", help="Corporate officer (mandataire social).")
    p_fisc.add_argument(
        "--scenario",
        choices=("budget2027", "censure"),
        default="budget2027",
        help="Tax regime scenario for 2026 payments (default: budget2027).",
    )
    p_fisc.add_argument(
        "--compare-retroactivity",
        action="store_true",
        help="Compare budget2027 vs censure outcomes (case 2026-919 DC).",
    )
    _add_json_option(p_fisc)

    p_isrc = subparsers.add_parser("isrc", help="Public-sector ISRC legal range (decree 2026-746 vs 2019-1596).")
    p_isrc.add_argument(
        "--status",
        choices=("titulaire", "cdi", "cdd"),
        default="titulaire",
        help="Public agent status (default: titulaire).",
    )
    p_isrc.add_argument("--rba", type=float, required=True, help="Previous year gross annual remuneration (EUR).")
    p_isrc.add_argument("--years", type=float, required=True, help="Complete years of public service.")
    p_isrc.add_argument("--months", type=float, default=0, help="Additional months (reported, not counted).")
    amount_group = p_isrc.add_mutually_exclusive_group()
    amount_group.add_argument("--amount", type=float, help="Negotiated ISRC amount (EUR) for 2027 tax estimate.")
    amount_group.add_argument(
        "--share",
        type=float,
        help="Position between floor (0) and ceiling (1) for negotiated amount and tax estimate.",
    )
    _add_json_option(p_isrc)

    p_cal = subparsers.add_parser("calendrier", help="Rupture conventionnelle legal timeline and iCalendar export.")
    date_group = p_cal.add_mutually_exclusive_group(required=True)
    date_group.add_argument("--signature", help="Signature date (YYYY-MM-DD) for forward calculation.")
    date_group.add_argument("--target", help="Target departure date (YYYY-MM-DD) for backward calculation.")
    p_cal.add_argument(
        "--region",
        choices=("metropole", "alsace-sans-vs", "alsace-avec-vs"),
        default="metropole",
        help="Public holiday regime (default: metropole).",
    )
    p_cal.add_argument(
        "--employee",
        choices=("classique", "protege"),
        default="classique",
        help="Employee category (default: classique).",
    )
    p_cal.add_argument("--delay-days", type=int, default=0, help="Employer delay before filing (0-30 days).")
    p_cal.add_argument("--ics", action="store_true", help="Emit RFC 5545 iCalendar (.ics) content.")
    _add_json_option(p_cal)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    as_json = bool(args.json or getattr(args, "sub_json", False))

    try:
        if args.demo or args.command == "demo":
            output = _run_demo(as_json)
        elif args.command == "legale":
            output = _run_legale(args, as_json)
        elif args.command == "fiscalite":
            output = _run_fiscalite(args, as_json)
        elif args.command == "isrc":
            output = _run_isrc(args, as_json)
        elif args.command == "calendrier":
            output = _run_calendrier(args, as_json)
        else:
            parser.print_help()
            return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
