from decimal import Decimal

from dataflow_qa.etl import convert_fen_to_yuan


def test_fen_conversion_keeps_exact_two_decimal_places():
    assert convert_fen_to_yuan(12345) == Decimal("123.45")
    assert convert_fen_to_yuan(1) == Decimal("0.01")
    assert convert_fen_to_yuan(0) == Decimal("0.00")
