"""Conversions numériques communes aux modules de calcul."""

from __future__ import annotations

import math
from typing import Any, Tuple

#: Borne haute d'un montant saisi, en euros : au-delà, il s'agit d'une faute de frappe.
MAX_AMOUNT = 100_000_000


def to_amount(value: Any, maximum: float = math.inf) -> float:
    """Ramène toute saisie invalide, négative ou infinie à 0 et la plafonne à ``maximum``.

    EN: sanitises any input into a finite, non-negative float capped at ``maximum``.
    """
    if isinstance(value, str) and "_" in value:
        return 0.0
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return min(number, float(maximum)) if math.isfinite(number) and number > 0 else 0.0


def round_half_up(value: float) -> int:
    """Arrondi à l'entier le plus proche, 0,5 vers le haut (``round`` arrondit au pair)."""
    lower = math.floor(value)
    return lower + 1 if value - lower >= 0.5 else lower


def check_choice(name: str, value: Any, choices: Tuple[Any, ...]) -> None:
    """Lève ``ValueError`` si ``value`` n'est pas l'une des valeurs admises."""
    if value not in choices:
        raise ValueError(f"{name} : {value!r} invalide, valeurs admises : {', '.join(map(repr, choices))}")
