# General Business Management Software

This is a Flask-based starter project for a multi-business ERP-style application.

## Features included
- Flask application factory setup
- SQLAlchemy models for businesses, users, roles, permissions, products, inventory, sales, purchases, customers, suppliers, expenses, and payments
- Login and registration blueprint skeleton
- Dashboard and landing pages
- Multi-business architecture foundation

## Setup

1. Open a terminal in the project folder.
2. Activate the virtual environment:
   - Windows: `.venv\Scripts\activate`
3. Install requirements if needed:
   - `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and update values if needed.
5. Run the app:
   - `python run.py`

## Notes
- Git initialization is intentionally not performed in this starter.
- PostgreSQL is not configured yet; SQLite is used by default for development.
- This is the project foundation for the roadmap described in the business management software guide.
