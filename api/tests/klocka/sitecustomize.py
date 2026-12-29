"""Ställbar klocka för en API-process: läggs på PYTHONPATH och läses in före appen.

datetime.now() och utcnow() ger tiden (UTC) i filen TEST_NU_FIL, läst vid varje anrop.
date.today() och time.time() styrs inte.
"""
import datetime as _dt
import os
from pathlib import Path

_Riktig = _dt.datetime
_FIL = Path(os.environ["TEST_NU_FIL"])


def _nu():
    return _Riktig.fromisoformat(_FIL.read_text().strip()).replace(tzinfo=_dt.timezone.utc)


class _Meta(type):
    def __instancecheck__(cls, varde):
        return isinstance(varde, _Riktig)


class _Klocka(_Riktig, metaclass=_Meta):
    @classmethod
    def now(cls, tz=None):
        return _nu().astimezone(tz) if tz else _nu().astimezone().replace(tzinfo=None)

    @classmethod
    def utcnow(cls):
        return _nu().replace(tzinfo=None)


_dt.datetime = _Klocka
