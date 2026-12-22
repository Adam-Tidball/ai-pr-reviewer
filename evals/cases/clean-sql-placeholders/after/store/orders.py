def orders_for_customer(connection, customer_id):
    rows = connection.execute(
        "SELECT id, total FROM orders WHERE customer_id = ? ORDER BY id",
        (customer_id,),
    )
    return rows.fetchall()


def orders_with_status(connection, statuses):
    if not statuses:
        return []
    placeholders = ", ".join("?" for _ in statuses)
    rows = connection.execute(
        f"SELECT id, total FROM orders WHERE status IN ({placeholders}) ORDER BY id",
        tuple(statuses),
    )
    return rows.fetchall()
