"""Welding cost per joint, and lifecycle cost of a robot cell. Study tool only: it does not recommend welding parameters.

Units: mm, g, min, USD, kWh. Fillet weld metal = leg^2/2 x length x density x (1 + excess).
"""
DENSITY = 7.85e-3  # g/mm3, carbon steel
JOINT = {"leg_mm": 6.0, "length_mm": 500.0, "excess": 0.10, "deposition_kg_h": 4.0, "wire_yield": 0.95, "arc_on": 0.45,
         "labour_machine_per_h": 23.0, "wire_per_kg": 2.2, "gas_l_min": 18.0, "gas_per_m3": 4.0,
         "arc_kw": 9.0, "idle_kw": 1.2, "energy_per_kwh": 0.075, "kgco2_per_kwh": 0.80}


def joint(i):
    g = i["leg_mm"] ** 2 / 2 * i["length_mm"] * DENSITY * (1 + i["excess"])
    arc = g / (i["deposition_kg_h"] * 1000 / 60)
    tot = arc / i["arc_on"]
    kwh = (arc * i["arc_kw"] + (tot - arc) * i["idle_kw"]) / 60
    c = {"Labour and machine": tot / 60 * i["labour_machine_per_h"], "Wire": g / 1000 / i["wire_yield"] * i["wire_per_kg"],
         "Shielding gas": arc * i["gas_l_min"] / 1000 * i["gas_per_m3"], "Energy": kwh * i["energy_per_kwh"]}
    t = sum(c.values())
    return {"weld_g": g, "arc_min": arc, "total_min": tot, "kwh": kwh, "kgco2": kwh * i["kgco2_per_kwh"], "cost": c, "total": t, "per_m": t / i["length_mm"] * 1000}


CELL = {"price": 90000.0, "install": 25000.0, "operating": 14000.0, "maintenance": 4000.0, "growth": 0.18, "value_loss": 0.25, "rate": 0.10, "years": 15}


def lifecycle(i):
    """Equivalent annual cost if the cell is kept n years. The lowest value is the economic life."""
    out, pv = [], i["price"] + i["install"]
    for n in range(1, int(i["years"]) + 1):
        pv += (i["operating"] + i["maintenance"] * (1 + i["growth"]) ** (n - 1)) / (1 + i["rate"]) ** n
        npc = pv - i["price"] * (1 - i["value_loss"]) ** n / (1 + i["rate"]) ** n
        out.append(npc * (i["rate"] / (1 - (1 + i["rate"]) ** -n) if i["rate"] else 1 / n))
    best = min(range(len(out)), key=out.__getitem__)
    return {"eac": out, "economic_life": best + 1, "lowest": out[best]}
