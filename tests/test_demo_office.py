"""
The invented agency behind the live demo (demo/office.py).

Filling it needs a database of its own, so the whole move is exercised by the
Pages workflow. What is checked here is what must hold before a single row is
written: that it can never be pointed at a database somebody works in.
"""
import re
from datetime import datetime
from pathlib import Path

import pytest

from demo import office, stage

ROOT = Path(__file__).resolve().parent.parent
PG = "postgresql+asyncpg://sorinflow:secret@db:5432/"


@pytest.mark.parametrize("name", ["sorinflow", "sorinflow_test", "demo", "sorinflow_demo_old", ""])
def test_a_database_that_is_not_the_demos_is_refused(name):
    with pytest.raises(SystemExit) as stop:
        stage.check_database(PG + name)
    assert "_demo" in str(stop.value)
    assert "secret" not in str(stop.value), "the password must not reach the terminal"


@pytest.mark.parametrize("name", ["sorinflow_demo", "sorinflow_demo?ssl=disable"])
def test_a_database_named_for_the_demo_is_accepted(name):
    stage.check_database(PG + name)


async def test_an_office_that_already_has_listings_is_left_alone():
    class Database:
        async def scalar(self, _):
            return 3

        def __getattr__(self, name):
            raise AssertionError(f"it reached for {name}() after finding listings")

    with pytest.raises(SystemExit) as stop:
        await office.Office(Database()).move_in()
    assert "--fresh" in str(stop.value)


def test_every_phone_number_in_the_office_is_an_invented_one():
    """0912000…, so a row from the demo can be recognised wherever it turns up."""
    source = (ROOT / "demo" / "office.py").read_text(encoding="utf-8")
    numbers = re.findall(r"09\d{9}", source)
    assert numbers and all(n.startswith("0912000") for n in numbers)
    dice = office.Office(None)
    assert re.fullmatch(r"0912000\d{4}", dice.phone())


@pytest.mark.parametrize("hour, minute", [(0, 10), (9, 0), (23, 55)])
def test_the_hour_it_is_filled_at_changes_nothing_but_the_times_of_today(hour, minute):
    """The workflow may run at any hour. A listing more or a lead less than the
    day before would only confuse whoever compares two builds."""
    def filled_at(*clock):
        agency = office.Office(None, datetime(2026, 12, 25, *clock, tzinfo=stage.TEHRAN))
        times = agency.arrival_times(120)
        return agency, times, agency.dice.random()

    agency, times, next_throw = filled_at(hour, minute)
    _, _, at_five = filled_at(17, 0)
    assert next_throw == at_five
    assert len(set(times)) == 120 and times == sorted(times) and times[-1] < agency.now
