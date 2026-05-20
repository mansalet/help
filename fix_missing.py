# -*- coding: utf-8 -*-
import sys
sys.path.insert(0, r'C:\Users\Nout\Desktop\Новая папка (2)')
from database import get_connection

conn = get_connection()
c = conn.cursor()

def get_or_create(table, name):
    c.execute(f'SELECT id FROM {table} WHERE name=?', (name,))
    r = c.fetchone()
    if r: return r[0]
    c.execute(f'INSERT INTO {table} (name) VALUES (?)', (name,))
    conn.commit()
    return c.lastrowid

c.execute('SELECT id, article FROM products WHERE article IN (?,?)', ('S432T5', 'H542F5'))
existing = {r[1]: r[0] for r in c.fetchall()}

updates = [
    ('S432T5', 'Велосипед Skill Bike 3051, городской, 21 скорость, сталь, 29" колеса, черно-красный', 'шт.', 16442, 'Скилс', 'Skill bike', 'Велосипед городской взрослый', 15, 15, 'SKILL BIKE модель 3051 - горный велосипед на спицах, обеспечивающий уверенную и комфортную езду как по городским улицам, так и по горной местности.', '4.jpg'),
    ('H542F5', 'Велосипед MILANO M300, горный, для взрослых, 26", 7 скоростей', 'шт.', 13509, 'ПерспективаГрупп', 'NEXT', 'Велосипед взрослый горный', 4, 5, 'Горный велосипед MILANO M300 с диаметром колес 26 дюйма подойдет для подростков и взрослых, без усилий позволит преодолевать любые непроходимые каменистые поверхности и зоны бездорожья.', '7.jpg'),
]

for art, name, unit, price, supplier, manufacturer, category, discount, stock, desc, photo in updates:
    sup_id = get_or_create('suppliers', supplier)
    man_id = get_or_create('manufacturers', manufacturer)
    cat_id = get_or_create('categories', category)
    if art in existing:
        pid = existing[art]
        c.execute('UPDATE products SET name=?, unit=?, price=?, supplier_id=?, manufacturer_id=?, category_id=?, discount=?, stock_quantity=?, description=?, photo=? WHERE id=?',
                  (name, unit, price, sup_id, man_id, cat_id, discount, stock, desc, photo, pid))
        print(f'Updated: {art}')
    else:
        c.execute('INSERT INTO products (article,name,unit,price,supplier_id,manufacturer_id,category_id,discount,stock_quantity,description,photo) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                  (art, name, unit, price, sup_id, man_id, cat_id, discount, stock, desc, photo))
        print(f'Added: {art}')

conn.commit()
conn.close()
print('Done')
