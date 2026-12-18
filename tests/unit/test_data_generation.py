from dataflow_qa.data_generation import generate_customers, generate_orders


def test_customer_data_is_repeatable_and_synthetic():
    first = generate_customers(4, 77)
    second = generate_customers(4, 77)

    assert first == second
    assert [row["customer_id"] for row in first] == [1, 2, 3, 4]
    assert all(row["email"].endswith("@example.test") for row in first)


def test_order_data_is_repeatable_and_uses_integer_fen():
    first = generate_orders(12, 4, 77)
    second = generate_orders(12, 4, 77)

    assert first == second
    assert all(isinstance(row["amount_fen"], int) for row in first)
    assert all(1 <= row["customer_id"] <= 4 for row in first)
    assert len({row["order_no"] for row in first}) == 12
