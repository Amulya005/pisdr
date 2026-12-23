"""Offline, aggregate-only monitoring on matured orders. No artifact writes."""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_pinball_loss
from sklearn.inspection import permutation_importance
from phase7 import partitions, orders, load_dataco, clean_dataco, load_config, PLAN, KEY, OUT


def main():
    raw = clean_dataco(load_dataco(load_config()["data"]["dataco_path"]))
    x = orders(raw,np.zeros(len(raw))).set_index(KEY)
    g = raw.groupby(KEY)
    x["units"] = g["Order Item Quantity"].sum()
    x["total"] = g["Order Item Total"].sum()
    x["weekday"] = x.day.dt.day_of_week
    x["month"] = x.day.dt.month
    fields = [PLAN,"units","total","weekday","month"]
    rows = []
    for origin in pd.to_datetime(["2016-06-04","2016-09-02","2016-12-01"]):
        a,b,c = partitions(x,origin)
        assert a.index.intersection(c.index).empty and c.index.is_unique
        for left,right in ((a,b),(b,c)):
            assert (right.day.min()-left.day.max()).days >= 8
        tv = (a[PLAN].value_counts(normalize=True).sub(
            c[PLAN].value_counts(normalize=True),fill_value=0).abs().sum()/2)
        y = c.excess.to_numpy()
        for task in ("mean","q90"):
            means = a.groupby(PLAN).excess
            baseline = means.mean() if task=="mean" else means.quantile(.9,interpolation="higher")
            for name,cols in (("schedule",[]),("basket",fields[:3]),("calendar_basket",fields)):
                info = {}
                if cols:
                    args = {} if task=="mean" else dict(loss="quantile",quantile=.9)
                    model = HistGradientBoostingRegressor(max_iter=75,random_state=712,
                            early_stopping=False,**args).fit(a[cols],a.excess)
                    pred = model.predict(c[cols]).clip(0,6)
                    if task=="mean":
                        change = permutation_importance(model,c[cols],y,scoring="neg_mean_squared_error",
                                                        n_repeats=5,random_state=712)
                        info = dict(zip(["perm_schedule","perm_units","perm_total","perm_weekday","perm_month"],
                                        change.importances_mean))
                else:
                    pred = c[PLAN].map(baseline).to_numpy()
                rows.append(dict(origin=str(origin.date()),orders=len(c),schedule_tv=tv,model=name,
                    task=task,rmse=np.sqrt(np.mean((pred-y)**2)),bias=np.mean(pred-y),
                    pinball90=mean_pinball_loss(y,pred,alpha=.9),coverage=np.mean(y<=pred),**info))
    pd.DataFrame(rows).to_csv(OUT/"advanced_model_comparison.csv",index=False)


if __name__=="__main__":
    main()
