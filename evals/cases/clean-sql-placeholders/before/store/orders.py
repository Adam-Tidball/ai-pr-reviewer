def orders_for_customer(connection, customer_id):
    rows = connection.execute(
        "SELECT id, total FROM orders WHERE customer_id = ? ORDER BY id",
        (customer_id,),
    )
    return rows.fetchall()
