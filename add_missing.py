import sys
sys.path.insert(0, 'C:\\Users\\Nout\\Desktop\\Новая папка (2)')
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

with open('C:\\Users\\Nout\\Desktop\\Новая папка (2)\\missing_info.txt', 'r', encoding='utf-8') as f:
    lines = f.readlines()

i = 0
while i < len(lines):
    if lines[i].startswith('MISSING:'):
        art = lines[i].split(':')[1].strip()
        i += 1
        data = {}
        while i < len(lines) and lines[i].strip() != '' and not lines[i].startswith('MISSING:'):
            line = lines[i].strip()
            if line.startswith('  '):
                key_val = line[2:].split(': ', 1)
                if len(key_val) == 2:
                    data[key_val[0]] = key_val[1].strip()
            i += 1
        
        name = data.get('Наименование товара', '')
        unit = data.get('Единица измерения', 'шт.')
        price = float(data.get('Цена', '0'))
        supplier = data.get('Поставщик', '')
        manufacturer = data.get('Производитель', '')
        category = data.get('Категория товара', '')
        discount = float(data.get('Действующая скидка', '0'))
        stock = int(data.get('Кол-во на складе', '0'))
        desc = data.get('Описание товара', '')
        photo = data.get('Фото', '')
        
        sup_id = get_or_create('suppliers', supplier)
        man_id = get_or_create('manufacturers', manufacturer)
        cat_id = get_or_create('categories', category)
        
        c.execute('SELECT id FROM products WHERE article=?', (art,))
        if c.fetchone():
            print(f'Skip existing: {art}')
        else:
            c.execute('INSERT INTO products (article,name,unit,price,supplier_id,manufacturer_id,category_id,discount,stock_quantity,description,photo) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                      (art,name,unit,price,sup_id,man_id,cat_id,discount,stock,desc,photo))
            print(f'Added: {art}')
    else:
        i += 1

conn.commit()
conn.close()
print('Done')
