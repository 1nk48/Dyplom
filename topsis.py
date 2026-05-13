import math


def run_topsis(methods, weights):
    """
    Виконує ранжування методів захисту за алгоритмом TOPSIS.

    methods  — список словників з полями:
               id, name, group, group_name, protection_level,
               cost, verification_ease, tech_complexity, description
    weights  — словник з вагами критеріїв для обраного типу продукції

    Повертає список методів, відсортованих за спаданням коефіцієнта CC.
    """

    if not methods:
        return []

    criteria = ["protection_level", "cost", "verification_ease", "tech_complexity"]
    # True  = максимізація (більше — краще)
    # False = мінімізація (менше — краще)
    maximize = {
        "protection_level": True,
        "cost": False,
        "verification_ease": True,
        "tech_complexity": False,
    }

    # ── Крок 1: будуємо матрицю рішень ──────────────────────────────────────
    matrix = []
    for m in methods:
        row = [float(m[c]) for c in criteria]
        matrix.append(row)

    n = len(criteria)
    m_count = len(methods)

    # ── Крок 2: нормалізація (векторна) ─────────────────────────────────────
    col_norms = []
    for j in range(n):
        total = math.sqrt(sum(matrix[i][j] ** 2 for i in range(m_count)))
        col_norms.append(total if total != 0 else 1)

    normalized = [
        [matrix[i][j] / col_norms[j] for j in range(n)]
        for i in range(m_count)
    ]

    # ── Крок 3: зважена нормалізована матриця ────────────────────────────────
    w = [weights.get(c, 0.25) for c in criteria]
    weighted = [
        [normalized[i][j] * w[j] for j in range(n)]
        for i in range(m_count)
    ]

    # ── Крок 4: ідеальне A+ та антиідеальне A- рішення ──────────────────────
    ideal_best = []
    ideal_worst = []
    for j in range(n):
        col_vals = [weighted[i][j] for i in range(m_count)]
        if maximize[criteria[j]]:
            ideal_best.append(max(col_vals))
            ideal_worst.append(min(col_vals))
        else:
            ideal_best.append(min(col_vals))
            ideal_worst.append(max(col_vals))

    # ── Крок 5: евклідові відстані від A+ та A- ──────────────────────────────
    d_best = []
    d_worst = []
    for i in range(m_count):
        db = math.sqrt(sum((weighted[i][j] - ideal_best[j]) ** 2 for j in range(n)))
        dw = math.sqrt(sum((weighted[i][j] - ideal_worst[j]) ** 2 for j in range(n)))
        d_best.append(db)
        d_worst.append(dw)

    # ── Крок 6: коефіцієнт відносної близькості CC ───────────────────────────
    results = []
    for i, method in enumerate(methods):
        denominator = d_best[i] + d_worst[i]
        cc = d_worst[i] / denominator if denominator != 0 else 0
        results.append({
            **method,
            "cc": round(cc, 4),
            "d_best": round(d_best[i], 4),
            "d_worst": round(d_worst[i], 4),
        })

    # ── Крок 7: сортування за спаданням CC ───────────────────────────────────
    results.sort(key=lambda x: x["cc"], reverse=True)
    return results


def group_results(ranked_methods):
    """
    Розбиває відсортований список на три групи:
    поліграфічні, фізико-хімічні, цифрові.
    Всередині кожної групи порядок збережено.
    """
    groups = {
        "polygraphy":     {"name": "Поліграфічні методи",     "methods": []},
        "physicochemical":{"name": "Фізико-хімічні методи",   "methods": []},
        "digital":        {"name": "Цифрові методи",           "methods": []},
    }
    for m in ranked_methods:
        g = m.get("group")
        if g in groups:
            groups[g]["methods"].append(m)
    return groups
