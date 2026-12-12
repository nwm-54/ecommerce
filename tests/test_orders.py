import os
import sqlite3
import tempfile
import unittest

import database as db


class OrderHistoryTests(unittest.TestCase):
    def setUp(self):
        self.previous_directory = os.getcwd()
        self.temporary_directory = tempfile.TemporaryDirectory()
        os.chdir(self.temporary_directory.name)
        connection = sqlite3.connect('ecommerce.db')
        connection.execute(
            'CREATE TABLE accounts(email VARCHAR PRIMARY KEY, password VARCHAR NOT NULL, orders VARCHAR)'
        )
        connection.commit()
        connection.close()
        db.add_account('customer@example.com', 'password')

    def tearDown(self):
        os.chdir(self.previous_directory)
        self.temporary_directory.cleanup()

    def stored_orders(self):
        connection = sqlite3.connect('ecommerce.db')
        orders = connection.execute(
            'SELECT orders FROM accounts WHERE email = ?',
            ('customer@example.com',),
        ).fetchone()[0]
        connection.close()
        return orders

    @staticmethod
    def item(order_number):
        return {
            'order_number': order_number,
            'id': 1,
            'count': 2,
            'ordered_date': '04/21/2021',
            'arrived_date': '04/24/2021',
            'total': '$30.00',
        }

    def test_adds_first_order_to_empty_history(self):
        db.add_orders_to_accounts([self.item('FIRST1')], 'customer@example.com')

        self.assertEqual(
            self.stored_orders(),
            'FIRST1,1,2,04/21/2021,04/24/2021,$30.00 ',
        )

    def test_appends_order_to_existing_history(self):
        existing_order = 'EXISTING,1,1,04/21/2021,04/24/2021,$15.00 '
        connection = sqlite3.connect('ecommerce.db')
        connection.execute(
            'UPDATE accounts SET orders = ? WHERE email = ?',
            (existing_order, 'customer@example.com'),
        )
        connection.commit()
        connection.close()

        db.add_orders_to_accounts([self.item('SECOND')], 'customer@example.com')

        self.assertEqual(
            self.stored_orders(),
            existing_order + 'SECOND,1,2,04/21/2021,04/24/2021,$30.00 ',
        )


if __name__ == '__main__':
    unittest.main()
