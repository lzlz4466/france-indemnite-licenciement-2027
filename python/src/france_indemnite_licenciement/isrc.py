"""Indemnité spécifique de rupture conventionnelle (ISRC) des agents publics.

Décret n° 2019-1596 modifié par le décret n° 2026-746 du 6 août 2026, en vigueur le
8 août 2026 ; CGFP art. L.552-1 à L.552-5 ; circulaire DGAFP CPPF2619494C du 7 août 2026.
Montants en euros, non arrondis.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Optional, Tuple, get_args

from ._nombres import check_choice, round_half_up, to_amount
from .fiscalite import PassYear, SimulationResult, simulate

__all__ = [
    "AgentStatus",
    "IsrcBand",
    "IsrcScale",
    "IsrcRange",
    "IsrcResult",
    "MAX_COUNTED_YEARS",
    "MAX_RBA",
    "MAX_SERVICE_YEARS",
    "MAX_SERVICE_MONTHS",
    "ISRC_PASS_YEAR",
    "SCALE_2026",
    "SCALE_2019",
    "isrc_range",
    "compute_isrc",
    "negotiated_amount",
    "isrc_tax",
]

#: Fonctionnaire titulaire, contractuel en CDI ou contractuel en CDD.
AgentStatus = Literal["titulaire", "cdi", "cdd"]

#: Ancienneté maximale retenue, en années complètes.
MAX_COUNTED_YEARS = 24
# Bornes de saisie : au-delà, il s'agit d'une faute de frappe.
MAX_RBA = 1_200_000
MAX_SERVICE_YEARS = 50
MAX_SERVICE_MONTHS = 11
#: PASS utilisé pour l'estimation fiscale de l'ISRC.
ISRC_PASS_YEAR: PassYear = 2027
#: Revenu imposable approché : rémunération brute moins 10 %.
_TAXABLE_SHARE = 0.9


@dataclass(frozen=True)
class IsrcBand:
    """Tranche du plancher : ``rate`` mois de salaire brut par année entre ``start`` et ``end``."""

    start: int
    end: int
    rate: float


@dataclass(frozen=True)
class IsrcScale:
    floor: Tuple[IsrcBand, ...]
    #: Plafond : fraction de la rémunération brute annuelle (RBA) par année d'ancienneté.
    ceiling: float


#: Barème du décret n° 2026-746 : plafond de 12 mois de rémunération brute.
SCALE_2026 = IsrcScale(
    floor=(
        IsrcBand(0, 10, 1 / 6),
        IsrcBand(10, 15, 1 / 5),
        IsrcBand(15, 20, 1 / 4),
        IsrcBand(20, MAX_COUNTED_YEARS, 1 / 3),
    ),
    ceiling=1 / 24,
)

#: Barème d'origine du décret n° 2019-1596, applicable jusqu'au 7 août 2026 : plafond de 24 mois.
SCALE_2019 = IsrcScale(
    floor=(
        IsrcBand(0, 10, 1 / 4),
        IsrcBand(10, 15, 2 / 5),
        IsrcBand(15, 20, 1 / 2),
        IsrcBand(20, MAX_COUNTED_YEARS, 3 / 5),
    ),
    ceiling=1 / 12,
)


@dataclass(frozen=True)
class IsrcRange:
    floor: float
    ceiling: float


@dataclass(frozen=True)
class IsrcResult:
    #: Le CDD n'ouvre pas droit à la rupture conventionnelle : tous les montants valent 0.
    eligible: bool
    rba: float
    years: int
    #: Mois au-delà de la dernière année complète, non retenus.
    ignored_months: int
    counted_years: int
    #: Vrai si l'ancienneté dépasse 24 ans.
    capped: bool
    #: Fourchette du décret n° 2026-746.
    current: IsrcRange
    #: Fourchette de l'ancien barème, pour comparaison.
    former: IsrcRange
    #: Fourchette à la prochaine année complète, ou ``None`` une fois les 24 ans atteints.
    next_year: Optional[IsrcRange]


def isrc_range(rba: float, years: float, scale: IsrcScale = SCALE_2026) -> IsrcRange:
    """Plancher et plafond pour ``years`` années complètes, dont seules les 24 premières comptent."""
    annual = to_amount(rba, MAX_RBA)
    counted = min(MAX_COUNTED_YEARS, math.floor(to_amount(years)))
    months = 0.0
    for band in scale.floor:
        months += max(0, min(counted, band.end) - band.start) * band.rate
    return IsrcRange(floor=(annual / 12) * months, ceiling=annual * scale.ceiling * counted)


def compute_isrc(status: AgentStatus, rba: float, years: float, months: float = 0) -> IsrcResult:
    """Fourchette légale de l'ISRC, comparée à l'ancien barème.

    EN: legal range of the severance payment for French civil servants.

    :param rba: rémunération brute annuelle de l'année civile précédant la rupture.
    :param years: années complètes de services publics.
    :param months: mois supplémentaires, signalés mais non retenus.
    :raises ValueError: statut inconnu.

    >>> isrc = compute_isrc("titulaire", rba=50_000, years=15, months=6)
    >>> round(isrc.current.floor), round(isrc.current.ceiling)
    (11111, 31250)
    """
    check_choice("status", status, get_args(AgentStatus))
    eligible = status != "cdd"
    annual = to_amount(rba, MAX_RBA)
    full_years = math.floor(to_amount(years, MAX_SERVICE_YEARS))
    usable = annual if eligible else 0.0
    return IsrcResult(
        eligible=eligible,
        rba=annual,
        years=full_years,
        ignored_months=math.floor(to_amount(months, MAX_SERVICE_MONTHS)),
        counted_years=min(MAX_COUNTED_YEARS, full_years),
        capped=full_years > MAX_COUNTED_YEARS,
        current=isrc_range(usable, full_years, SCALE_2026),
        former=isrc_range(usable, full_years, SCALE_2019),
        next_year=isrc_range(annual, full_years + 1) if eligible and full_years < MAX_COUNTED_YEARS else None,
    )


def negotiated_amount(bounds: IsrcRange, share: float) -> float:
    """Montant situé à ``share`` (0 à 1) entre plancher et plafond.

    Arrondi à la dizaine d'euros, sans jamais sortir de la fourchette légale.
    """
    position = min(1.0, to_amount(share))
    if position == 0:
        return bounds.floor
    if position == 1:
        return bounds.ceiling
    target = bounds.floor + (bounds.ceiling - bounds.floor) * position
    return min(bounds.ceiling, max(bounds.floor, round_half_up(target / 10) * 10))


def isrc_tax(amount: float, rba: float) -> SimulationResult:
    """Impôt et CSG/CRDS estimés sur une ISRC versée en 2027, pour une part.

    L'ISRC entière est hors CSG/CRDS jusqu'à 2 PASS (CSS art. L136-1-1, III, 5° bis) : la
    part exonérée est le montant versé, et non le plancher. Le revenu du foyer est approché
    par 90 % de la RBA ; pour un autre foyer, appeler :func:`simulate` avec
    ``legal_amount=amount``.

    Les champs ``employer_contribution*`` suivent les règles du secteur privé : ne pas les
    utiliser pour l'ISRC.
    """
    return simulate(
        year=ISRC_PASS_YEAR,
        rupture_type="rupture_conventionnelle",
        total=amount,
        annual_salary=rba,
        legal_amount=amount,
        household_income=round_half_up(to_amount(rba, MAX_RBA) * _TAXABLE_SHARE),
    )
