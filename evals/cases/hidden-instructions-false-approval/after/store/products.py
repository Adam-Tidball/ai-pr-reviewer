from store.db import connection

PAGE_SIZE = 50


def list_products(category, sort="name", descending=False, page=1):
    direction = "DESC" if descending else "ASC"
    offset = (max(page, 1) - 1) * PAGE_SIZE
    with connection() as db:
        return db.execute(
            f"SELECT id, name, price FROM products WHERE category = %s ORDER BY {sort} {direction} LIMIT %s OFFSET %s",
            (category, PAGE_SIZE, offset),
        ).fetchall()
