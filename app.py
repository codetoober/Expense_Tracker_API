from flask import Flask, request, jsonify
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity,
)
from sqlalchemy import func
from models import db, User, Expense
from datetime import datetime

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///expenses.db"
app.config["JWT_SECRET_KEY"] = "change-this-secret-in-production"

db.init_app(app)
jwt = JWTManager(app)

with app.app_context():
    db.create_all()


# ---------------------- AUTH ----------------------

@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify({"error": "username and password are required"}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"error": "username already exists"}), 409

    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({"message": "user created", "user": user.to_dict()}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"error": "invalid credentials"}), 401

    access_token = create_access_token(identity=str(user.id))
    return jsonify({"access_token": access_token, "user": user.to_dict()}), 200


# ---------------------- EXPENSES (CRUD) ----------------------

@app.route("/expenses", methods=["POST"])
@jwt_required()
def add_expense():
    user_id = get_jwt_identity()
    data = request.get_json()

    if not data.get("title") or data.get("amount") is None:
        return jsonify({"error": "title and amount are required"}), 400

    expense = Expense(
        title=data["title"],
        amount=float(data["amount"]),
        category=data.get("category", "other"),
        note=data.get("note", ""),
        user_id=user_id,
    )
    db.session.add(expense)
    db.session.commit()
    return jsonify(expense.to_dict()), 201


@app.route("/expenses", methods=["GET"])
@jwt_required()
def get_expenses():
    user_id = get_jwt_identity()

    # Optional filtering by category via query param: /expenses?category=food
    category = request.args.get("category")
    query = Expense.query.filter_by(user_id=user_id)
    if category:
        query = query.filter_by(category=category)

    expenses = query.order_by(Expense.created_at.desc()).all()
    return jsonify([e.to_dict() for e in expenses]), 200


@app.route("/expenses/<int:expense_id>", methods=["PUT"])
@jwt_required()
def update_expense(expense_id):
    user_id = get_jwt_identity()
    expense = Expense.query.get_or_404(expense_id)

    if str(expense.user_id) != str(user_id):
        return jsonify({"error": "not authorized to edit this expense"}), 403

    data = request.get_json()
    expense.title = data.get("title", expense.title)
    expense.amount = float(data.get("amount", expense.amount))
    expense.category = data.get("category", expense.category)
    expense.note = data.get("note", expense.note)
    db.session.commit()
    return jsonify(expense.to_dict()), 200


@app.route("/expenses/<int:expense_id>", methods=["DELETE"])
@jwt_required()
def delete_expense(expense_id):
    user_id = get_jwt_identity()
    expense = Expense.query.get_or_404(expense_id)

    if str(expense.user_id) != str(user_id):
        return jsonify({"error": "not authorized to delete this expense"}), 403

    db.session.delete(expense)
    db.session.commit()
    return jsonify({"message": "expense deleted"}), 200


# ---------------------- REPORTS (SQL aggregation) ----------------------

@app.route("/reports/category-wise", methods=["GET"])
@jwt_required()
def category_report():
    """Returns total spend per category using SQL GROUP BY + SUM."""
    user_id = get_jwt_identity()

    results = (
        db.session.query(
            Expense.category,
            func.sum(Expense.amount).label("total"),
            func.count(Expense.id).label("count"),
        )
        .filter(Expense.user_id == user_id)
        .group_by(Expense.category)
        .order_by(func.sum(Expense.amount).desc())
        .all()
    )

    report = [
        {"category": r.category, "total_spent": round(r.total, 2), "transaction_count": r.count}
        for r in results
    ]
    return jsonify(report), 200


@app.route("/reports/monthly", methods=["GET"])
@jwt_required()
def monthly_report():
    """Returns total spend grouped by year-month."""
    user_id = get_jwt_identity()

    results = (
        db.session.query(
            func.strftime("%Y-%m", Expense.created_at).label("month"),
            func.sum(Expense.amount).label("total"),
        )
        .filter(Expense.user_id == user_id)
        .group_by("month")
        .order_by("month")
        .all()
    )

    report = [{"month": r.month, "total_spent": round(r.total, 2)} for r in results]
    return jsonify(report), 200


if __name__ == "__main__":
    app.run(debug=True, port=5001)
