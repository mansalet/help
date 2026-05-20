import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bikes.db')
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print('Tables:', [r[0] for r in cursor.fetchall()])

cursor.execute('SELECT count(*) FROM products')
print('Products:', cursor.fetchone()[0])

cursor.execute('SELECT count(*) FROM users')
print('Users:', cursor.fetchone()[0])

cursor.execute('SELECT count(*) FROM orders')
print('Orders:', cursor.fetchone()[0])

cursor.execute('SELECT count(*) FROM pickup_points')
print('Pickup points:', cursor.fetchone()[0])

cursor.execute('SELECT article, name, discount, stock_quantity FROM products LIMIT 3')
for row in cursor.fetchall():
    print(row)

conn.close()
