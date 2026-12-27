#!/usr/bin/env python3
"""R30 independent-reference calculations; reads no video or dataset labels."""
import argparse, json, math
from pathlib import Path
G = 9.80665

def _positive(*values):
    if not all(math.isfinite(float(x)) and float(x) > 0 for x in values):
        raise ValueError("physical inputs must be finite and positive")

def moi_from_period(mass_kg, radius_m, length_m, period_s, g=G):
    _positive(mass_kg, radius_m, length_m, period_s, g)
    return mass_kg*g*radius_m**2*period_s**2/(4*math.pi**2*length_m)

def period_from_analytic_moi(mass_kg, radius_m, length_m, moi_kg_m2, g=G):
    _positive(mass_kg, radius_m, length_m, moi_kg_m2, g)
    return 2*math.pi*math.sqrt(moi_kg_m2*length_m/(mass_kg*g*radius_m**2))

def relative_standard_uncertainty(values, coefficients):
    total = 0.0
    for key, coefficient in coefficients.items():
        value = values.get(key)
        if value is None or not math.isfinite(float(value)) or float(value) < 0:
            raise ValueError("missing or invalid relative uncertainty: "+key)
        total += (coefficient*float(value))**2
    return math.sqrt(total)

def evaluate(record):
    p=record["physical"]; u=record.get("relative_standard_uncertainties",{})
    m=float(p["mass_kg"]); r=float(p["suspension_radius_m"])
    L=float(p["suspension_length_m"]); T=float(p["video_period_s"])
    Ia=float(p["analytic_moi_kg_m2"])
    Iv=moi_from_period(m,r,L,T); Ta=period_from_analytic_moi(m,r,L,Ia)
    out={"classification":"calculation_only_not_dataset_result",
         "video_derived_moi_kg_m2":Iv,"independent_analytic_moi_kg_m2":Ia,
         "analytic_reference_period_s":Ta,"period_difference_s":T-Ta,
         "relative_moi_difference":(Iv-Ia)/Ia,
         "reference_warning":"Only CAD/geometry-derived MoI independent of this video/tracker is eligible. Never score against software output derived from the same RGB recording."}
    if u:
        out["video_moi_relative_standard_uncertainty"]=relative_standard_uncertainty(u,{"mass":1,"radius":2,"period":2,"length":1})
        out["analytic_period_relative_standard_uncertainty"]=relative_standard_uncertainty(u,{"analytic_moi":0.5,"length":0.5,"mass":0.5,"radius":1})
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__); ap.add_argument("input",type=Path)
    print(json.dumps(evaluate(json.loads(ap.parse_args().input.read_text(encoding="utf-8"))),indent=2,sort_keys=True))
