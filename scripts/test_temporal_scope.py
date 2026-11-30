from datetime import date
from app.retrieval.scope_resolver import TemporalScope, format_temporal_scope

cases = [
    (date(2026, 11, 11), date(2026, 11, 11), "on 11/11/2026"),
    (date(2026, 11, 9), date(2026, 11, 11), "from 09/11/2026 to 11/11/2026"),
    (date(2026, 11, 2), date(2026, 11, 8), "from 02/11/2026 to 08/11/2026"),
]

for start, end, expected in cases:
    scope = TemporalScope(start, end, ("shift",), True)
    actual = format_temporal_scope(scope)
    assert actual == expected, f"Expected {expected}, got {actual}"

print("Temporal formatting checks passed.")