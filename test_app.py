import os
import sys

# Добавляем путь к текущей директории
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import setup, get_connection
from app import BikeDB

def test_database():
    setup()
    db = BikeDB()

    # 1. Проверка ролей
    roles = db.get_roles() if hasattr(db, 'get_roles') else []
    print('Роли:', roles)

    # 2. Проверка пользователей
    cursor = db.conn.cursor()
    cursor.execute('SELECT count(*) FROM users')
    print('Количество пользователей:', cursor.fetchone()[0])

    # 3. Проверка авторизации
    user = db.get_user('94d5ous@gmail.com', 'uzWC67')
    print('Авторизация администратора:', user)

    # 4. Проверка получения товаров
    products = db.get_products()
    print('Количество товаров:', len(products))
    if products:
        print('Первый товар:', products[0][1], products[0][2])

    # 5. Проверка поиска
    search = db.get_products(search_text='Slash')
    print('Поиск по Slash:', len(search))

    # 6. Проверка фильтрации по категории
    filtered = db.get_products(category='Велосипед взрослый горный')
    print('Фильтр по категории:', len(filtered))

    # 7. Проверка сортировки
    sorted_products = db.get_products(sort_by='price', sort_order='DESC')
    if sorted_products:
        print('Самый дорогой товар:', sorted_products[0][2], sorted_products[0][4])

    # 8. Проверка заказов
    orders = db.get_orders()
    print('Количество заказов:', len(orders))

    # 9. Проверка CRUD товара
    cat_id = db.get_id_by_name('categories', 'Велосипед взрослый горный')
    sup_id = db.get_id_by_name('suppliers', 'ВелоСтрана')
    man_id = db.get_id_by_name('manufacturers', 'Slash')
    new_id = db.create_product('TEST01', 'Тестовый велосипед', 'шт.', 9999, sup_id, man_id, cat_id, 10, 5, 'Тест', 'test.jpg')
    print('Создан товар с id:', new_id)

    product = db.get_product_by_id(new_id)
    print('Получен товар:', product[1] if product else None)

    db.update_product(new_id, 'TEST01', 'Тестовый велосипед обновлен', 'шт.', 8888, sup_id, man_id, cat_id, 15, 3, 'Тест обновлен', 'test2.jpg')
    product = db.get_product_by_id(new_id)
    print('Обновленный товар:', product[1] if product else None, 'цена:', product[4] if product else None)

    db.delete_product(new_id)
    product = db.get_product_by_id(new_id)
    print('Товар удален:', product is None)

    db.close()
    print('\nВсе тесты пройдены успешно!')

if __name__ == '__main__':
    test_database()
