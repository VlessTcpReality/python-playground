import logging
from decimal import Decimal, InvalidOperation
from typing import NamedTuple

logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

AFFIRMATIVE_ANSWERS = {"да", "yes", "y", "д"}
CENTS = Decimal("0.01")


class BillSplitResult(NamedTuple):
    bill_total: Decimal
    tip_amount: Decimal
    total_with_tip: Decimal
    num_people: int
    per_person_raw: Decimal
    per_person: Decimal


def calculate_tip_amount(bill_total: Decimal, tip_percent: Decimal) -> Decimal:
    return bill_total * tip_percent / Decimal(100)


def round_up_to_step(value: Decimal, step: Decimal = Decimal("1")) -> Decimal:
    if step <= 0:
        raise ValueError("Шаг округления должен быть больше нуля")
    remainder = value % step
    if remainder == 0:
        return value
    return value + (step - remainder)


def split_bill(
    bill_total: Decimal,
    num_people: int,
    tip_percent: Decimal = Decimal("0"),
    round_up: bool = True,
    round_step: Decimal = Decimal("1"),
) -> BillSplitResult:
    if bill_total <= 0:
        raise ValueError("Сумма счёта должна быть больше нуля")
    if num_people <= 0:
        raise ValueError("Количество человек должно быть больше нуля")
    if tip_percent < 0:
        raise ValueError("Процент чаевых не может быть отрицательным")

    tip_amount = calculate_tip_amount(bill_total, tip_percent)
    total_with_tip = bill_total + tip_amount

    logger.info("Расчёт: счёт=%s, чаевые=%s, итого=%s", bill_total, tip_amount, total_with_tip)

    per_person_raw = (total_with_tip / num_people).quantize(CENTS)
    per_person = round_up_to_step(per_person_raw, round_step) if round_up else per_person_raw

    return BillSplitResult(
        bill_total=bill_total.quantize(CENTS),
        tip_amount=tip_amount.quantize(CENTS),
        total_with_tip=total_with_tip.quantize(CENTS),
        num_people=num_people,
        per_person_raw=per_person_raw,
        per_person=per_person.quantize(CENTS),
    )


def format_result(result: BillSplitResult) -> str:
    lines = [
        f"Счёт: {result.bill_total} руб.",
        f"Чаевые: {result.tip_amount} руб.",
        f"Итого с чаевыми: {result.total_with_tip} руб.",
        f"Количество человек: {result.num_people}",
        f"К оплате с каждого без округления: {result.per_person_raw} руб.",
        f"К оплате с каждого с округлением: {result.per_person} руб.",
    ]
    return "\n".join(lines)


def parse_decimal_input(raw_value: str) -> Decimal:
    return Decimal(raw_value.strip().replace(",", "."))


def run_interactive() -> None:
    print("Калькулятор разделения счёта")
    try:
        bill_total = parse_decimal_input(input("Введите сумму счёта: "))
        num_people = int(input("Введите количество человек: ").strip())
        tip_percent = parse_decimal_input(input("Введите процент чаевых, 0 если без чаевых: "))
        round_choice = input("Округлять сумму на человека в большую сторону? да/нет: ").strip().lower()
        round_up = round_choice in AFFIRMATIVE_ANSWERS
        result = split_bill(bill_total, num_people, tip_percent, round_up)
    except (InvalidOperation, ValueError) as error:
        logger.error("Ошибка ввода данных: %s", error)
        print(f"Ошибка: некорректные данные. {error}")
        return

    print()
    print(format_result(result))


if __name__ == "__main__":
    run_interactive()
