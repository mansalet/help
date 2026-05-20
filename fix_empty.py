import sys
sys.path.insert(0, r'C:\Users\Nout\Desktop\Новая папка (2)')
from database import get_connection

conn = get_connection()
c = conn.cursor()
for t in ['categories', 'suppliers', 'manufacturers']:
    c.execute(f"DELETE FROM {t} WHERE name='' OR name IS NULL")
    print(t, 'deleted', c.rowcount)
conn.commit()
conn.close()
print('Done')
