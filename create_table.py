#Create the local SQLite database and seed the product catalog.
#Run this script once from the repository root:
#
#    python create_table.py
#
#ecommerce.db is not tracked by git, so a new checkout must run this script.
#The script keeps an existing database: it only creates missing tables and
#adds missing catalog rows.
import sqlite3

conn = sqlite3.connect('ecommerce.db')
c = conn.cursor()

c.execute('CREATE TABLE IF NOT EXISTS accounts(email VARCHAR PRIMARY KEY, password VARCHAR NOT NULL, orders VARCHAR)')
c.execute('CREATE TABLE IF NOT EXISTS items(id int PRIMARY KEY, name VARCHAR NOT NULL, description VARCHAR, ref VARCHAR, price VARCHAR NOT NULL, day_to_arrive INTEGER NOT NULL)')
c.execute('CREATE TABLE IF NOT EXISTS ratings_reviews(id int PRIMARY KEY, product_id int NOT NULL, account_email VARCHAR NOT NULL, rating INTEGER NOT NULL, review VARCHAR NOT NULL)')

items = [
    (1, 'Cap', 'A baseball cap', 'static/img/products/hat.jpg', '15', 3),
    (2, 'Hoodies', 'A black hooldies', 'static/img/products/hoodies.jpg', '35', 4),
    (3, 'T-shirt', 'A white shirt', 'static/img/products/tshirt.jpg', '20', 5),
    (4, 'Shoes', 'A pair of shoes', 'static/img/products/shoes.jpg', '70', 6),
]
for item in items:
    c.execute('INSERT OR IGNORE INTO items (id,name,description,ref,price,day_to_arrive) VALUES(?,?,?,?,?,?)', item)

conn.commit()
conn.close()
print('ecommerce.db is ready')
