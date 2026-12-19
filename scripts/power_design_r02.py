"""R02 paired-session power sensitivity: design simulation, NOT observations.

D=+1 model right/human wrong, -1 opposite, 0 agreement in correctness.
Within each session, discordance probability q is fixed. Conditional sign
probability is drawn from a beta distribution with mean (1+delta/q)/2
and ICC rho among discordant signs (not ICC of D). Sessions independent.
A one-sided exact cluster sign-flip test is valid under joint sign symmetry,
not for every null with zero mean. This is a sensitivity model, not an
empirical estimate or a registered analysis of actual human responses.
"""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

CONFIG = {"seed": 2026121903, "replications": 2500, "alpha": .05,
          "designs": [[10, 20], [20, 10]], "discordance": [.25, .50],
          "sign_icc": [0., .20], "delta": [0., .05, .10, .15]}

def exact_pvalues(sums, trials):
    # Dynamic programming over integer signed session totals. Include ties.
    sums = np.asarray(sums, dtype=np.int64)
    if sums.ndim != 2 or not (1 <= sums.shape[1] <= 20) or np.any(abs(sums)>trials):
        raise ValueError("invalid bounded session totals")
    b, k = sums.shape
    count = np.ones((b, 1), dtype=np.int64)
    for i in range(k):
        old = count
        w = (i+1)*trials
        x = np.arange(-w,w+1)[None,:]
        d = abs(sums[:,i,None])
        a = x-d+i*trials
        c = x+d+i*trials
        count = (np.take_along_axis(old, a.clip(0,old.shape[1]-1),axis=1)*((a>=0)&(a<old.shape[1]))
               + np.take_along_axis(old, c.clip(0,old.shape[1]-1),axis=1)*((c>=0)&(c<old.shape[1])))
    if not np.all(count.sum(axis=1)==2**k):
        raise AssertionError("probability mass lost")
    observed = sums.sum(axis=1)
    return (count*(np.arange(-k*trials,k*trials+1)[None,:]>=observed[:,None])).sum(axis=1)/2**k

def simulate(rng, sessions, trials, q, rho, delta):
    n = CONFIG["replications"]
    mean = (1+delta/q)/2
    if not 0 < mean < 1:
        raise ValueError("non-interior sign probability")
    hits = 0
    effect_sum = 0.
    for i in range(0,n,128):
        b = min(128,n-i)
        if rho:
            concentration = 1/rho-1
            p = rng.beta(mean*concentration,(1-mean)*concentration,(b,sessions))
        else:
            p = mean
        discordant = rng.binomial(trials,q,(b,sessions))
        positive = rng.binomial(discordant,p)
        d = 2*positive-discordant
        hits += int(np.sum(exact_pvalues(d,trials)<=CONFIG["alpha"]))
        effect_sum += float(d.sum())/(sessions*trials)
    rate=hits/n
    return {"sessions":sessions,"trials_per_session":trials,"discordance":q,
            "conditional_sign_icc":rho,"target_difference":delta,
            "rejections":hits,"replications":n,"rejection_rate":rate,
            "mc_standard_error":float(np.sqrt(rate*(1-rate)/n)),
            "mean_realized_difference":effect_sum/n}

def run():
    # Verify known cases and brute-force enumeration on small inputs.
    from itertools import product
    rng_check=np.random.default_rng(42)
    a=rng_check.integers(-4,5,(50,5))
    signs=np.array(list(product([-1,1],repeat=5)))
    brute=(a@signs.T>=a.sum(axis=1)[:,None]).mean(axis=1)
    np.testing.assert_array_equal(exact_pvalues(a,4),brute)
    np.testing.assert_array_equal(exact_pvalues(np.array([[0,0],[1,1],[1,-1]]),1),[1.,.25,.75])
    rng=np.random.default_rng(CONFIG["seed"])
    rows=[simulate(rng,k,m,q,rho,d)
          for k,m in CONFIG["designs"] for q in CONFIG["discordance"]
          for rho in CONFIG["sign_icc"] for d in CONFIG["delta"]]
    return {"kind":"synthetic_design_sensitivity_only","physical_evidence":False,
            "code_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            "config":CONFIG,"numpy":np.__version__,"checks":"50 brute force cases and 3 known cases",
            "rows":rows,
            "limitations":["No measured human accuracy, discordance, effect or ICC.",
                "One fixed paired binary comparator; not mean of five humans.",
                "Cluster sign-flip validity assumes joint sign symmetry under null; not arbitrary equal means.",
                "Balanced randomized physical class and nuisance effects are not simulated explicitly.",
                "Rejection rates are Monte Carlo conditional on chosen model; not guarantees."]}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    result=run()
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write("\n")
    print(json.dumps(result,allow_nan=False))
