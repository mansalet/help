import sqlite3
import os
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bikes.db')
IMPORT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'import', 'import')


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript('''
    -- В SQLite внешние ключи по умолчанию отключены; включаем их принудительно
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS roles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        login TEXT NOT NULL UNIQUE,
        password TEXT NOT NULL,
        role_id INTEGER NOT NULL,
        FOREIGN KEY (role_id) REFERENCES roles(id)
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS suppliers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS manufacturers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        article TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        unit TEXT NOT NULL,
        price REAL NOT NULL,
        supplier_id INTEGER,
        manufacturer_id INTEGER,
        category_id INTEGER,
        discount REAL DEFAULT 0,
        stock_quantity INTEGER DEFAULT 0,
        description TEXT,
        photo TEXT,
        FOREIGN KEY (supplier_id) REFERENCES suppliers(id),
        FOREIGN KEY (manufacturer_id) REFERENCES manufacturers(id),
        FOREIGN KEY (category_id) REFERENCES categories(id)
    );

    CREATE TABLE IF NOT EXISTS pickup_points (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        address TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_number INTEGER NOT NULL UNIQUE,
        order_date TEXT,
        delivery_date TEXT,
        pickup_point_id INTEGER,
        client_id INTEGER,
        pickup_code TEXT,
        status TEXT,
        FOREIGN KEY (pickup_point_id) REFERENCES pickup_points(id),
        FOREIGN KEY (client_id) REFERENCES users(id)
    );

    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_article TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
    );
    ''')

    conn.commit()
    conn.close()


def import_roles(cursor):
    roles = ['Администратор', 'Менеджер', 'Авторизированный клиент']
    for role in roles:
        # INSERT OR IGNORE пропускает дубликаты по UNIQUE constraint
        cursor.execute('INSERT OR IGNORE INTO roles (name) VALUES (?)', (role,))


def import_users(cursor):
    path = os.path.join(IMPORT_DIR, 'user_import.xlsx')
    if not os.path.exists(path):
        return
    df = pd.read_excel(path)
    for _, row in df.iterrows():
        role_name = str(row.get('Роль сотрудника', '')).strip()
        full_name = str(row.get('ФИО', '')).strip()
        login = str(row.get('Логин', '')).strip()
        password = str(row.get('Пароль', '')).strip()
        if not role_name or not full_name or not login or not password:
            continue
        cursor.execute('SELECT id FROM roles WHERE name = ?', (role_name,))
        role_row = cursor.fetchone()
        if role_row is None:
            continue
        role_id = role_row[0]
        cursor.execute(
            'INSERT OR IGNORE INTO users (full_name, login, password, role_id) VALUES (?, ?, ?, ?)',
            (full_name, login, password, role_id)
        )


def import_categories_suppliers_manufacturers(cursor, df):
    # Используем множества, чтобы избежать дубликатов перед массовой вставкой
    categories = set()
    suppliers = set()
    manufacturers = set()
    for _, row in df.iterrows():
        cat = str(row.get('Категория товара', '')).strip()
        sup = str(row.get('Поставщик', '')).strip()
        man = str(row.get('Производитель', '')).strip()
        if cat:
            categories.add(cat)
        if sup:
            suppliers.add(sup)
        if man:
            manufacturers.add(man)
    for name in sorted(categories):
        cursor.execute('INSERT OR IGNORE INTO categories (name) VALUES (?)', (name,))
    for name in sorted(suppliers):
        cursor.execute('INSERT OR IGNORE INTO suppliers (name) VALUES (?)', (name,))
    for name in sorted(manufacturers):
        cursor.execute('INSERT OR IGNORE INTO manufacturers (name) VALUES (?)', (name,))


def import_products(cursor, df):
    for _, row in df.iterrows():
        article = str(row.get('Артикул', '')).strip()
        name = str(row.get('Наименование товара', '')).strip()
        unit = str(row.get('Единица измерения', '')).strip()
        price = float(row.get('Цена', 0))
        supplier = str(row.get('Поставщик', '')).strip()
        manufacturer = str(row.get('Производитель', '')).strip()
        category = str(row.get('Категория товара', '')).strip()
        discount = float(row.get('Действующая скидка', 0))
        stock = int(row.get('Кол-во на складе', 0))
        description = str(row.get('Описание товара', '')).strip()
        photo = str(row.get('Фото', '')).strip()

        # Получаем ID справочников по названию; тернарный оператор защищает от None
        cursor.execute('SELECT id FROM suppliers WHERE name = ?', (supplier,))
        sup_id = cursor.fetchone()
        sup_id = sup_id[0] if sup_id else None

        cursor.execute('SELECT id FROM manufacturers WHERE name = ?', (manufacturer,))
        man_id = cursor.fetchone()
        man_id = man_id[0] if man_id else None

        cursor.execute('SELECT id FROM categories WHERE name = ?', (category,))
        cat_id = cursor.fetchone()
        cat_id = cat_id[0] if cat_id else None

        # INSERT OR REPLACE обновляет существующий товар по UNIQUE полю article
        cursor.execute(
            '''INSERT OR REPLACE INTO products
               (article, name, unit, price, supplier_id, manufacturer_id, category_id, discount, stock_quantity, description, photo)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (article, name, unit, price, sup_id, man_id, cat_id, discount, stock, description, photo)
        )


def import_pickup_points(cursor):
    path = os.path.join(IMPORT_DIR, 'Пункты выдачи_import.xlsx')
    if not os.path.exists(path):
        return
    df = pd.read_excel(path, header=None)
    for _, row in df.iterrows():
        address = str(row.iloc[0]).strip()
        if address:
            cursor.execute('INSERT OR IGNORE INTO pickup_points (address) VALUES (?)', (address,))


def import_orders(cursor):
    path = os.path.join(IMPORT_DIR, 'Заказ_import.xlsx')
    if not os.path.exists(path):
        return
    df = pd.read_excel(path)

    for _, row in df.iterrows():
        order_number = int(row.get('Номер заказа', 0))
        order_date = str(row.get('Дата заказа', '')).strip()
        delivery_date = str(row.get('Дата доставки', '')).strip()
        pickup_address = str(row.get('Адрес пункта выдачи', '')).strip()
        client_name = str(row.get('ФИО авторизированного клиента', '')).strip()
        pickup_code = str(row.get('Код для получения', '')).strip()
        status = str(row.get('Статус заказа', '')).strip()

        # В исходном файле адрес пункта задан числом (ID/номер строки), а не текстом
        pickup_point_id = None
        if pickup_address.isdigit():
            cursor.execute('SELECT id FROM pickup_points WHERE id = ?', (int(pickup_address),))
            res = cursor.fetchone()
            if res:
                pickup_point_id = res[0]

        # Получаем ID клиента по ФИО
        client_id = None
        cursor.execute('SELECT id FROM users WHERE full_name = ?', (client_name,))
        res = cursor.fetchone()
        if res:
            client_id = res[0]

        cursor.execute(
            '''INSERT OR REPLACE INTO orders
               (order_number, order_date, delivery_date, pickup_point_id, client_id, pickup_code, status)
               VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (order_number, order_date, delivery_date, pickup_point_id, client_id, pickup_code, status)
        )
        order_id = cursor.lastrowid

        # Парсим пары "артикул,количество" через запятую; обрабатываем шагом 2
        articles_raw = str(row.get('Артикул заказа', '')).strip()
        parts = [p.strip() for p in articles_raw.split(',')]
        i = 0
        while i < len(parts):
            article = parts[i]
            if i + 1 < len(parts):
                qty_str = parts[i + 1]
                try:
                    qty = int(qty_str)
                except ValueError:
                    qty = 1
                cursor.execute(
                    'INSERT INTO order_items (order_id, product_article, quantity) VALUES (?, ?, ?)',
                    (order_id, article, qty)
                )
                i += 2
            else:
                i += 1


def fill_database():
    conn = get_connection()
    cursor = conn.cursor()

    import_roles(cursor)
    import_users(cursor)

    tovar_path = os.path.join(IMPORT_DIR, 'Tovar.xlsx')
    if os.path.exists(tovar_path):
        df = pd.read_excel(tovar_path)
        import_categories_suppliers_manufacturers(cursor, df)
        import_products(cursor, df)

    import_pickup_points(cursor)
    import_orders(cursor)

    conn.commit()
    conn.close()


def setup():
    if not os.path.exists(DB_PATH):
        init_db()
        fill_database()
    else:
        init_db()


if __name__ == '__main__':
    setup()
    print('База данных создана и заполнена.')
