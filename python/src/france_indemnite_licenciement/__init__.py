"""Indemnités de rupture en France : droit du travail, fiscalité 2026-2027, ISRC et calendrier.

Quatre modules sans dépendance : ``legale``, ``fiscalite``, ``isrc`` et ``calendrier``.
Toute leur API publique est accessible depuis ce paquet.

Estimations indépendantes, sans valeur de conseil juridique ou fiscal.
Calculateurs en ligne : https://licenciementnet.com/
"""

from . import calendrier, fiscalite, isrc, legale
from ._nombres import MAX_AMOUNT, to_amount
from .calendrier import *  # noqa: F401,F403
from .fiscalite import *  # noqa: F401,F403
from .isrc import *  # noqa: F401,F403
from .legale import *  # noqa: F401,F403

__version__ = "1.0.0"

__all__ = ["__version__", "MAX_AMOUNT", "to_amount"]
__all__ += legale.__all__
__all__ += fiscalite.__all__
__all__ += isrc.__all__
__all__ += calendrier.__all__
