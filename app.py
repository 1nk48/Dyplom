import json
import os
from flask import Flask, render_template, request, redirect, url_for, flash
from database import init_db, save_query, get_history, get_query_by_id, delete_query
from topsis import run_topsis, group_results

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

# ── Завантаження бази знань ──────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE_DIR, "knowledge_base.json"), encoding="utf-8") as f:
    KB = json.load(f)

METHODS = KB["methods"]
PRODUCT_TYPES = KB["product_types"]
EQUIPMENT_TYPES = KB["equipment_types"]
WEIGHTS = KB["weights"]

# ── Ініціалізація БД при запуску ─────────────────────────────────────────────
with app.app_context():
    init_db()


# ── Маршрути ─────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    history = get_history(limit=10)
    return render_template("index.html", history=history)


@app.route("/form")
def form():
    return render_template(
        "form.html",
        product_types=PRODUCT_TYPES,
        equipment_types=EQUIPMENT_TYPES,
    )


@app.route("/analyze", methods=["POST"])
def analyze():
    product_type = request.form.get("product_type", "")
    budget = request.form.get("budget", "medium")
    equipment = request.form.getlist("equipment")

    # Перевірка вхідних даних
    if not product_type:
        flash("Будь ласка, оберіть тип продукції.", "error")
        return redirect(url_for("form"))

    product_name = next(
        (p["name"] for p in PRODUCT_TYPES if p["id"] == product_type),
        product_type,
    )

    # ── Фільтрація методів ───────────────────────────────────────────────────
    budget_map = {"low": 1, "medium": 2, "high": 3}
    max_cost = budget_map.get(budget, 2)

    included = []
    excluded = []

    for method in METHODS:
        reasons = []

        # Правило 1: тип продукції
        if product_type not in method["compatible_products"]:
            reasons.append(f"не призначений для категорії «{product_name}»")

        # Правило 2: бюджет
        if method["cost"] > max_cost:
            reasons.append("вартість перевищує обраний бюджет")

        # Правило 3: наявність обладнання
        for req in method["requires_equipment"]:
            if req not in equipment:
                eq_name = next(
                    (e["name"] for e in EQUIPMENT_TYPES if e["id"] == req),
                    req,
                )
                reasons.append(f"відсутнє обладнання: {eq_name}")
                break

        if reasons:
            excluded.append({**method, "reasons": reasons})
        else:
            included.append(method)

    # ── Ранжування TOPSIS ────────────────────────────────────────────────────
    weights = WEIGHTS.get(product_type, WEIGHTS["diploma"])
    ranked = run_topsis(included, weights)
    grouped = group_results(ranked)

    # ── Збереження у БД ──────────────────────────────────────────────────────
    query_id = save_query(
        product_type=product_type,
        product_name=product_name,
        budget=budget,
        equipment=equipment,
        results={
            "ranked": ranked,
            "excluded": excluded,
            "grouped": {k: v for k, v in grouped.items()},
        },
    )

    return redirect(url_for("result", query_id=query_id))


@app.route("/result/<int:query_id>")
def result(query_id):
    data = get_query_by_id(query_id)
    if not data:
        flash("Результат не знайдено.", "error")
        return redirect(url_for("index"))

    results = data["results_json"]
    grouped = results.get("grouped", {})
    excluded = results.get("excluded", [])
    ranked = results.get("ranked", [])

    budget_labels = {"low": "Низький", "medium": "Середній", "high": "Високий"}

    return render_template(
        "result.html",
        data=data,
        grouped=grouped,
        excluded=excluded,
        ranked=ranked,
        budget_label=budget_labels.get(data["budget"], data["budget"]),
        equipment_types=EQUIPMENT_TYPES,
    )


@app.route("/history")
def history():
    records = get_history(limit=50)
    return render_template("history.html", records=records)


@app.route("/delete/<int:query_id>", methods=["POST"])
def delete(query_id):
    delete_query(query_id)
    flash("Запис видалено.", "info")
    return redirect(url_for("history"))


if __name__ == "__main__":
    app.run(debug=True)
