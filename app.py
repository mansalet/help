import os, sqlite3, tkinter as tk
from tkinter import ttk, messagebox, font
from PIL import Image, ImageTk
from database import DB_PATH, get_connection

BASE = os.path.dirname(os.path.abspath(__file__))
# Папка с импортируемыми ресурсами (картинками, иконками)
# Ранее использовался лишний уровень 'import/import' — изображения лежат в 'import'
IMP = os.path.join(BASE, 'import')
PIC, ICO, LOGO = [os.path.join(IMP, x) for x in ('picture.png', 'icon.ico', 'icon.png')]
HCOL, SCOL = '#483D8B', '#A9A9A9'

def try_icon(w):
    if os.path.exists(ICO):
        try: w.iconbitmap(ICO)
        except tk.TclError: pass

def try_logo(parent, size=120):
    if os.path.exists(LOGO):
        try:
            img = Image.open(LOGO).resize((size, size), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            lbl = ttk.Label(parent, image=photo)
            # Сохраняем ссылку, иначе garbage collector уничтожит PhotoImage
            lbl.img = photo
            lbl.pack(pady=10)
        except: pass

class BikeDB:
    def __init__(s): s.conn = get_connection()
    def close(s): s.conn.close()
    def _cur(s): return s.conn.cursor()
    def get_user(s, l, p):
        return s._cur().execute('SELECT u.id,u.full_name,r.name FROM users u JOIN roles r ON u.role_id=r.id WHERE u.login=? AND u.password=?', (l,p)).fetchone()
    def get_names(s, t): return [r[0] for r in s._cur().execute(f'SELECT name FROM {t} ORDER BY name')]
    def get_categories(s): return s.get_names('categories')
    # Alias для совместимости с динамическим getattr(..., 'get_xxxs')
    def get_categorys(s): return s.get_categories()
    def get_suppliers(s): return s.get_names('suppliers')
    def get_manufacturers(s): return s.get_names('manufacturers')
    def get_products(s, st=None, cat=None, sup=None, man=None, sb=None, so='ASC'):
        # Динамическая сборка SQL: условия добавляются только при заданных фильтрах
        c = s._cur()
        sql = 'SELECT p.id,p.article,p.name,p.unit,p.price,p.discount,p.stock_quantity,p.description,p.photo,c.name,s.name,m.name,(p.price*(1-p.discount/100.0)) FROM products p LEFT JOIN categories c ON p.category_id=c.id LEFT JOIN suppliers s ON p.supplier_id=s.id LEFT JOIN manufacturers m ON p.manufacturer_id=m.id WHERE 1=1'
        p = []
        if st:
            like = '%'+st+'%'
            sql += ' AND (p.name LIKE ? OR p.article LIKE ? OR p.description LIKE ? OR c.name LIKE ? OR s.name LIKE ? OR m.name LIKE ?)'
            p = [like]*6
        if cat: sql += ' AND c.name=?'; p.append(cat)
        if sup: sql += ' AND s.name=?'; p.append(sup)
        if man: sql += ' AND m.name=?'; p.append(man)
        sorts = {'article':'p.article','name':'p.name','price':'p.price','discount':'p.discount','stock_quantity':'p.stock_quantity','category':'c.name','supplier':'s.name','manufacturer':'m.name','unit':'p.unit'}
        if sb and sb in sorts:
            order = 'ASC' if so.upper()=='ASC' else 'DESC'
            sql += f' ORDER BY {sorts[sb]} {order}'
        else:
            sql += ' ORDER BY p.name ASC'
        c.execute(sql, p)
        return c.fetchall()
    def get_product_by_id(s, pid): return s._cur().execute('SELECT * FROM products WHERE id=?', (pid,)).fetchone()
    def create_product(s, *a):
        c = s._cur()
        c.execute('INSERT INTO products (article,name,unit,price,supplier_id,manufacturer_id,category_id,discount,stock_quantity,description,photo) VALUES (?,?,?,?,?,?,?,?,?,?,?)', a)
        s.conn.commit(); return c.lastrowid
    def update_product(s, pid, *a):
        s._cur().execute('UPDATE products SET article=?,name=?,unit=?,price=?,supplier_id=?,manufacturer_id=?,category_id=?,discount=?,stock_quantity=?,description=?,photo=? WHERE id=?', (*a, pid))
        s.conn.commit()
    def delete_product(s, pid): s._cur().execute('DELETE FROM products WHERE id=?', (pid,)); s.conn.commit()
    def get_orders(s):
        return s._cur().execute('SELECT o.id,o.order_number,o.order_date,o.delivery_date,o.pickup_code,o.status,pp.address,u.full_name FROM orders o LEFT JOIN pickup_points pp ON o.pickup_point_id=pp.id LEFT JOIN users u ON o.client_id=u.id ORDER BY o.order_number DESC').fetchall()
    def get_order_items(s, oid): return s._cur().execute('SELECT oi.product_article,oi.quantity,p.name FROM order_items oi LEFT JOIN products p ON oi.product_article=p.article WHERE oi.order_id=?', (oid,)).fetchall()
    def create_order(s, n, od, dd, pp, cid, pc, st, items):
        c = s._cur()
        c.execute('INSERT INTO orders (order_number,order_date,delivery_date,pickup_point_id,client_id,pickup_code,status) VALUES (?,?,?,?,?,?,?)', (n,od,dd,pp,cid,pc,st))
        oid = c.lastrowid
        for a,q in items: c.execute('INSERT INTO order_items (order_id,product_article,quantity) VALUES (?,?,?)', (oid,a,q))
        s.conn.commit(); return oid
    def update_order(s, oid, n, od, dd, pp, cid, pc, st, items):
        c = s._cur()
        c.execute('UPDATE orders SET order_number=?,order_date=?,delivery_date=?,pickup_point_id=?,client_id=?,pickup_code=?,status=? WHERE id=?', (n,od,dd,pp,cid,pc,st,oid))
        c.execute('DELETE FROM order_items WHERE order_id=?', (oid,))
        for a,q in items: c.execute('INSERT INTO order_items (order_id,product_article,quantity) VALUES (?,?,?)', (oid,a,q))
        s.conn.commit()
    def delete_order(s, oid): s._cur().execute('DELETE FROM orders WHERE id=?', (oid,)); s.conn.commit()
    def get_all_pickup_points(s): return s._cur().execute('SELECT id,address FROM pickup_points ORDER BY id').fetchall()
    def get_all_clients(s): return s._cur().execute("SELECT u.id,u.full_name FROM users u JOIN roles r ON u.role_id=r.id WHERE r.name='Авторизированный клиент' ORDER BY u.full_name").fetchall()
    def get_id_by_name(s, t, n): r = s._cur().execute(f'SELECT id FROM {t} WHERE name=?', (n,)).fetchone(); return r[0] if r else None

class LoginWindow(tk.Tk):
    def __init__(s):
        super().__init__()
        s.title('Вход в систему'); s.geometry('500x650'); s.resizable(False, False)
        try_icon(s); s.db = BikeDB(); s.protocol('WM_DELETE_WINDOW', s.on_close); s.build_ui()
    def on_close(s): s.db.close(); s.destroy()
    def build_ui(s):
        f = ttk.Frame(s, padding=20); f.pack(fill=tk.BOTH, expand=True)
        try_logo(f, 120)
        ttk.Label(f, text='ВЕЛОСИПЕДЫ', font=('Arial', 16, 'bold')).pack(pady=5)
        ttk.Label(f, text='Авторизация', font=('Arial', 12)).pack(pady=5)
        for lbl,key in (('Логин:','login'),('Пароль:','pass')):
            ttk.Label(f, text=lbl).pack(anchor=tk.W, pady=(10,0))
            e = ttk.Entry(f, width=35, show='*' if key=='pass' else '')
            e.pack(fill=tk.X, pady=2); setattr(s, f'entry_{key}', e)
        b = ttk.Frame(f); b.pack(pady=20)
        ttk.Button(b, text='Войти', command=s.do_login).pack(side=tk.LEFT, padx=5)
        ttk.Button(b, text='Гость', command=s.do_guest).pack(side=tk.LEFT, padx=5)
        s.bind('<Return>', lambda e: s.do_login())
    def do_login(s):
        l,p = s.entry_login.get().strip(), s.entry_pass.get().strip()
        if not l or not p: messagebox.showwarning('Ошибка', 'Введите логин и пароль.'); return
        u = s.db.get_user(l,p)
        if not u: messagebox.showerror('Ошибка', 'Неверный логин или пароль.'); return
        s.destroy(); MainWindow(*u)
    def do_guest(s): s.destroy(); MainWindow(None, 'Гость', 'Гость')

class ProductEditDialog(tk.Toplevel):
    def __init__(s, parent, db, product_id=None, on_save=None):
        super().__init__(parent)
        s.title('Редактирование товара' if product_id else 'Добавление товара')
        s.geometry('500x650'); s.resizable(False, False); s.db = db; s.pid = product_id; s.on_save = on_save; s.build_ui()
        if product_id: s.load_data()
    def build_ui(s):
        bf = ttk.Frame(s); bf.pack(side=tk.BOTTOM, fill=tk.X, pady=15)
        txt = 'Добавить товар' if not s.pid else 'Сохранить изменения'
        ttk.Button(bf, text=txt, command=s.save).pack(pady=5)
        ttk.Button(bf, text='Отмена', command=s.destroy).pack(pady=5)
        f = ttk.Frame(s, padding=15); f.pack(fill=tk.BOTH, expand=True)
        s.fields = {}
        for k,lbl in [('article','Артикул'),('name','Наименование'),('unit','Ед. измерения'),('price','Цена'),('discount','Действующая скидка (%)'),('stock_quantity','Кол-во на складе'),('description','Описание'),('photo','Фото (имя файла)')]:
            ttk.Label(f, text=lbl+':').pack(anchor=tk.W, pady=(8,0))
            w = tk.Text(f, height=4, width=50) if k=='description' else ttk.Entry(f, width=50)
            w.pack(fill=tk.X, pady=2); s.fields[k] = w
        for k,lbl in [('category','Категория'),('supplier','Поставщик'),('manufacturer','Производитель')]:
            ttk.Label(f, text=lbl+':').pack(anchor=tk.W, pady=(8,0))
            # Динамически вызываем get_categories / get_suppliers / get_manufacturers
            cb = ttk.Combobox(f, values=getattr(s.db, f'get_{k}s')(), state='readonly', width=47)
            cb.pack(fill=tk.X, pady=2); setattr(s, f'combo_{k}', cb)
    def load_data(s):
        r = s.db.get_product_by_id(s.pid)
        if not r: return
        _, ar, nm, u, pr, _, _, ci, di, sq, de, ph = r
        for k,v in [('article',ar),('name',nm),('unit',u),('price',pr),('discount',di),('stock_quantity',sq),('description',de),('photo',ph)]:
            w = s.fields[k]
            if k=='description': w.delete('1.0',tk.END); w.insert('1.0',v or '')
            else: w.delete(0,tk.END); w.insert(0,str(v or ''))
        # Устанавливаем значение combobox по ID из БД (r[5]=supplier_id, r[6]=manufacturer_id)
        def sc(c,t,iv):
            n = s.db._cur().execute(f'SELECT name FROM {t} WHERE id=?', (iv,)).fetchone()
            if n: c.set(n[0])
        sc(s.combo_category, 'categories', ci); sc(s.combo_supplier, 'suppliers', r[5]); sc(s.combo_manufacturer, 'manufacturers', r[6])
    def save(s):
        try:
            ar, nm = s.fields['article'].get().strip(), s.fields['name'].get().strip()
            u = s.fields['unit'].get().strip()
            pr = float(s.fields['price'].get().strip()); di = float(s.fields['discount'].get().strip()); sq = int(s.fields['stock_quantity'].get().strip())
            de = s.fields['description'].get('1.0',tk.END).strip(); ph = s.fields['photo'].get().strip()
            cat, sup, man = s.combo_category.get(), s.combo_supplier.get(), s.combo_manufacturer.get()
            if not ar or not nm: raise ValueError('Артикул и наименование обязательны.')
            if not cat or not sup or not man: raise ValueError('Выберите категорию, поставщика и производителя.')
            cids = [s.db.get_id_by_name(t, v) for t,v in [('categories',cat),('suppliers',sup),('manufacturers',man)]]
            if None in cids: raise ValueError('Справочные значения не найдены.')
            if s.pid: s.db.update_product(s.pid, ar, nm, u, pr, cids[1], cids[2], cids[0], di, sq, de, ph); messagebox.showinfo('Успех', 'Товар обновлен.')
            else: s.db.create_product(ar, nm, u, pr, cids[1], cids[2], cids[0], di, sq, de, ph); messagebox.showinfo('Успех', 'Товар добавлен.')
            if s.on_save: s.on_save(); s.destroy()
        except ValueError as e: messagebox.showerror('Ошибка', f'Некорректные данные: {e}')
        except Exception as e: messagebox.showerror('Ошибка', f'Ошибка сохранения: {e}')

class OrderEditDialog(tk.Toplevel):
    def __init__(s, parent, db, order_id=None, on_save=None):
        super().__init__(parent)
        s.title('Редактирование заказа' if order_id else 'Добавление заказа')
        s.geometry('600x500'); s.resizable(False, False); s.db = db; s.oid = order_id; s.on_save = on_save; s.items = []; s.build_ui()
        if order_id: s.load_data()
    def build_ui(s):
        bf = ttk.Frame(s); bf.pack(side=tk.BOTTOM, fill=tk.X, pady=15)
        txt = 'Добавить заказ' if not s.oid else 'Сохранить изменения'
        ttk.Button(bf, text=txt, command=s.save).pack(pady=5)
        ttk.Button(bf, text='Отмена', command=s.destroy).pack(pady=5)
        f = ttk.Frame(s, padding=15); f.pack(fill=tk.BOTH, expand=True)
        labels = [('Номер заказа:', 'entry_number', 20), ('Дата заказа:', 'entry_date', 20), ('Дата доставки:', 'entry_delivery', 20), ('Код получения:', 'entry_code', 20)]
        for i,(lbl,name,w) in enumerate(labels):
            ttk.Label(f, text=lbl).grid(row=i, column=0, sticky=tk.W, pady=5)
            e = ttk.Entry(f, width=w); e.grid(row=i, column=1, sticky=tk.W, pady=5); setattr(s, name, e)
        ttk.Label(f, text='Пункт выдачи:').grid(row=3, column=0, sticky=tk.W, pady=5)
        s.combo_point = ttk.Combobox(f, values=[f'{p[0]} - {p[1]}' for p in s.db.get_all_pickup_points()], state='readonly', width=50)
        s.combo_point.grid(row=3, column=1, sticky=tk.W, pady=5)
        ttk.Label(f, text='Клиент:').grid(row=4, column=0, sticky=tk.W, pady=5)
        s.combo_client = ttk.Combobox(f, values=[f'{c[0]} - {c[1]}' for c in s.db.get_all_clients()], state='readonly', width=50)
        s.combo_client.grid(row=4, column=1, sticky=tk.W, pady=5)
        ttk.Label(f, text='Статус:').grid(row=5, column=0, sticky=tk.W, pady=5)
        s.combo_status = ttk.Combobox(f, values=['Новый','Завершен'], state='readonly', width=20); s.combo_status.set('Новый')
        s.combo_status.grid(row=5, column=1, sticky=tk.W, pady=5)
        ttk.Label(f, text='Товары (артикул - количество):').grid(row=6, column=0, columnspan=2, sticky=tk.W, pady=(15,5))
        lf = ttk.Frame(f); lf.grid(row=7, column=0, columnspan=2, sticky='nsew')
        s.tree_items = ttk.Treeview(lf, columns=('article','quantity','name'), show='headings', height=6)
        for c,w in [('article',120),('quantity',80),('name',300)]: s.tree_items.heading(c, text=c); s.tree_items.column(c, width=w)
        s.tree_items.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb = ttk.Scrollbar(lf, orient=tk.VERTICAL, command=s.tree_items.yview); sb.pack(side=tk.RIGHT, fill=tk.Y); s.tree_items.configure(yscrollcommand=sb.set)
        b = ttk.Frame(f); b.grid(row=8, column=0, columnspan=2, pady=10)
        for txt,cmd in [('Добавить товар',s.add_item),('Удалить товар',s.remove_item)]:
            ttk.Button(b, text=txt, command=cmd).pack(side=tk.LEFT, padx=5)
        f.grid_rowconfigure(7, weight=1); f.grid_columnconfigure(1, weight=1)
    def add_item(s):
        p = tk.Toplevel(s); p.title('Добавить товар'); p.geometry('400x150'); p.resizable(False, False)
        ttk.Label(p, text='Артикул:').pack(pady=5); ea = ttk.Entry(p, width=30); ea.pack(pady=2)
        ttk.Label(p, text='Количество:').pack(pady=5); eq = ttk.Entry(p, width=30); eq.insert(0,'1'); eq.pack(pady=2)
        def confirm():
            a = ea.get().strip()
            try: q = int(eq.get().strip())
            except: q = 1
            if not a: messagebox.showwarning('Ошибка', 'Введите артикул.'); return
            x = s.db._cur().execute('SELECT name FROM products WHERE article=?', (a,)).fetchone()
            s.items.append((a,q,x[0] if x else 'Не найден')); s.tree_items.insert('',tk.END,values=(a,q,x[0] if x else 'Не найден')); p.destroy()
        ttk.Button(p, text='Добавить', command=confirm).pack(pady=10)
    def remove_item(s):
        sel = s.tree_items.selection()
        if not sel: messagebox.showwarning('Ошибка', 'Выберите товар.'); return
        i = s.tree_items.index(sel[0]); s.tree_items.delete(sel[0])
        if 0<=i<len(s.items): del s.items[i]
    def load_data(s):
        # for/else: если заказ не найден в списке, else выполняется и метод завершается
        for r in s.db.get_orders():
            if r[0]==s.oid: break
        else: return
        _, n, od, dd, pc, st, addr, cl = r
        for e,v in [('entry_number',str(n)),('entry_date',od or ''),('entry_delivery',dd or ''),('entry_code',pc or '')]:
            getattr(s,e).delete(0,tk.END); getattr(s,e).insert(0,v)
        s.combo_status.set(st or 'Новый')
        for p in s.db.get_all_pickup_points():
            if p[1]==addr: s.combo_point.set(f'{p[0]} - {p[1]}'); break
        for c in s.db.get_all_clients():
            if c[1]==cl: s.combo_client.set(f'{c[0]} - {c[1]}'); break
        s.items = []
        for art,qty,nm in s.db.get_order_items(s.oid): s.items.append((art,qty,nm or 'Не найден')); s.tree_items.insert('',tk.END,values=(art,qty,nm or 'Не найден'))
    def save(s):
        try:
            number = int(s.entry_number.get().strip())
            order_date = s.entry_date.get().strip()
            delivery_date = s.entry_delivery.get().strip()
            pickup_code = s.entry_code.get().strip()
            status = s.combo_status.get()
            point_str = s.combo_point.get()
            client_str = s.combo_client.get()
            if not point_str or not client_str: raise ValueError('Выберите пункт выдачи и клиента.')
            point_id = int(point_str.split(' - ')[0]) if ' - ' in point_str else None
            client_id = int(client_str.split(' - ')[0]) if ' - ' in client_str else None
            if point_id is None or client_id is None: raise ValueError('Некорректный пункт или клиент.')
            items = [(art,qty) for art,qty,_ in s.items]
            if not items: messagebox.showwarning('Ошибка', 'Добавьте хотя бы один товар.'); return
            if s.oid: s.db.update_order(s.oid, number, order_date, delivery_date, point_id, client_id, pickup_code, status, items); messagebox.showinfo('Успех', 'Заказ обновлен.')
            else: s.db.create_order(number, order_date, delivery_date, point_id, client_id, pickup_code, status, items); messagebox.showinfo('Успех', 'Заказ добавлен.')
            if s.on_save: s.on_save(); s.destroy()
        except Exception as e: messagebox.showerror('Ошибка', f'Ошибка сохранения: {e}')

class OrdersWindow(tk.Toplevel):
    def __init__(s, parent, db, role):
        super().__init__(parent); s.title('Заказы'); s.geometry('900x500'); s.db = db; s.role = role; s.build_ui(); s.load_orders()
    def build_ui(s):
        f = ttk.Frame(s, padding=10); f.pack(fill=tk.BOTH, expand=True)
        t = ttk.Frame(f); t.pack(fill=tk.X, pady=(0,10))
        if s.role == 'Администратор':
            for txt,cmd in [('Добавить заказ',s.add_order),('Редактировать заказ',s.edit_order),('Удалить заказ',s.delete_order)]:
                ttk.Button(t, text=txt, command=cmd).pack(side=tk.LEFT, padx=5)
        s.tree = ttk.Treeview(f, columns=('number','date','delivery','client','address','code','status'), show='headings', height=15)
        for c,w in [('number',60),('date',120),('delivery',120),('client',150),('address',200),('code',80),('status',100)]:
            s.tree.heading(c, text={'number':'Номер','date':'Дата','delivery':'Доставка','client':'Клиент','address':'Пункт','code':'Код','status':'Статус'}[c]); s.tree.column(c, width=w)
        s.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb = ttk.Scrollbar(f, orient=tk.VERTICAL, command=s.tree.yview); sb.pack(side=tk.RIGHT, fill=tk.Y); s.tree.configure(yscrollcommand=sb.set)
        s.tree.bind('<<TreeviewSelect>>', s.on_select)
        df = ttk.LabelFrame(s, text='Товары в заказе', padding=10); df.pack(fill=tk.X, padx=10, pady=(0,10))
        s.tree_items = ttk.Treeview(df, columns=('article','quantity','name'), show='headings', height=4)
        for c,w in [('article',120),('quantity',80),('name',400)]: s.tree_items.heading(c, text=c); s.tree_items.column(c, width=w)
        s.tree_items.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb2 = ttk.Scrollbar(df, orient=tk.VERTICAL, command=s.tree_items.yview); sb2.pack(side=tk.RIGHT, fill=tk.Y); s.tree_items.configure(yscrollcommand=sb2.set)
    def load_orders(s):
        for i in s.tree.get_children(): s.tree.delete(i)
        for r in s.db.get_orders(): s.tree.insert('',tk.END,values=(r[1],r[2],r[3],r[7],r[6],r[4],r[5]), tags=(str(r[0]),))
    def on_select(s, e=None):
        sel = s.tree.selection()
        if not sel: return
        oid = int(s.tree.item(sel[0], 'tags')[0])
        for i in s.tree_items.get_children(): s.tree_items.delete(i)
        for art,qty,nm in s.db.get_order_items(oid): s.tree_items.insert('',tk.END,values=(art,qty,nm or 'Не найден'))
    def add_order(s): OrderEditDialog(s, s.db, on_save=s.load_orders)
    def edit_order(s):
        sel = s.tree.selection()
        if not sel: messagebox.showwarning('Ошибка', 'Выберите заказ.'); return
        OrderEditDialog(s, s.db, order_id=int(s.tree.item(sel[0], 'tags')[0]), on_save=s.load_orders)
    def delete_order(s):
        sel = s.tree.selection()
        if not sel: messagebox.showwarning('Ошибка', 'Выберите заказ.'); return
        oid = int(s.tree.item(sel[0], 'tags')[0])
        if messagebox.askyesno('Подтверждение', 'Удалить заказ?'): s.db.delete_order(oid); s.load_orders()

class ScrollableFrame(tk.Frame):
    # Canvas + create_window позволяют прокручивать внутренний Frame любой высоты
    def __init__(s, parent, **kwargs):
        super().__init__(parent, **kwargs)
        s.canvas = tk.Canvas(s, highlightthickness=0)
        s.scrollbar = ttk.Scrollbar(s, orient='vertical', command=s.canvas.yview)
        s.frm = tk.Frame(s.canvas)
        s.frm.bind('<Configure>', lambda e: s.canvas.configure(scrollregion=s.canvas.bbox('all')))
        s.cw = s.canvas.create_window((0,0), window=s.frm, anchor='nw')
        s.canvas.configure(yscrollcommand=s.scrollbar.set)
        s.canvas.pack(side='left', fill='both', expand=True)
        s.scrollbar.pack(side='right', fill='y')
        s.canvas.bind('<Configure>', lambda e: s.canvas.itemconfig(s.cw, width=e.width))

class ProductCard(tk.Frame):
    def __init__(s, parent, pr, ph, bg='white', **kwargs):
        # Извлекаем 'command' из kwargs, т.к. tk.Frame не принимает этот параметр
        cmd = kwargs.pop('command', None)
        super().__init__(parent, bg=bg, relief=tk.FLAT, bd=1, **kwargs)
        s.pr, s.cmd, s.bg = pr, cmd, bg
        s.bind('<Button-1>', s._on_click)
        pc = tk.Frame(s, bg=bg, highlightbackground='gray', highlightthickness=1)
        pc.pack(side=tk.LEFT, padx=10, pady=10)
        cnv = tk.Canvas(pc, width=120, height=120, bg=bg, highlightthickness=0)
        cnv.pack()
        if ph: cnv.create_image(60,60, image=ph, anchor=tk.CENTER); s.photo = ph
        info = tk.Frame(s, bg=bg)
        info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        for k,fz,fg in [('category',9,'gray'),('name',11,'black')]:
            if pr.get(k): tk.Label(info, text=pr[k], font=('Arial', fz, 'bold' if k=='name' else ''), bg=bg, fg=fg, wraplength=400, justify=tk.LEFT).pack(anchor=tk.W, pady=(2,5) if k=='name' else 0)
        for k,prefix in [('description','Описание: '),('manufacturer','Производитель: '),('supplier','Поставщик: '),('unit','Ед.изм.: ')]:
            if pr.get(k): tk.Label(info, text=prefix+pr[k], font=('Arial',9), bg=bg, wraplength=400, justify=tk.LEFT).pack(anchor=tk.W)
        tk.Label(info, text=f"Кол-во: {pr.get('quantity',0)}", font=('Arial',9), bg=bg).pack(anchor=tk.W)
        pf = tk.Frame(s, bg=bg, width=150)
        pf.pack(side=tk.RIGHT, fill=tk.Y, padx=15, pady=10)
        pf.pack_propagate(0)
        d, price, fp = pr.get('discount',0), pr.get('price',0), pr.get('final_price',0)
        if d > 0:
            tk.Label(pf, text=f'{price:.2f} руб.', font=font.Font(family='Arial', size=10, overstrike=1), fg='red', bg=bg).pack(anchor=tk.E, pady=(10,0))
            tk.Label(pf, text=f'{fp:.2f} руб.', font=('Arial',14,'bold'), fg='black', bg=bg).pack(anchor=tk.E, pady=(5,0))
            tk.Label(pf, text=f'Скидка {d:.0f}%', font=('Arial',9), fg='green', bg=bg).pack(anchor=tk.E, pady=(5,0))
        else:
            tk.Label(pf, text=f'{price:.2f} руб.', font=('Arial',14,'bold'), bg=bg).pack(anchor=tk.E, pady=(20,0))
        # Рекурсивно навешиваем обработчик клика на все дочерние виджеты,
        # чтобы клик в любом месте карточки выделял товар
        for ch in s.winfo_children():
            ch.bind('<Button-1>', s._prop)
            for sc in ch.winfo_children():
                sc.bind('<Button-1>', s._prop)
                for sc2 in sc.winfo_children(): sc2.bind('<Button-1>', s._prop)
    def _prop(s, e): s._on_click(e)
    def _on_click(s, e):
        if s.cmd: s.cmd(s.pr.get('id'))
        s.configure(highlightbackground='#0078D7', highlightthickness=2)
    def select(s): s.configure(highlightbackground='#0078D7', highlightthickness=2)
    def deselect(s): s.configure(highlightbackground='gray', highlightthickness=0)

class MainWindow(tk.Tk):
    def __init__(s, uid, full_name, role):
        super().__init__()
        s.title('Система учета велосипедов'); s.geometry('1200x700')
        try_icon(s); s.db = BikeDB(); s.user_id = uid; s.full_name = full_name; s.role = role
        s.sort_by = None; s.sort_order = 'ASC'; s.images = {}; s.thumbnail_size = (120,120)
        s.placeholder_image = s._load_image(PIC)
        s.selected_product_id = None; s.cards = []
        s.protocol('WM_DELETE_WINDOW', s.on_close); s.build_ui(); s.load_products()
    def _load_image(s, path):
        try:
            if os.path.exists(path): return ImageTk.PhotoImage(Image.open(path).resize(s.thumbnail_size, Image.LANCZOS))
        except: pass
        return None
    def _load_thumbnail(s, fn):
        # Кэшируем PhotoImage по имени файла, иначе Tkinter потеряет изображение
        if not fn: return s.placeholder_image
        p = s._load_image(os.path.join(IMP, fn))
        if p: s.images[fn] = p; return p
        return s.placeholder_image
    def build_ui(s):
        top = ttk.Frame(s, padding=5); top.pack(fill=tk.X)
        if os.path.exists(LOGO):
            try: img = Image.open(LOGO).resize((40,40), Image.LANCZOS); s.logo_img = ImageTk.PhotoImage(img); ttk.Label(top, image=s.logo_img).pack(side=tk.LEFT, padx=5)
            except: pass
        ttk.Label(top, text='Система учета велосипедов', font=('Arial',14,'bold')).pack(side=tk.LEFT, padx=5)
        if s.full_name: ttk.Label(top, text=f"{s.full_name} ({s.role})", font=('Arial',10)).pack(side=tk.RIGHT, padx=10)
        ttk.Button(top, text='Выйти', command=s.logout).pack(side=tk.RIGHT, padx=5)
        if s.role in ('Менеджер','Администратор'): ttk.Button(top, text='Заказы', command=s.open_orders).pack(side=tk.RIGHT, padx=5)
        ff = ttk.LabelFrame(s, text='Фильтры и поиск', padding=10)
        if s.role in ('Менеджер','Администратор'):
            ff.pack(fill=tk.X, padx=10, pady=5)
            ttk.Label(ff, text='Поиск:').grid(row=0, column=0, sticky=tk.W)
            s.entry_search = ttk.Entry(ff, width=30); s.entry_search.grid(row=0, column=1, sticky=tk.W, padx=5)
            ttk.Button(ff, text='Найти', command=s.load_products).grid(row=0, column=2, padx=5)
            for i,(lbl,attr,vals) in enumerate([('Категория','category',s.db.get_categories()),('Производитель','manufacturer',s.db.get_manufacturers()),('Поставщик','supplier',s.db.get_suppliers())]):
                ttk.Label(ff, text=lbl+':').grid(row=0, column=3+i*2, sticky=tk.W, padx=(20,0))
                cb = ttk.Combobox(ff, values=['Все']+vals, state='readonly', width=20); cb.set('Все'); cb.grid(row=0, column=4+i*2, sticky=tk.W, padx=5); cb.bind('<<ComboboxSelected>>', lambda e: s.load_products()); setattr(s, f'combo_{attr}', cb)
            ttk.Button(ff, text='Сбросить', command=s.reset_filters).grid(row=0, column=9, padx=10)
        if s.role=='Администратор':
            af = ttk.Frame(s, padding=5); af.pack(fill=tk.X, padx=10)
            for txt,cmd in [('Добавить товар',s.add_product),('Редактировать товар',s.edit_product),('Удалить товар',s.delete_product)]:
                ttk.Button(af, text=txt, command=cmd).pack(side=tk.LEFT, padx=5)
        if s.role in ('Менеджер','Администратор'):
            sf = ttk.Frame(s, padding=5); sf.pack(fill=tk.X, padx=10)
            ttk.Label(sf, text='Сортировать:').pack(side=tk.LEFT, padx=5)
            for lbl,col in [('Артикул','article'),('Название','name'),('Цена','price'),('Скидка','discount'),('Склад','stock_quantity')]:
                ttk.Button(sf, text=lbl, command=lambda x=col: s.sort(x)).pack(side=tk.LEFT, padx=2)
        tf = ttk.Frame(s, padding=10); tf.pack(fill=tk.BOTH, expand=True)
        s.scroll_frame = ScrollableFrame(tf); s.scroll_frame.pack(fill=tk.BOTH, expand=True)
    def reset_filters(s):
        if s.role in ('Менеджер','Администратор'): s.entry_search.delete(0,tk.END); s.combo_category.set('Все'); s.combo_manufacturer.set('Все'); s.combo_supplier.set('Все'); s.load_products()
    def sort(s, col):
        if s.sort_by == col: s.sort_order = 'DESC' if s.sort_order=='ASC' else 'ASC'
        else: s.sort_by, s.sort_order = col, 'ASC'
        s.load_products()
    def _on_card_click(s, pid):
        s.selected_product_id = pid
        # Тернарный оператор: снимаем выделение со всех карточек, кроме выбранной
        for c in s.cards: c.deselect() if c.pr.get('id')!=pid else c.select()
    def load_products(s):
        for c in s.cards: c.destroy()
        s.cards = []
        st,cat,sup,man = None,None,None,None
        if s.role in ('Менеджер','Администратор'):
            st = s.entry_search.get().strip() or None; cat = s.combo_category.get(); cat = None if cat=='Все' else cat
            sup = s.combo_supplier.get(); sup = None if sup=='Все' else sup; man = s.combo_manufacturer.get(); man = None if man=='Все' else man
        for row in s.db.get_products(st, cat, sup, man, s.sort_by, s.sort_order):
            pid,article,name,unit,price,discount,qty,desc,photo,category,supplier,manufacturer,final_price = row
            bg = HCOL if discount>15 else SCOL if qty==0 else 'white'
            pr = {'id':pid,'category':category,'name':name,'description':desc,'manufacturer':manufacturer,'supplier':supplier,'unit':unit,'price':price,'discount':discount,'quantity':qty,'final_price':final_price}
            img = s._load_thumbnail(photo)
            c = ProductCard(s.scroll_frame.frm, pr, img, command=s._on_card_click, bg=bg)
            c.pack(fill=tk.X, pady=2, padx=5); s.cards.append(c)
    # Хак: messagebox.showwarning возвращает пустую строку (falsy), поэтому or False дает False
    def _admin_check(s): return s.role=='Администратор' or messagebox.showwarning('Ошибка','Недостаточно прав.') or False
    def add_product(s):
        if not s._admin_check(): return
        s.selected_product_id = None; ProductEditDialog(s, s.db, on_save=s.load_products)
    def edit_product(s):
        if not s._admin_check() or s.selected_product_id is None: messagebox.showwarning('Ошибка','Выберите товар.'); return
        ProductEditDialog(s, s.db, product_id=s.selected_product_id, on_save=s.load_products)
    def delete_product(s):
        if not s._admin_check() or s.selected_product_id is None: messagebox.showwarning('Ошибка','Выберите товар.'); return
        ar = s.db._cur().execute('SELECT article FROM products WHERE id=?',(s.selected_product_id,)).fetchone()
        if messagebox.askyesno('Подтверждение',f'Удалить товар {ar[0] if ar else ""}?'): s.db.delete_product(s.selected_product_id); s.selected_product_id=None; s.load_products()
    def open_orders(s): OrdersWindow(s, s.db, s.role)
    def on_close(s): s.db.close(); s.destroy()
    def logout(s): s.db.close(); s.destroy(); LoginWindow()

if __name__ == '__main__':
    import database
    database.setup()
    LoginWindow().mainloop()
