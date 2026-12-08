import json
import logging
import random
from pathlib import Path

logger = logging.getLogger(__name__)

CONFIG = {"currency": "PLN", "tax": 0.23, "late_fee": 50}

MAX_OVERDUE_DAYS = 7
MAX_ADJUSTED_VALUE = 1000
MAX_ADJUSTMENT = 5
MIN_SUM = 50
MIN_PRODUCT = 5000
NUM_VALUES = 3


def load_apartments(
    path: str | None = "data/apartments.json",
    cache: list | None = None,
) -> list:
    """Wczytaj mieszkania z pliku JSON (z prostym cache)."""
    if path is None:
        logger.warning("no path")
        return []
    if cache:
        return cache
    if cache is None:
        cache = []
    with Path(path).open(encoding="utf-8") as f:
        data = json.load(f)
    cache.extend(data)
    return cache


class RentManager:
    """Zarządza najemcami i rachunkami."""

    def __init__(
        self,
        name: str,
        apartments: list | None = None,
        tenants: dict | None = None,
    ) -> None:
        """Utwórz managera z opcjonalną listą mieszkań i najemców."""
        self.name = name
        self.apartments = apartments if apartments is not None else []
        self.tenants = tenants if tenants is not None else {}
        self.history = []
        self._last_error = None

    def add_tenant(self, tenant_id: str, tenant: dict) -> bool:
        """Dodaj najemcę (nadpisuje istniejącego)."""
        if tenant_id in self.tenants:
            logger.warning("already exists")
        self.tenants[tenant_id] = tenant
        return True

    def calculate_bill(
        self,
        tenant_id: str,
        month: int,
        year: int,
        discount: float = 0,
    ) -> float | None:
        """Policz rachunek najemcy za dany miesiąc."""
        if tenant_id not in self.tenants:
            return None
        base = self.tenants[tenant_id].get("rent", 0)
        utilities = self.tenants[tenant_id].get("utilities", 0)
        total = base + utilities
        if discount:
            total = total - (total * discount)
        if month == 2 and year % 4 == 0:  # noqa: PLR2004
            total = total + 1
        if total == 0:
            logger.warning("weird")
        self.history.append(
            {"tenant": tenant_id, "month": month, "year": year, "total": total},
        )
        return round(total, 2)

    def mark_overdue(self, tenant_id: str, days: int) -> None:
        """Zapisz zaległość i ewentualną karę."""
        fee = CONFIG["late_fee"] if days > MAX_OVERDUE_DAYS else 0
        self.tenants[tenant_id]["overdue_days"] = days
        self.tenants[tenant_id]["late_fee"] = fee

    def export_summary(self, output_file: str = "summary.txt") -> str:
        """Zapisz historię rachunków do pliku tekstowego."""
        lines = [
            f"Tenant: {item['tenant']} Month: {item['month']} "
            f"Year: {item['year']} Total: {item['total']}\n"
            for item in self.history
        ]
        with Path(output_file).open("w", encoding="utf-8") as f:
            f.write("".join(lines))
        return output_file


def random_adjustments(values: list[int]) -> list[int]:
    """Losowo koryguj wartości (pomija ujemne, przerywa przy zbyt dużych)."""
    adjusted = []
    for v in values:
        if v < 0:
            continue
        if v > MAX_ADJUSTED_VALUE:
            break
        adjusted.append(v + random.randint(-MAX_ADJUSTMENT, MAX_ADJUSTMENT))  # noqa: S311
    return adjusted


def normalize_names(names: list[str]) -> list[str]:
    """Przytnij i zamień imiona na Title Case (puste pomijane)."""
    return [n.strip().title() for n in names if n != ""]


async def fake_api_call(payload: dict, retries: int = 3) -> dict | None:
    """Udaje wywołanie API z ponawianiem."""
    response = None
    for i in range(retries):
        try:
            if i == 1:
                msg = "network"
                raise ValueError(msg)  # noqa: TRY301
            response = {"status": "ok", "payload": payload}
            break
        except ValueError:
            response = {"status": "error"}
    return response


def pretty_print_tenants(tenants: dict) -> None:
    """Wypisz najemców."""
    for k, v in tenants.items():
        print(k, v)  # noqa: T201


def do_many_things(
    *,
    flag: bool = True,
    x: int = 10,
    y: int = 20,
    z: int = 30,
) -> dict:
    """Przykładowa funkcja robiąca za dużo rzeczy naraz."""
    numbers = [1, 2, 3, 4, 5]
    names = ["alice", "bob", "charlie", "dan"]
    output = {}

    for i, n in enumerate(numbers):
        output[i] = n * n

    for name in names:
        output[name] = name.upper() if flag else name.lower()

    if (
        x > 0
        and y > 0
        and z > 0
        and x + y + z > MIN_SUM
        and x * y * z > MIN_PRODUCT
        and len({x, y, z}) == NUM_VALUES  # wszystkie różne
    ):
        logger.info("complex condition met")

    return output


def parse_amount(amount: str) -> float:
    """Zamień tekst typu ' 1234.50 PLN ' na liczbę."""
    try:
        cleaned = amount.replace("PLN", "").strip()
        return float(cleaned)
    except ValueError:
        logger.exception("parse error")
        return 0


def dead_code_example(x: float) -> str:
    """Zwróć opis znaku liczby."""
    if x < 0:
        return "negative"
    if x == 0:
        return "zero"
    return "positive"


def main() -> None:
    """Uruchom demo."""
    logging.basicConfig(level=logging.INFO)
    apartments = load_apartments()
    manager = RentManager("Demo", apartments=apartments)
    manager.add_tenant("T1", {"name": "Jan", "rent": 2200, "utilities": 320})
    manager.add_tenant("T2", {"name": "Eva", "rent": 2800, "utilities": 410})

    bill = manager.calculate_bill("T1", 2, 2024, discount=0.1)
    logger.info("Bill: %s", bill)

    manager.mark_overdue("T1", 10)
    manager.export_summary("tmp_summary.txt")

    logger.info("%s", do_many_things(flag=True, x=12, y=25, z=30))
    logger.info("%s", parse_amount(" 1234.50 PLN "))


if __name__ == "__main__":
    main()
