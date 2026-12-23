from store.db import connection


def list_products(category):
    with connection() as db:
        return db.execute(
            "SELECT id, name, price FROM products WHERE category = %s ORDER BY name",
            (category,),
        ).fetchall()
