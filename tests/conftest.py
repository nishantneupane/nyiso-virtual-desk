import pandas as pd
import pytest

from pjm_desk.config import load_settings
from pjm_desk.store import Store

TZ = "America/New_York"


@pytest.fixture
def settings():
    return load_settings()


@pytest.fixture
def store():
    s = Store(":memory:")
    yield s
    s.close()


def et(text: str) -> pd.Timestamp:
    return pd.Timestamp(text).tz_localize(TZ)
