"""Smart Shopping Agent: four tools + the agent that runs them."""

PRIORITY_POINTS = {"Essential": 0, "High": 7, "Medium": 3, "Low": 1}


def budget_analysis(items, budget):
    """Tool 1: compare the budget with the cheapest possible costs."""
    cheapest = lambda g: min(o["price"] for o in g["offers"]) * g["qty"]
    return {
        "essentials_cost": sum(cheapest(g) for g in items if g["priority"] == "Essential"),
        "full_cost": sum(cheapest(g) for g in items),
    }


def product_priority(offers):
    """Tool 2: group offers of the same product and rank by importance."""
    order = list(PRIORITY_POINTS)
    groups = {}
    for o in offers:
        key = o["product"].strip().lower()
        g = groups.setdefault(key, {"name": o["product"].strip(), "qty": 0,
                                    "priority": "Low", "offers": []})
        g["offers"].append(o)
        g["qty"] = max(g["qty"], o["qty"])
        g["priority"] = min(g["priority"], o["priority"], key=order.index)
    return sorted(groups.values(), key=lambda g: order.index(g["priority"]))


def price_comparison(items):
    """Tool 3: drop offers that cost more without giving better quality."""
    for g in items:
        best_quality, useful = 0, []
        for o in sorted(g["offers"], key=lambda o: (o["price"], -o["quality"])):
            if o["quality"] > best_quality:
                useful.append(o)
                best_quality = o["quality"]
        g["useful"] = useful
    return items


def optimize(items, budget):
    """Tool 4: dynamic programming over all combinations (exact answer).
    Goals in order: most essentials, most priority points,
    best quality, then lowest cost."""
    states = [((0, 0, 0), 0, [])]  # (score, cost, picks)
    for g in items:
        essential = 1 if g["priority"] == "Essential" else 0
        points = PRIORITY_POINTS[g["priority"]]
        weight = 8 if essential else points
        new = []
        for score, cost, picks in states:
            new.append((score, cost, picks + [None]))  # skip the product
            for o in g["useful"]:
                c = cost + o["price"] * g["qty"]
                if c <= budget:
                    s = (score[0] + essential, score[1] + points,
                         score[2] + weight * o["quality"])
                    new.append((s, c, picks + [o]))
        # keep a state only if nothing cheaper scores at least as high
        new.sort(key=lambda x: x[0], reverse=True)
        new.sort(key=lambda x: x[1])
        states, best = [], None
        for st in new:
            if best is None or st[0] > best:
                states.append(st)
                best = st[0]
    return max(states, key=lambda x: x[0])[2]


def run_agent(offers, budget):
    """The agent: observe, use the tools, decide, explain."""
    items = product_priority(offers)
    info = budget_analysis(items, budget)
    log = [f"Budget Analysis: the cheapest full list costs {info['full_cost']:,} IQD, "
           f"essentials alone cost {info['essentials_cost']:,} IQD, "
           f"your budget is {budget:,} IQD."]
    log.append("Product Priority: " + ", ".join(f"{g['name']} ({g['priority']})" for g in items))
    items = price_comparison(items)
    log.append(f"Price Comparison: compared {len(offers)} offers for {len(items)} products.")
    picks = optimize(items, budget)

    cart, rejected = [], []
    total = sum(o["price"] * g["qty"] for g, o in zip(items, picks) if o)
    remaining = budget - total
    for g, o in zip(items, picks):
        low = min(g["offers"], key=lambda x: x["price"])
        if o is None:
            need = low["price"] * g["qty"]
            why = (f"Cheapest option costs {need:,} IQD, more than your whole budget."
                   if need > budget else
                   f"Needs {need:,} IQD and only {remaining:,} IQD is left. "
                   "The chosen combination has higher overall value.")
            rejected.append({"Product": g["name"], "Priority": g["priority"], "Reason": why})
            continue
        if len(g["offers"]) == 1:
            why = "Only one offer, and it fits the plan."
        elif o["price"] == low["price"]:
            why = f"Cheapest of {len(g['offers'])} offers."
        else:
            extra = (o["price"] - low["price"]) * g["qty"]
            why = f"Better quality than {low['store']} for {extra:,} IQD more."
        cart.append({"Product": g["name"], "Store": o["store"], "Priority": g["priority"],
                     "Qty": g["qty"], "Unit price": o["price"],
                     "Subtotal": o["price"] * g["qty"], "Why": why})
    log.append(f"Optimization: chose {len(cart)} products, rejected {len(rejected)}.")
    missing = [r["Product"] for r in rejected if r["Priority"] == "Essential"]
    return {"cart": cart, "rejected": rejected, "total": total,
            "remaining": remaining, "log": log, "missing": missing}
