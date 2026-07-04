import csv
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


class Category(Enum):
    FOOD = "еда"
    TRANSPORT = "транспорт"
    HOUSING = "жильё"
    ENTERTAINMENT = "развлечения"
    HEALTH = "здоровье"
    OTHER = "другое"

    @classmethod
    def from_string(cls, value: str) -> "Category":
        value_lower = value.strip().lower()
        for category in cls:
            if category.value == value_lower:
                return category
        return cls.OTHER


@dataclass(frozen=True)
class Expense:
    amount: Decimal
    category: Category
    expense_date: date
    note: str = ""


class Account:
    def __init__(self, owner_name: str, currency: str = "RUB"):
        self._owner_name = owner_name
        self._currency = currency
        self._expenses: List[Expense] = []

    @property
    def owner_name(self) -> str:
        return self._owner_name

    @property
    def currency(self) -> str:
        return self._currency

    def add_expense(self, expense: Expense) -> None:
        self._expenses.append(expense)

    def get_expenses(self) -> List[Expense]:
        return list(self._expenses)

    def total_spent(self) -> Decimal:
        return sum((expense.amount for expense in self._expenses), Decimal("0"))


class BudgetAnalyzer(Account):
    def __init__(self, owner_name: str, currency: str = "RUB", limits: Optional[Dict[Category, Decimal]] = None):
        super().__init__(owner_name, currency)
        self._limits: Dict[Category, Decimal] = limits or {}

    def set_limit(self, category: Category, limit: Decimal) -> None:
        self._limits[category] = limit

    def spent_by_category(self) -> Dict[Category, Decimal]:
        totals: Dict[Category, Decimal] = defaultdict(Decimal)
        for expense in self.get_expenses():
            totals[expense.category] += expense.amount
        return dict(totals)

    def check_limits(self) -> List[str]:
        warnings = []
        totals = self.spent_by_category()
        for category, spent in totals.items():
            limit = self._limits.get(category)
            if limit is not None and spent > limit:
                warnings.append(
                    f"Превышен лимит по категории {category.value}: "
                    f"потрачено {spent:.2f} {self.currency}, лимит {limit:.2f} {self.currency}"
                )
        return warnings

    def summary(self) -> str:
        lines = [f"Отчёт по расходам: {self.owner_name}"]
        totals = self.spent_by_category()
        if not totals:
            lines.append("Расходов пока нет.")
            return "\n".join(lines)

        for category, spent in sorted(totals.items(), key=lambda item: item[0].value):
            lines.append(f"{category.value}: {spent:.2f} {self.currency}")

        lines.append(f"Итого потрачено: {self.total_spent():.2f} {self.currency}")

        warnings = self.check_limits()
        if warnings:
            lines.append("")
            lines.append("Предупреждения:")
            lines.extend(warnings)

        return "\n".join(lines)


def load_expenses_from_csv(path: Path) -> List[Expense]:
    expenses: List[Expense] = []
    try:
        with path.open("r", encoding="utf-8") as csv_file:
            reader = csv.DictReader(csv_file)
            for row_number, row in enumerate(reader, start=2):
                try:
                    expense = Expense(
                        amount=Decimal(row["amount"]),
                        category=Category.from_string(row["category"]),
                        expense_date=date.fromisoformat(row["date"]),
                        note=row.get("note", ""),
                    )
                except (InvalidOperation, ValueError, KeyError) as error:
                    logger.error("Пропущена строка %s в файле %s: %s", row_number, path, error)
                    continue
                expenses.append(expense)
    except FileNotFoundError:
        logger.error("Файл не найден: %s", path)
        raise
    except PermissionError:
        logger.error("Нет прав на чтение файла: %s", path)
        raise
    return expenses


def run_from_csv(path: Path, owner_name: str = "Пользователь") -> str:
    analyzer = BudgetAnalyzer(owner_name)
    for expense in load_expenses_from_csv(path):
        analyzer.add_expense(expense)
    return analyzer.summary()


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Использование: python expense_tracker.py путь_к_файлу.csv")
    else:
        csv_path = Path(sys.argv[1])
        try:
            print(run_from_csv(csv_path, owner_name="Пользователь"))
        except FileNotFoundError:
            print(f"Ошибка: файл не найден — {csv_path}")
        except PermissionError:
            print(f"Ошибка: нет прав на чтение файла — {csv_path}")
