import numpy as np, pandas as pd
D='/home/claude/hpc/results/validation/conus/stratum_decomp/'
S=['urban_built','urban_undated','urban_no_record','peri_urban_built','peri_urban_undated','peri_urban_no_record',
   'rural_built','rural_undated','rural_no_record','none']
def dm(x,c):
    mu=np.zeros((c.max()+1,)+x.shape[1:]); np.add.at(mu,c,x); n=np.bincount(c); return x-(mu.T/n).T[c]
rows=[]
for y in (1940,1980,2010):
    d=pd.read_csv(D+f'tract_strata_{y}.csv.gz'); d=d[(d.pop_obs>0)&(d.pop_model>0)]
    d=d[d.groupby('county').GISJOIN.transform('size')>=20].reset_index(drop=True)
    P=d[[f'P_{s}' for s in S]].to_numpy(float); w=P/d.pop_model.to_numpy()[:,None]
    e=np.log(d.pop_model/d.pop_obs).to_numpy(); cc=pd.factorize(d.county)[0]; nc=cc.max()+1
    for seed in range(5):
        rng=np.random.default_rng(seed); A=np.zeros(len(d),bool)
        for c in range(nc):
            ix=np.flatnonzero(cc==c); A[rng.choice(ix,len(ix)//2,replace=False)]=True
        B=~A
        for lam in (0.0,):
            pass
        # national: fit on A (county-demeaned), predict B using B county means
        ca=pd.factorize(cc[A])[0]; cb=pd.factorize(cc[B])[0]
        Xa=dm(w[A][:,1:],ca); ea=dm(e[A],ca); b=np.linalg.lstsq(Xa,ea,rcond=None)[0]
        Xb=dm(w[B][:,1:],cb); eb=dm(e[B],cb); rn=eb-Xb@b
        # county-specific: per county ridge on its A tracts (demeaned within county)
        rc=np.empty(B.sum()); bpos=np.flatnonzero(B); res={}
        for lam_r in (1.0,0.1):
            for c in range(nc):
                ia=np.flatnonzero(A&(cc==c)); ib=np.flatnonzero(B&(cc==c))
                Xa_=w[ia][:,1:]-w[ia][:,1:].mean(0); ea_=e[ia]-e[ia].mean()
                k=Xa_.shape[1]; bc=np.linalg.solve(Xa_.T@Xa_+lam_r*np.eye(k),Xa_.T@ea_)
                Xb_=w[ib][:,1:]-w[ib][:,1:].mean(0); eb_=e[ib]-e[ib].mean()
                rc[np.searchsorted(bpos,ib)]=eb_-Xb_@bc
            res[lam_r]=1-(rc**2).sum()/(eb**2).sum()
        # in-sample national on B (as Part A) for reference
        bB=np.linalg.lstsq(Xb,eb,rcond=None)[0]
        rows.append(dict(year=y,seed=seed,counties=nc,r2_nat_insample=1-((eb-Xb@bB)**2).sum()/(eb**2).sum(),
                         r2_nat_oos=1-(rn**2).sum()/(eb**2).sum(),r2_county_oos_ridge1=res[1.0],r2_county_oos_ridge01=res[0.1]))
r=pd.DataFrame(rows); print(r.groupby('year').mean(numeric_only=True).drop(columns='seed').round(3).to_string())
r.to_csv('lin.csv',index=False)
