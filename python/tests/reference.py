"""Rejoue en Python des cas calculés par le moteur TypeScript de licenciementnet.com.

Chaque cas s'écrit ``{"fn": ..., "args": {...}, "out": ...}``, avec les noms camelCase d'origine.
"""

import dataclasses
import re
from datetime import date, datetime

import france_indemnite_licenciement as fil

_RENAMED = {
    "type": "rupture_type",
    "pass": "pass_amount",
    "years_up_to10": "years_up_to_10",
    "years_beyond10": "years_beyond_10",
}


def snake(name):
    key = re.sub(r"[A-Z]", lambda m: "_" + m.group().lower(), name)
    return _RENAMED.get(key, key)


def from_ts(value):
    if isinstance(value, dict):
        return {snake(k): from_ts(v) for k, v in value.items()}
    if isinstance(value, list):
        return [from_ts(v) for v in value]
    return value


def plain(value):
    """Résultat Python ramené à des types JSON."""
    if dataclasses.is_dataclass(value):
        return {f.name: plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, date):
        return value.isoformat()
    return value


def _isrc(args):
    return {
        "result": fil.compute_isrc(**{k: args[k] for k in ("status", "rba", "years", "months")}),
        "negotiated": fil.negotiated_amount(
            fil.isrc_range(args["rba"], args["years"]), args["share"]
        ),
    }


def _ics(args):
    args = dict(args)
    now = datetime.strptime(args.pop("now"), "%Y-%m-%dT%H:%M:%S.%fZ")
    return fil.build_ics(fil.compute_forward(**args), now)


FUNCTIONS = {
    "legal": lambda a: fil.compute_legal_indemnity(**a),
    "simulate": lambda a: fil.simulate(**a),
    "netGain": lambda a: fil.compare_retroactivity(**a).net_gain,
    "marginalRate": lambda a: fil.marginal_rate(**a),
    "nextBracket": lambda a: fil.next_bracket(**a),
    "isrc": _isrc,
    "isrcTax": lambda a: fil.isrc_tax(**a),
    "holidays": lambda a: fil.public_holidays(**a),
    "addMonths": lambda a: fil.add_months(**a),
    "forward": lambda a: fil.compute_forward(**a),
    "backward": lambda a: fil.compute_backward(**a),
    "ics": _ics,
}


def replay(case):
    """Renvoie ``(obtenu, attendu)``. Les flottants doivent être identiques au bit près."""
    result = FUNCTIONS[case["fn"]]({snake(k): v for k, v in case["args"].items()})
    if isinstance(result, dict):
        result = {k: plain(v) for k, v in result.items()}
    return plain(result), from_ts(case["out"])
