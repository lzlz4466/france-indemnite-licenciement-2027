"""Indemnité légale de licenciement, minimum de l'indemnité de rupture conventionnelle.

Code du travail, art. L1234-9, R1234-1, R1234-2 et R1234-4.
Montants en euros, non arrondis.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from ._nombres import MAX_AMOUNT, to_amount

__all__ = [
    "MIN_SERVICE_MONTHS",
    "MAX_YEARS",
    "MAX_EXTRA_MONTHS",
    "ReferenceBasis",
    "LegalIndemnityResult",
    "compute_legal_indemnity",
]

ReferenceBasis = Literal["12-mois", "3-mois"]

#: Ancienneté ouvrant droit à l'indemnité (art. L1234-9).
MIN_SERVICE_MONTHS = 8
MAX_YEARS = 60
MAX_EXTRA_MONTHS = 11


@dataclass(frozen=True)
class LegalIndemnityResult:
    #: Faux si l'ancienneté est inférieure à 8 mois.
    eligible: bool
    total_months: int
    #: La plus favorable des deux moyennes (art. R1234-4).
    reference_salary: float
    reference_basis: ReferenceBasis
    years_up_to_10: float
    years_beyond_10: float
    #: Indemnité légale brute minimale.
    amount: float


def compute_legal_indemnity(
    salary12: float, years: float, months: float = 0, salary3: float = 0
) -> LegalIndemnityResult:
    """1/4 de mois de salaire par an jusqu'à 10 ans, 1/3 au-delà, au prorata des mois complets.

    EN: French statutory severance pay, before tax and social levies.

    :param salary12: moyenne mensuelle brute des 12 derniers mois.
    :param years: années complètes d'ancienneté (60 au plus).
    :param months: mois complets au-delà des années (0 à 11).
    :param salary3: moyenne mensuelle brute des 3 derniers mois, primes proratisées.

    >>> compute_legal_indemnity(salary12=4500, years=12).amount
    14250.0
    """
    average12 = to_amount(salary12, MAX_AMOUNT)
    average3 = to_amount(salary3, MAX_AMOUNT)
    reference_salary = max(average12, average3)
    # Seuls les mois complets comptent (art. R1234-1).
    total_months = math.floor(to_amount(years, MAX_YEARS)) * 12 + math.floor(to_amount(months, MAX_EXTRA_MONTHS))
    months_up_to_10 = min(total_months, 120)
    months_beyond_10 = max(0, total_months - 120)
    eligible = total_months >= MIN_SERVICE_MONTHS
    amount = (reference_salary * (months_up_to_10 / 4 + months_beyond_10 / 3)) / 12
    return LegalIndemnityResult(
        eligible=eligible,
        total_months=total_months,
        reference_salary=reference_salary,
        reference_basis="3-mois" if average3 > average12 else "12-mois",
        years_up_to_10=months_up_to_10 / 12,
        years_beyond_10=months_beyond_10 / 12,
        amount=min(float(MAX_AMOUNT), amount) if eligible else 0.0,
    )
