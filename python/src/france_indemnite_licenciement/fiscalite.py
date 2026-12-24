"""Fiscalité et prélèvements sociaux des indemnités de rupture versées en 2026 et 2027.

Fonctions pures, montants en euros non arrondis. Le budget 2027 n'est pas promulgué au
23 décembre 2026 (affaire 2026-919 DC en instance) : les deux issues sont calculées, avec
``scenario="budget2027"`` ou ``scenario="censure"``.

Non pris en compte : décote, plafonnement du quotient familial, réductions et crédits
d'impôt, CSG déductible, cotisations au-delà de 2 PASS, article 8 du PLFSS 2027.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Literal, Mapping, Optional, Tuple, get_args

from ._nombres import MAX_AMOUNT, check_choice, to_amount

__all__ = [
    "PassYear",
    "RuptureType",
    "Scenario",
    "SocialAlert",
    "PASS_BY_YEAR",
    "CSG_CRDS_RATE",
    "EMPLOYER_CONTRIBUTION_RATE",
    "FORMER_EMPLOYER_CONTRIBUTION_RATE",
    "OLD_REGIME_CAP_PASS",
    "SOCIAL_EXEMPTION_PASS",
    "EXECUTIVE_FULL_LIABILITY_PASS",
    "FULL_LIABILITY_PASS",
    "TaxBracket",
    "TAX_BRACKETS_2027",
    "NextBracket",
    "ExceptionalIncomeTax",
    "SocialResult",
    "SimulationInput",
    "SimulationResult",
    "RetroactivityComparison",
    "compute_income_tax",
    "marginal_rate",
    "next_bracket",
    "compute_exceptional_income_tax",
    "compute_old_regime_exemption",
    "compute_social",
    "simulate",
    "compare_retroactivity",
]

#: Année de versement de l'indemnité.
PassYear = Literal[2026, 2027]
RuptureType = Literal["licenciement", "rupture_conventionnelle", "pse"]
#: ``budget2027`` : rétroactivité validée ; ``censure`` : rétroactivité 2026 annulée.
Scenario = Literal["budget2027", "censure"]
SocialAlert = Literal["aucune", "plus-2-pass", "plus-5-pass-dirigeant", "plus-10-pass"]

#: Plafond annuel de la sécurité sociale (arrêtés du 22 décembre 2025 et du 18 novembre 2026).
PASS_BY_YEAR: Mapping[int, int] = {2026: 48_060, 2027: 48_900}

#: CSG 9,20 % + CRDS 0,50 %, sans l'abattement d'assiette de 1,75 %.
CSG_CRDS_RATE = 0.097

#: Contribution patronale sur les ruptures conventionnelles (LFSS 2026, art. 15 ; CSS art. L137-12).
EMPLOYER_CONTRIBUTION_RATE = 0.4
#: Taux applicable avant le 1er janvier 2026.
FORMER_EMPLOYER_CONTRIBUTION_RATE = 0.3

# Seuils exprimés en multiples du PASS.
OLD_REGIME_CAP_PASS = 6
SOCIAL_EXEMPTION_PASS = 2
EXECUTIVE_FULL_LIABILITY_PASS = 5
FULL_LIABILITY_PASS = 10


@dataclass(frozen=True)
class TaxBracket:
    #: Revenu par part au-delà duquel le taux s'applique.
    threshold: float
    rate: float


#: Barème progressif 2027 (revenus 2026), par part de quotient familial.
TAX_BRACKETS_2027: Tuple[TaxBracket, ...] = (
    TaxBracket(0, 0),
    TaxBracket(11_855, 0.11),
    TaxBracket(30_230, 0.3),
    TaxBracket(86_438, 0.41),
    TaxBracket(185_919, 0.45),
)


@dataclass(frozen=True)
class NextBracket:
    rate: float
    household_threshold: float


@dataclass(frozen=True)
class ExceptionalIncomeTax:
    #: Supplément d'impôt au barème classique.
    standard: float
    #: Supplément d'impôt avec le système du quotient (case 0XX).
    quotient: float
    saving: float


@dataclass(frozen=True)
class SocialResult:
    alert: SocialAlert
    #: Assujettissement intégral dès le premier euro.
    full_liability: bool
    full_liability_threshold: float
    csg_exemption: float
    csg_base: float
    csg_amount: float
    #: Fraction au-delà de 2 PASS, soumise en plus à des cotisations non calculées ici.
    amount_beyond_social_cap: float


@dataclass(frozen=True)
class SimulationInput:
    """Saisie retenue par :func:`simulate`, après nettoyage des montants."""

    year: PassYear
    rupture_type: RuptureType
    scenario: Scenario
    total: float
    annual_salary: float
    legal_amount: float
    household_income: float
    parts: float
    is_executive: bool


@dataclass(frozen=True)
class SimulationResult(SocialResult):
    input: SimulationInput
    #: PASS de l'année de versement.
    pass_amount: float
    #: L'ancien régime s'applique car la rétroactivité 2026 est censurée.
    old_regime_restored: bool
    old_exemption: float
    old_taxable: float
    old_tax: ExceptionalIncomeTax
    new_exemption: float
    new_taxable: float
    new_tax: ExceptionalIncomeTax
    base_tax: float
    #: Écart d'impôt avec l'ancien régime, case 0XX dans les deux cas.
    extra_tax: float
    #: À la charge de l'employeur ; n'entre pas dans le net du salarié.
    employer_contribution_base: float
    employer_contribution: float
    #: Net après impôt (case 0XX) et CSG/CRDS.
    net: float


@dataclass(frozen=True)
class RetroactivityComparison:
    upheld: SimulationResult
    censored: SimulationResult
    #: Net supplémentaire pour le salarié si la rétroactivité est censurée.
    net_gain: float


def compute_income_tax(taxable_income: float, parts: float = 1) -> float:
    """Impôt brut du foyer, hors décote et plafonnement du quotient familial."""
    shares = max(1.0, to_amount(parts))
    per_part = to_amount(taxable_income) / shares
    # Boucle explicite : depuis Python 3.12, sum() compense les erreurs d'arrondi des flottants,
    # et le résultat dépendrait donc de la version.
    tax = 0.0
    for index, bracket in enumerate(TAX_BRACKETS_2027):
        last = index + 1 == len(TAX_BRACKETS_2027)
        upper = math.inf if last else TAX_BRACKETS_2027[index + 1].threshold
        tax += max(0.0, min(per_part, upper) - bracket.threshold) * bracket.rate
    return shares * tax


def marginal_rate(taxable_income: float, parts: float = 1) -> float:
    """Taux de la tranche atteinte par le foyer."""
    per_part = to_amount(taxable_income) / max(1.0, to_amount(parts))
    return max((b.rate for b in TAX_BRACKETS_2027 if per_part > b.threshold), default=0)


def next_bracket(taxable_income: float, parts: float = 1) -> Optional[NextBracket]:
    """Tranche suivante pour le foyer, ou ``None`` s'il est déjà à 45 %."""
    shares = max(1.0, to_amount(parts))
    per_part = to_amount(taxable_income) / shares
    for bracket in TAX_BRACKETS_2027:
        if bracket.threshold > 0 and per_part <= bracket.threshold:
            return NextBracket(rate=bracket.rate, household_threshold=bracket.threshold * shares)
    return None


def compute_exceptional_income_tax(household: float, exceptional: float, parts: float = 1) -> ExceptionalIncomeTax:
    """Système du quotient (CGI art. 163-0 A, case 0XX) : ``4 × (IR(R + I/4) - IR(R))``.

    La condition de revenu exceptionnel (moyenne des trois dernières années) n'est pas vérifiée.
    """
    base = compute_income_tax(household, parts)
    extra = to_amount(exceptional)
    standard = compute_income_tax(household + extra, parts) - base
    quotient = 4 * (compute_income_tax(household + extra / 4, parts) - base)
    return ExceptionalIncomeTax(standard=standard, quotient=quotient, saving=max(0.0, standard - quotient))


def compute_old_regime_exemption(
    *, rupture_type: RuptureType, total: float, annual_salary: float, legal_amount: float, pass_amount: float
) -> float:
    """CGI art. 80 duodecies, ancien régime : la plus élevée des trois limites, PSE exonéré en totalité.

    Les limites « 2 × la rémunération annuelle » et « 50 % de l'indemnité » sont bornées à 6 PASS.
    """
    check_choice("rupture_type", rupture_type, get_args(RuptureType))
    if rupture_type == "pse":
        return total
    cap = OLD_REGIME_CAP_PASS * pass_amount
    return min(total, max(legal_amount, min(2 * annual_salary, cap), min(0.5 * total, cap)))


def compute_social(
    *, total: float, legal_amount: float, pass_amount: float, is_executive: bool = False
) -> SocialResult:
    """CSG/CRDS et seuils sociaux de 2, 5 (mandataire social) et 10 PASS.

    Régime des ruptures prenant effet au plus tard le 31 décembre 2026.
    """
    threshold = (EXECUTIVE_FULL_LIABILITY_PASS if is_executive else FULL_LIABILITY_PASS) * pass_amount
    full_liability = total > threshold
    social_cap = SOCIAL_EXEMPTION_PASS * pass_amount
    csg_exemption = 0.0 if full_liability else min(total, legal_amount, social_cap)
    csg_base = total - csg_exemption
    alert: SocialAlert = "aucune"
    if full_liability:
        alert = "plus-5-pass-dirigeant" if is_executive else "plus-10-pass"
    elif total > social_cap:
        alert = "plus-2-pass"
    return SocialResult(
        alert=alert,
        full_liability=full_liability,
        full_liability_threshold=threshold,
        csg_exemption=csg_exemption,
        csg_base=csg_base,
        csg_amount=csg_base * CSG_CRDS_RATE,
        amount_beyond_social_cap=max(0.0, total - social_cap),
    )


def simulate(
    *,
    year: PassYear,
    rupture_type: RuptureType,
    total: float,
    annual_salary: float,
    legal_amount: float,
    household_income: float,
    parts: float = 1,
    is_executive: bool = False,
    scenario: Scenario = "budget2027",
) -> SimulationResult:
    """Simulation complète, du brut au net.

    EN: gross-to-net simulation of a French severance payment.

    :param year: année de versement, 2026 ou 2027.
    :param total: indemnité totale brute.
    :param annual_salary: rémunération brute de l'année civile précédente.
    :param legal_amount: montant légal ou conventionnel de l'indemnité.
    :param household_income: revenu net imposable du foyer, hors indemnité.
    :param parts: nombre de parts de quotient familial.
    :param is_executive: vrai pour un mandataire social.
    :raises ValueError: année, type de rupture ou scénario inconnu.
    """
    check_choice("year", year, get_args(PassYear))
    check_choice("rupture_type", rupture_type, get_args(RuptureType))
    check_choice("scenario", scenario, get_args(Scenario))
    data = SimulationInput(
        year=year,
        rupture_type=rupture_type,
        scenario=scenario,
        total=to_amount(total, MAX_AMOUNT),
        annual_salary=to_amount(annual_salary, MAX_AMOUNT),
        legal_amount=to_amount(legal_amount, MAX_AMOUNT),
        household_income=to_amount(household_income, MAX_AMOUNT),
        parts=max(1.0, to_amount(parts)),
        is_executive=is_executive,
    )
    pass_amount = PASS_BY_YEAR[year]

    old_exemption = compute_old_regime_exemption(
        rupture_type=rupture_type,
        total=data.total,
        annual_salary=data.annual_salary,
        legal_amount=data.legal_amount,
        pass_amount=pass_amount,
    )
    # Une censure ne vise que la rétroactivité : elle est sans effet sur 2027.
    old_regime_restored = scenario == "censure" and year == 2026
    new_exemption = old_exemption if old_regime_restored else min(data.total, pass_amount)

    old_tax = compute_exceptional_income_tax(data.household_income, data.total - old_exemption, data.parts)
    new_tax = compute_exceptional_income_tax(data.household_income, data.total - new_exemption, data.parts)
    social = compute_social(
        total=data.total, legal_amount=data.legal_amount, pass_amount=pass_amount, is_executive=is_executive
    )

    # Assiette : fraction exclue des cotisations selon le régime social en vigueur.
    contribution_base = 0.0
    if rupture_type == "rupture_conventionnelle" and not social.full_liability:
        contribution_base = min(old_exemption, SOCIAL_EXEMPTION_PASS * pass_amount)

    return SimulationResult(
        **asdict(social),
        input=data,
        pass_amount=pass_amount,
        old_regime_restored=old_regime_restored,
        old_exemption=old_exemption,
        old_taxable=data.total - old_exemption,
        old_tax=old_tax,
        new_exemption=new_exemption,
        new_taxable=data.total - new_exemption,
        new_tax=new_tax,
        base_tax=compute_income_tax(data.household_income, data.parts),
        extra_tax=new_tax.quotient - old_tax.quotient,
        employer_contribution_base=contribution_base,
        employer_contribution=contribution_base * EMPLOYER_CONTRIBUTION_RATE,
        net=max(0.0, data.total - new_tax.quotient - social.csg_amount),
    )


def compare_retroactivity(
    *,
    year: PassYear,
    rupture_type: RuptureType,
    total: float,
    annual_salary: float,
    legal_amount: float,
    household_income: float,
    parts: float = 1,
    is_executive: bool = False,
) -> RetroactivityComparison:
    """Compare les deux issues possibles devant le Conseil constitutionnel (affaire 2026-919 DC)."""

    def run(scenario: Scenario) -> SimulationResult:
        return simulate(
            year=year,
            rupture_type=rupture_type,
            total=total,
            annual_salary=annual_salary,
            legal_amount=legal_amount,
            household_income=household_income,
            parts=parts,
            is_executive=is_executive,
            scenario=scenario,
        )

    upheld, censored = run("budget2027"), run("censure")
    return RetroactivityComparison(upheld=upheld, censored=censored, net_gain=censored.net - upheld.net)
