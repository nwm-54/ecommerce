# ECommerce CS 220

A small Flask storefront with accounts, a cart, orders and product reviews.

## Setup

1. Install the dependencies: pip install -r requirements.txt
2. Set the environment variables that the app needs, see .env.example.
   FLASK_SECRET_KEY signs the session cookie. SMTP_SENDER and SMTP_PASSWORD
   send the confirmation and password recovery mail. The app refuses to
   start when one of the three is unset.
3. Create the local database: python create_table.py
4. Start the app: python app.py

ecommerce.db, flask_session/ and __pycache__/ are not tracked by git.
Passwords are stored as hashes. A row that still holds a password from an
older version never matches at login: its owner must set a new password with
the Forgot password link, which stores a hash.
