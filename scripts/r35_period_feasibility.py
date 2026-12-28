"""Analytic feasibility calculations for the proposed LV-P01 pendulum geometry.

Ideal point-pendulum model only; this is not measured physical evidence.
"""
import json
import math

def elliptic_k_agm(k: float) -> float:
    if not math.isfinite(k) or not 0 <= k < 1:
        raise ValueError("elliptic modulus must be finite and in [0, 1)")
    a, b = 1.0, math.sqrt(1.0-k*k)
    for _ in range(64):
        an, bn = (a+b)/2.0, math.sqrt(a*b)
        if abs(an-bn) <= 2e-16*an:
            a = an
            break
        a, b = an, bn
    return math.pi/(2.0*a)

def pendulum_period(length_m: float, displacement_m: float, g: float=9.80665) -> float:
    if not all(math.isfinite(x) for x in (length_m, displacement_m, g)):
        raise ValueError("inputs must be finite")
    if length_m <= 0 or g <= 0 or displacement_m < 0 or displacement_m >= length_m:
        raise ValueError("require L>0, g>0 and 0<=x<L")
    theta = math.asin(displacement_m/length_m)
    return 4.0*math.sqrt(length_m/g)*elliptic_k_agm(math.sin(theta/2.0))

def feasibility(lengths=(0.2,0.4), displacements=(0.02,0.03), capture_s=6.0, fps=30.0):
    rows=[]
    for length in lengths:
        for x in displacements:
            period=pendulum_period(length,x)
            rows.append({"length_m":length,"displacement_m":x,
                "theta_deg":math.degrees(math.asin(x/length)),
                "period_s":period,"cycles_in_capture":capture_s/period,
                "samples_per_period":fps*period})
    short=[r["period_s"] for r in rows if r["length_m"]==min(lengths)]
    long=[r["period_s"] for r in rows if r["length_m"]==max(lengths)]
    return {"rows":rows,"short_period_range_s":[min(short),max(short)],
        "long_period_range_s":[min(long),max(long)],
        "minimum_period_gap_s":min(long)-max(short),
        "minimum_cycles_in_capture":min(r["cycles_in_capture"] for r in rows),
        "minimum_samples_per_period":min(r["samples_per_period"] for r in rows)}

if __name__=="__main__":
    print(json.dumps(feasibility(),indent=2,sort_keys=True))
