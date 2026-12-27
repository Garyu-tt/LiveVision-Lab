"""R32 covariance-aware uncertainty propagation; standard-library only."""
import math

def propagate_covariance(coefficients, covariance, *, symmetry_tol=1e-12, psd_tol=1e-12):
    keys=list(coefficients)
    if not keys or len(set(keys)) != len(keys):
        raise ValueError("coefficients must have unique keys")
    c=[float(coefficients[k]) for k in keys]
    if not all(math.isfinite(x) for x in c):
        raise ValueError("coefficients must be finite")
    matrix=[]
    for a in keys:
        if a not in covariance:
            raise ValueError("missing covariance row: "+a)
        row=[]
        for b in keys:
            try: value=float(covariance[a][b])
            except (KeyError,TypeError,ValueError): raise ValueError("missing covariance cell: "+a+","+b)
            if not math.isfinite(value): raise ValueError("covariance must be finite")
            row.append(value)
        matrix.append(row)
    n=len(keys)
    scale=max(1.0,max(abs(v) for row in matrix for v in row))
    for i in range(n):
        for j in range(i):
            if abs(matrix[i][j]-matrix[j][i]) > symmetry_tol*scale:
                raise ValueError("covariance matrix must be symmetric")
    # Jacobi eigenvalue iteration for a small dense symmetric covariance matrix.
    a=[row[:] for row in matrix]
    for _ in range(max(1,50*n*n)):
        p=q=0
        largest=0.0
        for i in range(n):
            for j in range(i+1,n):
                if abs(a[i][j])>largest:
                    largest=abs(a[i][j]); p=i; q=j
        if largest <= psd_tol*scale: break
        tau=(a[q][q]-a[p][p])/(2*a[p][q])
        t=(1.0 if tau>=0 else -1.0)/(abs(tau)+math.sqrt(1+tau*tau))
        cs=1/math.sqrt(1+t*t); sn=t*cs
        app=a[p][p]; aqq=a[q][q]; apq=a[p][q]
        a[p][p]=app-t*apq; a[q][q]=aqq+t*apq
        a[p][q]=a[q][p]=0.0
        for k in range(n):
            if k!=p and k!=q:
                akp=a[k][p]; akq=a[k][q]
                a[k][p]=a[p][k]=cs*akp-sn*akq
                a[k][q]=a[q][k]=sn*akp+cs*akq
    eigen=[a[i][i] for i in range(n)]
    if min(eigen) < -psd_tol*scale:
        raise ValueError("covariance matrix must be positive semidefinite")
    variance=sum(c[i]*matrix[i][j]*c[j] for i in range(n) for j in range(n))
    if variance < -psd_tol*scale:
        raise ValueError("propagated variance is negative")
    return {"variance":max(0.0,variance),"standard_uncertainty":math.sqrt(max(0.0,variance)),
            "keys":keys,"assumption":"First-order linear propagation using supplied covariance matrix."}

def object_moi_uncertainty(total_moi_std, platform_moi_std, correlation=0.0):
    """For I_object=I_total-I_platform; inputs are absolute standard uncertainties."""
    u1=float(total_moi_std); u2=float(platform_moi_std); rho=float(correlation)
    if not all(math.isfinite(x) for x in (u1,u2,rho)) or u1<0 or u2<0 or not -1<=rho<=1:
        raise ValueError("uncertainties must be finite/non-negative and correlation in [-1,1]")
    cov={"total":{"total":u1*u1,"platform":rho*u1*u2},
         "platform":{"total":rho*u1*u2,"platform":u2*u2}}
    return propagate_covariance({"total":1.0,"platform":-1.0},cov)
