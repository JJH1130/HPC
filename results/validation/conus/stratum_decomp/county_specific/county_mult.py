import numpy as np, pandas as pd
from scipy.optimize import least_squares
D='/home/claude/hpc/results/validation/conus/stratum_decomp/'
S=['urban_built','urban_undated','urban_no_record','peri_urban_built','peri_urban_undated','peri_urban_no_record',
   'rural_built','rural_undated','rural_no_record']
MIN_T=20; SHARE=0.05; NT_W=5; W=0.1; SEEDS=5
def fit(P,lo,cid,free):
    # minimise within-county demeaned ln obs - ln(P m); free = indices of fitted strata
    k=len(free)
    def res(x):
        m=np.ones(P.shape[1]); m[free]=np.exp(x)
        r=lo-np.log(np.maximum(P@m,1e-12))
        mu=np.bincount(cid,r)/np.bincount(cid); return r-mu[cid]
    if k==0: return np.ones(P.shape[1])
    s=least_squares(res,np.zeros(k),bounds=(-5,5)); m=np.ones(P.shape[1]); m[free]=np.exp(s.x); return m
def wres(P,lo,cid,m):
    r=lo-np.log(np.maximum(P@m,1e-12)); mu=np.bincount(cid,r)/np.bincount(cid); return r-mu[cid]
def ident(P):
    tot=P.sum(); pm=P.sum(1); w=P/np.maximum(pm,1e-12)[:,None]
    ok=(P[:,:9].sum(0)/tot>=SHARE)&((w[:,:9]>=W).sum(0)>=NT_W)
    return np.r_[ok,False]
rows=[]
for y in (1940,1980,2010):
    d=pd.read_csv(D+f'tract_strata_{y}.csv.gz')
    d=d[(d.pop_obs>0)&(d.pop_model>0)]
    n=d.groupby('county').GISJOIN.transform('size'); d=d[n>=MIN_T].reset_index(drop=True)
    P=d[[f'P_{s}' for s in S]+['P_none']].to_numpy(float); lo=np.log(d.pop_obs.to_numpy())
    cc=pd.factorize(d.county)[0]; nc=cc.max()+1
    for seed in range(SEEDS):
        rng=np.random.default_rng(seed); A=np.zeros(len(d),bool)
        for c in range(nc):
            ix=np.flatnonzero(cc==c); A[rng.choice(ix,len(ix)//2,replace=False)]=True
        B=~A
        def cidx(mask): return pd.factorize(cc[mask])[0]
        base=wres(P[B],lo[B],cidx(B),np.ones(10))
        ok=ident(P[A]); free=np.flatnonzero(ok&(np.arange(10)!=0))  # urban_built = 1
        mn=fit(P[A],lo[A],cidx(A),free)
        nat=wres(P[B],lo[B],cidx(B),mn)
        # county-specific
        rc=np.empty(B.sum()); bpos=np.flatnonzero(B); cb=cc[B]; nfit=[]
        for c in range(nc):
            ia=np.flatnonzero(A&(cc==c)); ib=np.flatnonzero(B&(cc==c))
            Pa=P[ia]; ok=ident(Pa)
            ref=int(np.argmax(Pa[:,:9].sum(0))); fr=np.flatnonzero(ok&(np.arange(10)!=ref))
            m=fit(Pa,lo[ia],np.zeros(len(ia),int),fr); nfit.append(len(fr))
            r=lo[ib]-np.log(np.maximum(P[ib]@m,1e-12)); rc[np.searchsorted(bpos,ib)]=r-r.mean()
        sb=(base**2).sum()
        rows.append(dict(year=y,seed=seed,counties=nc,tracts_B=int(B.sum()),var_within_B=sb/B.sum(),
            r2_national=1-(nat**2).sum()/sb,r2_county=1-(rc**2).sum()/sb,mean_strata_fitted=np.mean(nfit),
            med_abs_e_base=np.median(np.abs(base)),med_abs_e_nat=np.median(np.abs(nat)),med_abs_e_county=np.median(np.abs(rc))))
r=pd.DataFrame(rows); r.to_csv('/tmp/cs/county_mult.csv',index=False)
print(r.groupby('year').mean(numeric_only=True).drop(columns='seed').round(3).to_string())
print(r.groupby('year')[['r2_national','r2_county']].agg(['min','max']).round(3))
