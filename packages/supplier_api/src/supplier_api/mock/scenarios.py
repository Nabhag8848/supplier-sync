from enum import StrEnum


class Scenario(StrEnum):
    NORMAL = "normal"
    EMPTY = "empty"
    INVALID_ROWS = "invalid_rows"
    TRANSIENT_503 = "transient_503"
    TRANSIENT_429 = "transient_429"
    MULTI_PAGE = "multi_page"


def parse_scenario(value: str | None, default: str) -> Scenario:
    raw = (value or default).strip().lower()
    try:
        return Scenario(raw)
    except ValueError:
        return Scenario.NORMAL