"""Calendrier légal de la rupture conventionnelle (salariés du privé).

Code du travail art. L1237-13 (rétractation), L1237-14 (homologation), R1231-1 (report des
délais), L1237-15 et R2421-4 (salarié protégé), L3134-13 (fêtes d'Alsace-Moselle) ; CPC
art. 641 et 642. Les dates s'écrivent ``datetime.date`` ou « AAAA-MM-JJ ».
"""

from __future__ import annotations

import calendar as _calendar
import math
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Any, List, Literal, Mapping, Optional, Tuple, Union, get_args

from ._nombres import check_choice

__all__ = [
    "Region",
    "Employee",
    "DateLike",
    "REGION_BASIS",
    "MIN_YEAR",
    "MAX_YEAR",
    "RETRACTION_DAYS",
    "HOMOLOGATION_DAYS",
    "INSPECTION_MONTHS",
    "MAX_DELAY_DAYS",
    "Holiday",
    "Skipped",
    "Deadline",
    "Calendar",
    "is_supported_date",
    "add_months",
    "easter_sunday",
    "public_holidays",
    "holiday_name",
    "extend_deadline",
    "compute_forward",
    "compute_backward",
    "build_ics",
]

#: En Alsace-Moselle, le Vendredi saint (« vs ») n'est férié que dans les communes ayant un
#: temple protestant ou une église mixte (art. L3134-13, 2°).
Region = Literal["metropole", "alsace-sans-vs", "alsace-avec-vs"]
Employee = Literal["classique", "protege"]
DateLike = Union[date, str]

#: Base de calcul de chaque région, reprise dans le fichier .ics.
REGION_BASIS: Mapping[str, str] = {
    "metropole": "France métropolitaine, 11 jours fériés",
    "alsace-sans-vs": (
        "Alsace-Moselle, avec le 26 décembre mais sans le Vendredi saint "
        "(commune sans temple protestant ni église mixte, art. L3134-13, 2°)"
    ),
    "alsace-avec-vs": (
        "Alsace-Moselle, avec le Vendredi saint et le 26 décembre "
        "(commune avec temple protestant ou église mixte, art. L3134-13, 2°)"
    ),
}

#: Années vérifiées par les tests ; le calcul des fêtes vaut pour tout le calendrier grégorien.
MIN_YEAR = 2025
MAX_YEAR = 2029

RETRACTION_DAYS = 15
HOMOLOGATION_DAYS = 15
INSPECTION_MONTHS = 2
MAX_DELAY_DAYS = 30

# Aucune procédure ne dure moins de 25 jours ni plus de 200 : bornes du calcul inverse.
_SHORTEST = 25
_LONGEST = 200

_ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
_SATURDAY = 5
_SUNDAY = 6


@dataclass(frozen=True)
class Holiday:
    date: date
    name: str


@dataclass(frozen=True)
class Skipped:
    date: date
    #: « samedi », « dimanche » ou le nom de la fête.
    reason: str


@dataclass(frozen=True)
class Deadline:
    #: Date retenue après report.
    date: date
    #: Jours fermés franchis par le report.
    skipped: Tuple[Skipped, ...]


@dataclass(frozen=True)
class Calendar:
    region: Region
    employee: Employee
    #: Jours pris par l'employeur avant d'envoyer la demande.
    delay_days: int
    signature: date
    #: 15e jour calendaire, avant report éventuel.
    retraction_theoretical: date
    retraction_end: date
    retraction_skipped: Tuple[Skipped, ...]
    send_date: date
    #: 15e jour ouvrable, ou terme des 2 mois pour un salarié protégé.
    decision_theoretical: date
    decision_date: date
    decision_skipped: Tuple[Skipped, ...]
    #: Fêtes tombant pendant les 15 jours ouvrables, qui allongent l'instruction.
    instruction_holidays: Tuple[Skipped, ...]
    #: Salarié protégé : repère seulement, l'autorisation écrite est obligatoire.
    earliest_end: date
    total_days: int


def _to_date(value: DateLike) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str) and _ISO_DATE.fullmatch(value):
        return date.fromisoformat(value)
    raise ValueError(f"date invalide : {value!r}, format attendu AAAA-MM-JJ")


def _add_days(day: date, days: int) -> date:
    return day + timedelta(days=days)


def is_supported_date(value: DateLike) -> bool:
    """Vrai pour une date valide comprise entre 2025 et 2029."""
    try:
        return MIN_YEAR <= _to_date(value).year <= MAX_YEAR
    except ValueError:
        return False


def add_months(value: DateLike, months: int) -> date:
    """Même quantième ``months`` mois plus tard, ou dernier jour du mois s'il n'existe pas (CPC art. 641)."""
    day = _to_date(value)
    years, month_index = divmod(day.month - 1 + months, 12)
    year, month = day.year + years, month_index + 1
    return date(year, month, min(day.day, _calendar.monthrange(year, month)[1]))


# ---------- Jours fériés ----------


def easter_sunday(year: int) -> date:
    """Dimanche de Pâques, algorithme grégorien de Meeus."""
    a = year % 19
    b, c = divmod(year, 100)
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * el) // 451
    month, day = divmod(h + el - 7 * m + 114, 31)
    return date(year, month, day + 1)


@lru_cache(maxsize=None)
def _holidays(year: int, region: Region) -> Mapping[date, str]:
    check_choice("region", region, get_args(Region))
    easter = easter_sunday(year)
    # Si l'Ascension tombe un 1er ou un 8 mai, c'est son nom qui est retenu.
    days = {
        date(year, 1, 1): "Jour de l'An",
        _add_days(easter, 1): "Lundi de Pâques",
        date(year, 5, 1): "Fête du Travail",
        date(year, 5, 8): "Victoire de 1945",
        _add_days(easter, 39): "Ascension",
        _add_days(easter, 50): "Lundi de Pentecôte",
        date(year, 7, 14): "Fête nationale",
        date(year, 8, 15): "Assomption",
        date(year, 11, 1): "Toussaint",
        date(year, 11, 11): "Armistice de 1918",
        date(year, 12, 25): "Noël",
    }
    if region == "alsace-avec-vs":
        days[_add_days(easter, -2)] = "Vendredi saint"
    if region != "metropole":
        days[date(year, 12, 26)] = "Saint-Étienne"
    return days


def public_holidays(year: int, region: Region = "metropole") -> List[Holiday]:
    """Jours fériés de l'année, dans l'ordre : 11 en métropole, 12 ou 13 en Alsace-Moselle."""
    return [Holiday(day, name) for day, name in sorted(_holidays(year, region).items())]


def holiday_name(value: DateLike, region: Region = "metropole") -> Optional[str]:
    """Nom de la fête, ou ``None`` si le jour n'est pas férié dans cette région."""
    day = _to_date(value)
    return _holidays(day.year, region).get(day)


# ---------- Report des délais ----------


def _closed_reason(day: date, region: Region) -> Optional[str]:
    holiday = holiday_name(day, region)
    if holiday:
        return holiday
    return {_SATURDAY: "samedi", _SUNDAY: "dimanche"}.get(day.weekday())


def extend_deadline(value: DateLike, region: Region = "metropole") -> Deadline:
    """Reporte au premier jour ouvré un délai expirant un samedi, un dimanche ou un jour férié.

    Code du travail art. R1231-1 et CPC art. 642.
    """
    day = _to_date(value)
    skipped: List[Skipped] = []
    reason = _closed_reason(day, region)
    while reason:
        skipped.append(Skipped(day, reason))
        day = _add_days(day, 1)
        reason = _closed_reason(day, region)
    return Deadline(day, tuple(skipped))


def _add_ouvrables(start: date, count: int, region: Region) -> Deadline:
    """n-ième jour ouvrable (du lundi au samedi, hors fêtes) après ``start``, qui ne compte pas."""
    holidays: List[Skipped] = []
    day = start
    left = count
    while left > 0:
        day = _add_days(day, 1)
        if day.weekday() == _SUNDAY:
            continue
        holiday = holiday_name(day, region)
        if holiday:
            holidays.append(Skipped(day, holiday))
        else:
            left -= 1
    return Deadline(day, tuple(holidays))


# ---------- Calcul direct et calcul inverse ----------


def _clean_delay(value: Any) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0
    return min(MAX_DELAY_DAYS, max(0, math.floor(number))) if math.isfinite(number) else 0


def compute_forward(
    signature: DateLike, region: Region = "metropole", employee: Employee = "classique", delay_days: float = 0
) -> Calendar:
    """Calendrier à partir de la date de signature.

    15 jours calendaires de rétractation, envoi de la demande (TéléRC), puis 15 jours
    ouvrables d'instruction par la DREETS. Pour un salarié protégé, l'instruction est
    représentée par un repère de 2 mois : seule une autorisation écrite de l'inspection du
    travail permet la rupture, et le silence vaut refus.

    :param delay_days: jours pris par l'employeur avant l'envoi, ramenés entre 0 et 30.
    :raises ValueError: date, région ou type de salarié invalide.
    """
    check_choice("region", region, get_args(Region))
    check_choice("employee", employee, get_args(Employee))
    signed = _to_date(signature)
    delay = _clean_delay(delay_days)

    retraction_theoretical = _add_days(signed, RETRACTION_DAYS)
    retraction = extend_deadline(retraction_theoretical, region)
    send_date = _add_days(retraction.date, 1 + delay)

    instruction_holidays: Tuple[Skipped, ...] = ()
    if employee == "protege":
        decision_theoretical = add_months(send_date, INSPECTION_MONTHS)
        decision = Deadline(decision_theoretical, ())
    else:
        counted = _add_ouvrables(send_date, HOMOLOGATION_DAYS, region)
        decision_theoretical = counted.date
        instruction_holidays = counted.skipped
        decision = extend_deadline(decision_theoretical, region)
    earliest_end = _add_days(decision.date, 1)

    return Calendar(
        region=region,
        employee=employee,
        delay_days=delay,
        signature=signed,
        retraction_theoretical=retraction_theoretical,
        retraction_end=retraction.date,
        retraction_skipped=retraction.skipped,
        send_date=send_date,
        decision_theoretical=decision_theoretical,
        decision_date=decision.date,
        decision_skipped=decision.skipped,
        instruction_holidays=instruction_holidays,
        earliest_end=earliest_end,
        total_days=(earliest_end - signed).days,
    )


def compute_backward(
    target: DateLike, region: Region = "metropole", employee: Employee = "classique", delay_days: float = 0
) -> Calendar:
    """Dernière signature dont le calcul direct aboutit au plus tard à la date de départ souhaitée."""
    wanted = _to_date(target)
    for days in range(_SHORTEST, _LONGEST + 1):
        result = compute_forward(_add_days(wanted, -days), region, employee, delay_days)
        if result.earliest_end <= wanted:
            return result
    raise ValueError(f"aucune date de signature trouvée pour {wanted}")


# ---------- Export iCalendar (RFC 5545) ----------


def _escape_text(text: str) -> str:
    return re.sub(r"([\\;,])", r"\\\1", text).replace("\r\n", "\\n").replace("\n", "\\n")


def _fold_line(line: str) -> str:
    """Lignes d'au plus 75 octets UTF-8, sans couper un caractère ; la suite commence par une espace."""
    out: List[str] = []
    size = 0
    for char in line:
        length = len(char.encode("utf-8"))
        if size + length > 75:
            out.append("\r\n ")
            size = 1
        out.append(char)
        size += length
    return "".join(out)


def build_ics(calendar: Calendar, now: Optional[datetime] = None) -> str:
    """Fichier .ics (RFC 5545) : fin de rétractation, envoi de la demande, départ possible.

    À écrire en UTF-8 sans conversion des fins de ligne (``open(..., newline="")``).

    :param now: horodatage ``DTSTAMP``, heure actuelle par défaut ; sans fuseau, il est lu en UTC.
    """
    moment = now if now is not None else datetime.now(timezone.utc)
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc)
    stamp = moment.strftime("%Y%m%dT%H%M%SZ")
    basis = f"Jours fériés retenus : {REGION_BASIS[calendar.region]}."
    if calendar.employee == "protege":
        send_summary = "Rupture conventionnelle : demande à l'inspection du travail"
        send_text = (
            "Premier jour possible pour demander l'autorisation, après avis du CSE s'il est requis (art. L1237-15)."
        )
        end_summary = "Rupture conventionnelle : départ, repère à confirmer"
        end_text = (
            "Repère après 2 mois d'instruction. Le contrat ne peut être rompu que le lendemain "
            "d'une autorisation écrite ; le silence vaut refus."
        )
    else:
        send_summary = "Rupture conventionnelle : envoi de la demande sur TéléRC"
        send_text = "Premier jour possible pour demander l'homologation à la DREETS (art. L1237-14)."
        end_summary = "Rupture conventionnelle : départ possible au plus tôt"
        end_text = "Estimation, sous réserve de l'homologation. Vérifiez la date sur l'attestation TéléRC."
    events = (
        (
            "retractation",
            calendar.retraction_end,
            "Rupture conventionnelle : fin du délai de rétractation",
            "Dernier jour pour se rétracter par lettre attestant sa date de réception "
            "(Code du travail, art. L1237-13).",
        ),
        ("envoi", calendar.send_date, send_summary, send_text),
        ("depart", calendar.earliest_end, end_summary, end_text),
    )
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//licenciementnet.com//Calendrier rupture conventionnelle//FR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
    ]
    for event_id, day, summary, description in events:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{event_id}-{calendar.signature:%Y%m%d}-{day:%Y%m%d}@licenciementnet.com",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
            f"DTEND;VALUE=DATE:{_add_days(day, 1):%Y%m%d}",
            f"SUMMARY:{_escape_text(summary)}",
            "DESCRIPTION:" + _escape_text(f"{description}\n{basis}"),
            "TRANSP:TRANSPARENT",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(map(_fold_line, lines)) + "\r\n"
