from . import regret
from .dynamics import dynamic
from .payment_matrix import costs
from .robustness import scores, smaa
from .safety_stock import HORIZON, reserve
from .scenarios import MASS
from .validation import validate
from .weights import additional, weights


def solve(
    q,
    orders,
    history,
    stock=20,
    hold=40,
    short=160,
    alpha=0.8,
    w=0.5,
    n=1000,
    scheme="combined",
    ratio=1,
    criteria=None,
    influences=(2, 1),
) -> dict:
    """Сравнение партий в штуках при ставках в рублях за единицу."""
    validate(q, orders, history, stock, hold, short, alpha, w, n)
    matrix = costs(q, orders, stock, hold, short)
    gaps = regret.gaps(matrix)
    risk, expected = scores(matrix, gaps, MASS, alpha)
    safety, target = reserve(history)
    path = dynamic(history, HORIZON, target)
    stress = sum(r[4] for r in path) / max(sum(history), 1)
    weight, obj, subj = weights(risk, expected, w, stress, scheme, ratio, influences)
    penalty, share = additional(criteria or [], orders)
    ranks = smaa(matrix, gaps, alpha, weight, n, penalty, share)
    rows = []
    for i, order in enumerate(orders):
        rows.append(
            {
                "order": order,
                "cost": matrix[i],
                "cvar": risk[i],
                "regret": expected[i],
                "first": 100 * ranks[i][0],
                "ranks": ranks[i],
            }
        )
    # При равенстве частоты и сожаления выбираем меньшую партию.
    winner = min(rows, key=lambda r: (-r["first"], r["regret"], r["order"]))
    return {
        "rows": rows,
        "choice": winner["order"],
        "classic": max(0, target - stock),
        "safety": safety,
        "stress": stress,
        "weight": weight,
        "obj": obj,
        "subj": subj,
        "scheme": scheme,
        "extra_share": share,
        "path": path,
    }
