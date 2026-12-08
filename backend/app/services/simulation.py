from collections import defaultdict


def recommend_timings(payload: dict) -> dict:
    lanes = payload["lanes"]
    min_green, max_green = int(payload["min_green"]), int(payload["max_green"])
    if min_green > max_green:
        raise ValueError("Minimum green must not exceed maximum green.")
    phases: dict[str, list[float]] = defaultdict(list)
    for lane in lanes:
        demand = min(1.0, max(0, lane["vehicle_count"]) / max(1, lane["capacity"]))
        phases[lane["phase"]].append(demand)
    names = list(phases)
    if len(names) < 2:
        raise ValueError("At least two separate phases are required for a safe intersection simulation.")
    clearance_each = payload["yellow_seconds"] + payload["all_red_seconds"]
    if payload["cycle_seconds"] < len(names) * (min_green + clearance_each):
        raise ValueError("Cycle length is too short for the minimum green and clearance intervals of every phase.")
    available = max(0, payload["cycle_seconds"] - clearance_each * len(names))
    weights = {name: sum(values) / len(values) for name, values in phases.items()}
    if sum(weights.values()) == 0:
        weights = {name: 1.0 for name in names}
    # Start at the safe minimum, then use weighted water filling. Demand-free phases
    # keep their minimum instead of inheriting unused seconds from a capped phase.
    greens = {name: min_green for name in names}
    spare = available - sum(greens.values())
    active = {name for name in names if weights[name] > 0}
    while spare > 0 and active:
        total_weight = sum(weights[name] for name in active)
        allocations = {name: spare * weights[name] / total_weight for name in active}
        capped = {name for name in active if greens[name] + allocations[name] >= max_green}
        if capped:
            for name in capped:
                used = max_green - greens[name]
                greens[name] = max_green
                spare -= used
                active.remove(name)
            continue
        whole = {name: int(allocations[name]) for name in active}
        for name, amount in whole.items():
            greens[name] += amount
        spare -= sum(whole.values())
        # Assign rounding remainder by descending fractional demand, once per pass.
        fractions = sorted(active, key=lambda name: allocations[name] - whole[name], reverse=True)
        moved = False
        for name in fractions:
            if spare <= 0:
                break
            if greens[name] < max_green:
                greens[name] += 1
                spare -= 1
                moved = True
        if not moved:
            break
    return {
        "intersection_name": payload["intersection_name"],
        "demo": True,
        "cycle_seconds": payload["cycle_seconds"],
        "clearance": {"yellow_seconds": payload["yellow_seconds"], "all_red_seconds": payload["all_red_seconds"]},
        "phases": [
            {"phase": name, "green_seconds": greens[name], "yellow_seconds": payload["yellow_seconds"], "all_red_seconds": payload["all_red_seconds"], "demand": round(weights[name], 3)}
            for name in names
        ],
        "unused_seconds": max(0, payload["cycle_seconds"] - sum(greens.values()) - clearance_each * len(names)),
        "safe_state": "all_red",
        "note": "Simulation recommendation only. No physical traffic controller is connected.",
    }

