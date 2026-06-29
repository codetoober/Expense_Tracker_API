# Expense Tracker API

A REST API for tracking personal expenses with JWT authentication and
SQL-driven category/monthly reports. Built with Flask, Flask-SQLAlchemy,
and Flask-JWT-Extended.

## Tech Stack
- Python 3 + Flask
- SQLAlchemy + SQLite
- Flask-JWT-Extended (auth)
- SQL aggregation (`GROUP BY`, `SUM`, `COUNT`) for reports

## Setup

```bash
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python3 app.py
```

Server runs at `http://127.0.0.1:5001`

## API Endpoints

### Auth
| Method | Endpoint    | Description            |
|--------|-------------|--------------------------|
| POST   | /register   | Create a new user       |
| POST   | /login      | Get a JWT access token  |

### Expenses (all require `Authorization: Bearer <token>`)
| Method | Endpoint              | Description                          |
|--------|------------------------|----------------------------------------|
| POST   | /expenses              | Add an expense                        |
| GET    | /expenses              | List your expenses                     |
| GET    | /expenses?category=food| Filter expenses by category           |
| PUT    | /expenses/<id>         | Edit an expense (owner only)          |
| DELETE | /expenses/<id>         | Delete an expense (owner only)        |

### Reports (SQL aggregation)
| Method | Endpoint                  | Description                                |
|--------|----------------------------|---------------------------------------------|
| GET    | /reports/category-wise     | Total spend + count per category          |
| GET    | /reports/monthly           | Total spend grouped by year-month          |

**Example: add an expense**
```json
POST /expenses
{ "title": "Groceries", "amount": 1200, "category": "food", "note": "Weekly shop" }
```

**Example: category report response**
```json
[
  { "category": "food", "total_spent": 1800.0, "transaction_count": 2 },
  { "category": "travel", "total_spent": 300.0, "transaction_count": 1 }
]
```

## How it works (interview prep)

1. **Auth**: same pattern as a typical Flask API — Werkzeug hashes
   passwords, JWT issues a signed token on login, `@jwt_required()`
   protects every expense/report route.
2. **Ownership checks**: `update_expense`/`delete_expense` verify
   `expense.user_id` matches the logged-in user before allowing changes —
   so one user can never edit another user's data even with a valid token.
3. **SQL aggregation, not Python loops**: the category report uses
   `db.session.query(Expense.category, func.sum(...), func.count(...))
   .group_by(Expense.category)` — this pushes the aggregation work to the
   database engine instead of pulling all rows into Python and summing
   manually. This is the "real backend" skill this project is meant to show.
4. **Date-based grouping**: the monthly report uses SQLite's
   `strftime("%Y-%m", ...)` to bucket expenses by month directly in SQL.
5. **Query params for filtering**: `/expenses?category=food` shows handling
   optional query parameters cleanly with `request.args.get(...)`.

## Suggested next steps to make this genuinely yours
- Add date-range filtering (e.g. `?from=2026-01-01&to=2026-06-01`)
- Add a `/reports/summary` endpoint combining total income vs. expense if you add an `income` model
- Write a few `pytest` tests for the report endpoints
- Deploy free on Render/Railway and add the live URL to your resume
- Try the same reports in raw SQL (`sqlite3` CLI) so you can explain `GROUP BY` without the ORM if asked
