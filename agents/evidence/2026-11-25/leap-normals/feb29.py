"""Feb 29 normal: the 7 leap years' own mean against the Feb 28 / Mar 1 mean, on dev's index extract.

usage: feb29.py <research-1 data dir>; output in feb29.txt. Local only, no statements.
"""

import pandas as pd, numpy as np, sys
D=sys.argv[1]
s=pd.read_csv(D+"/s5_index_extract.csv.gz",parse_dates=["date"]).set_index("date")["index_c"].sort_index()
w=s[(s.index.year>=1961)&(s.index.year<=1990)]
md=w.groupby([w.index.month,w.index.day]).agg(["mean","std","count"])
print(md.loc[[(2,27),(2,28),(2,29),(3,1),(3,2)]])
f28,m1=md.loc[(2,28),"mean"],md.loc[(3,1),"mean"]
print("avg28/1",(f28+m1)/2,"leap-years mean",md.loc[(2,29),"mean"])
print("SE leap(7)",md.loc[(2,29),"std"]/np.sqrt(7),"SE of avg of 30-yr means approx",md.loc[(2,28),"std"]/np.sqrt(60))
# how good were leap-year Feb29 means at predicting Feb29 out of window? compare Feb 29 values 1992-2024
lp=s[(s.index.month==2)&(s.index.day==29)&(s.index.year>1990)]
for name,v in [("leap7",md.loc[(2,29),"mean"]),("avg",(f28+m1)/2)]:
    print(name,"RMSE vs 1992-2024 Feb29",np.sqrt(((lp-v)**2).mean()),"mean err",(lp-v).mean(),len(lp))
# daily slope of normal across year
mm=md["mean"].drop((2,29)).to_numpy()
print("max |day-to-day normal change|",np.abs(np.diff(mm)).max(),"mean",np.abs(np.diff(mm)).mean())
nm=pd.read_csv(D+"/s2_normals.csv.gz").set_index("day_of_year").sort_index()
print(nm.loc[[59,60,61,365,366]])
print(nm.normal_c.isna().sum(), nm.n_years.min())
