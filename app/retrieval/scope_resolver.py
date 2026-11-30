import json
import re
from dataclasses import dataclass
from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


METRIC_TYPE_PRIORITY = ("PMS", "QMS", "CMS")
CATALOG_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "kpi_catalog.json"
)


def load_department_aliases() -> dict[str, list[str]]:
    with CATALOG_PATH.open(encoding="utf-8") as file:
        catalog = json.load(file)

    return catalog["departments"]


DEPARTMENT_ALIASES = load_department_aliases()
METRIC_TYPE_PATTERN = re.compile(
    r"\b(PMS|QMS|CMS)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class MetricScope:
    metric_types: tuple[str, ...]
    explicit: bool


def resolve_metric_scope(query: str) -> MetricScope:
    matches = METRIC_TYPE_PATTERN.findall(query)

    if matches:
        metric_types = tuple(dict.fromkeys(
            match.upper() for match in matches
        ))

        return MetricScope(
            metric_types=metric_types,
            explicit=True,
        )

    return MetricScope(
        metric_types=("PMS",),
        explicit=False,
    )

def matches_data_type(
    document: dict,
    data_types: tuple[str, ...] | set[str],
) -> bool:
    document_type = re.sub(
        r"[^a-z0-9]+",
        "_",
        document["search_fields"]["data_type"].lower(),
    ).strip("_")

    normalized_data_types = {
        re.sub(r"[^a-z0-9]+", "_", data_type.lower()).strip("_")
        for data_type in data_types
    }

    return document_type in normalized_data_types

def matches_metric_type(
    document: dict,
    metric_types: tuple[str, ...] | set[str],
) -> bool:
    document_type = document["search_fields"]["metric_type"].upper()

    return document_type in metric_types

def matches_department(
    document: dict,
    departments: tuple[str, ...] | set[str],
) -> bool:
    document_department = re.sub(
        r"[^a-z0-9]+",
        "",
        document["search_fields"]["department"].lower(),
    )

    normalized_departments = {
        re.sub(r"[^a-z0-9]+", "", department.lower())
        for department in departments
    }

    return document_department in normalized_departments

@dataclass(frozen=True)
class DepartmentScope:
    departments: tuple[str, ...] | None
    explicit: bool


def resolve_department_scope(query: str) -> DepartmentScope:
    normalized_query = re.sub(
        r"[^a-z0-9]+",
        " ",
        query.lower(),
    ).strip()

    normalized_query = re.sub(
        r"\brf\s*\d+\b",
        " ",
        normalized_query,
    )

    aliases = []

    for department, department_aliases in DEPARTMENT_ALIASES.items():
        for alias in department_aliases:
            normalized_alias = re.sub(
                r"[^a-z0-9]+",
                " ",
                alias.lower(),
            ).strip()

            aliases.append((normalized_alias, department))

    aliases.sort(key=lambda item: len(item[0]), reverse=True)

    matches = []
    matched_spans = []

    for alias, department in aliases:
        pattern = rf"\b{re.escape(alias)}\b"

        for match in re.finditer(pattern, normalized_query):
            start, end = match.span()

            if any(
                start < matched_end and end > matched_start
                for matched_start, matched_end in matched_spans
            ):
                continue

            matched_spans.append((start, end))

            if department not in matches:
                matches.append(department)

    return DepartmentScope(
        departments=tuple(matches) if matches else ("RINGFRAME",),
        explicit=bool(matches),
    )






BUSINESS_TIMEZONE = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class TemporalScope:
    start_date: date | None
    end_date: date | None
    data_types: tuple[str, ...]
    explicit: bool



def format_temporal_scope(scope: TemporalScope) -> str | None:
    if scope.start_date is None or scope.end_date is None:
        return None

    start = scope.start_date.strftime("%d/%m/%Y")
    end = scope.end_date.strftime("%d/%m/%Y")

    if scope.start_date == scope.end_date:
        return f"on {start}"

    return f"from {start} to {end}"


def _resolve_explicit_date_scope(
    query: str,
    current_date: date,
) -> TemporalScope | None:
    normalized_query = query.strip()

    date_patterns = [
        (
            r"(?<!\d)\d{4}-\d{1,2}-\d{1,2}(?!\d)",
            ("%Y-%m-%d",),
        ),
        (
            r"(?<!\d)\d{1,2}[-/]\d{1,2}[-/]\d{2,4}(?!\d)",
            ("%d-%m-%Y", "%d-%m-%y"),
        ),
        (
            r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b",
            ("%d %B %Y", "%d %b %Y"),
        ),
        (
            r"\b[A-Za-z]+\s+\d{1,2},?\s+\d{4}\b",
            ("%B %d %Y", "%b %d %Y"),
        ),
        (
            r"\b(\d{1,2})\s+"
            r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
            r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|"
            r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\b",
            ("%d %B", "%d %b"),
        ),
    ]


    for pattern, formats in date_patterns:
        match = re.search(pattern, normalized_query, re.IGNORECASE)

        if not match:
            continue

        value = match.group(0).replace(",", "")

        if "/" in value:
            value = value.replace("/", "-")

        parsed_date = None

        for date_format in formats:
            try:
                parsed = datetime.strptime(value, date_format)

                if "%Y" not in date_format:
                    parsed_date = parsed.date().replace(
                        year=current_date.year
                    )
                else:
                    parsed_date = parsed.date()

                break
            except ValueError:
                continue

        if parsed_date is None:
            continue

        data_types = (
            ("shift_live",)
            if parsed_date == current_date
            else ("shift",)
        )

        return TemporalScope(
            parsed_date,
            parsed_date,
            data_types,
            True,
        )

    month_year_patterns = [
        r"(?<![\d/-])\d{1,2}-\d{2,4}(?![-/]\d)",
        r"\b[A-Za-z]+\s+\d{4}\b",
    ]

    for pattern in month_year_patterns:
        match = re.search(pattern, normalized_query, re.IGNORECASE)

        if not match:
            continue

        value = match.group(0)

        try:
            if re.fullmatch(r"\d{1,2}-\d{2,4}", value):
                month_text, year_text = value.split("-")
                month = int(month_text)
                year = int(year_text)

                if len(year_text) == 2:
                    year += 2000
            else:
                try:
                    parsed_month = datetime.strptime(
                        value,
                        "%B %Y",
                    )
                except ValueError:
                    parsed_month = datetime.strptime(
                        value,
                        "%b %Y",
                    )

                month = parsed_month.month
                year = parsed_month.year

            start = date(year, month, 1)

            if month == 12:
                end = date(year + 1, 1, 1) - timedelta(days=1)
            else:
                end = date(year, month + 1, 1) - timedelta(days=1)

        except ValueError:
            continue

        if start.year == current_date.year and start.month == current_date.month:
            return TemporalScope(
                start,
                current_date,
                ("shift", "shift_live"),
                True,
            )

        return TemporalScope(
            start,
            end,
            ("shift",),
            True,
        )

    return None



def resolve_temporal_scope(
    query: str,
    now: datetime | None = None,
) -> TemporalScope:
    current_date = (
        now.astimezone(BUSINESS_TIMEZONE).date()
        if now is not None and now.tzinfo is not None
        else now.date()
        if now is not None
        else datetime.now(BUSINESS_TIMEZONE).date()
    )

    normalized_query = query.lower()
    explicit_scope = _resolve_explicit_date_scope(
        query,
        current_date,
    )

    if explicit_scope is not None:
        return explicit_scope

    def historical_scope(start: date, end: date) -> TemporalScope:
        return TemporalScope(start, end, ("shift",), True)

    def mixed_scope(start: date, end: date) -> TemporalScope:
        return TemporalScope(
            start,
            end,
            ("shift", "shift_live"),
            True,
        )

    if re.search(r"\blast\s+(\d+)\s+days?\b", normalized_query):
        match = re.search(
            r"\blast\s+(\d+)\s+days?\b",
            normalized_query,
        )
        days = int(match.group(1))
        end = current_date - timedelta(days=1)
        start = end - timedelta(days=days - 1)
        return historical_scope(start, end)

    if re.search(r"\bpast\s+(\d+)\s+days?\b", normalized_query):
        match = re.search(
            r"\bpast\s+(\d+)\s+days?\b",
            normalized_query,
        )
        days = int(match.group(1))
        start = current_date - timedelta(days=days - 1)
        return mixed_scope(start, current_date)

    if re.search(r"\b(\d+)\s+days?\b", normalized_query):
        match = re.search(r"\b(\d+)\s+days?\b", normalized_query)
        days = int(match.group(1))
        start = current_date - timedelta(days=days - 1)
        return mixed_scope(start, current_date)

    if re.search(r"\byesterday\b", normalized_query):
        yesterday = current_date - timedelta(days=1)
        return historical_scope(yesterday, yesterday)

    if re.search(r"\btoday\b", normalized_query):
        return TemporalScope(
            current_date,
            current_date,
            ("shift_live",),
            True,
        )

    if re.search(r"\blast\s+week\b", normalized_query):
        start = current_date - timedelta(days=current_date.weekday() + 7)
        end = start + timedelta(days=6)
        return historical_scope(start, end)

    if re.search(r"\bthis\s+week\b", normalized_query):
        start = current_date - timedelta(days=current_date.weekday())
        return mixed_scope(start, current_date)

    if re.search(r"\blast\s+month\b", normalized_query):
        first_of_current_month = current_date.replace(day=1)
        end = first_of_current_month - timedelta(days=1)
        start = end.replace(day=1)
        return historical_scope(start, end)

    if re.search(r"\bthis\s+month\b", normalized_query):
        start = current_date.replace(day=1)
        return mixed_scope(start, current_date)

    return TemporalScope(
        None,
        None,
        ("shift_live",),
        False,
    )
