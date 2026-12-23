"""Noncommercial Olist temporal replication using only dates in memory."""
from io import BytesIO
from hashlib import sha256
import pandas as pd
import requests
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.ensemble import HistGradientBoostingClassifier

URL = "https://huggingface.co/datasets/aviahYadler/Olist_Ecommerce_Dataset/resolve/main/olist_orders_dataset.csv"


def main():
    r = requests.get(URL,timeout=45)
    r.raise_for_status()
    cols = ["order_purchase_timestamp","order_estimated_delivery_date","order_delivered_customer_date"]
    f = pd.read_csv(BytesIO(r.content),usecols=cols,parse_dates=cols)
    print(sha256(r.content).hexdigest(),len(f),len(f.dropna()))
    bought,due,actual = (f[c] for c in cols)
    lead = (due.dt.normalize()-bought.dt.normalize()).dt.days
    X = pd.DataFrame(dict(lead=lead,dow=bought.dt.day_of_week,month=bought.dt.month,hour=bought.dt.hour))
    y = actual.dt.normalize()>due.dt.normalize()
    cut = pd.Timestamp("2018-04-01")
    train = (bought<cut-pd.Timedelta(days=90)) & (actual<cut) & lead.ge(0)
    test = (bought>=cut)&(bought<"2018-07-01") & actual.notna() & lead.ge(0)
    print(train.sum(),test.sum(),y[test].mean())
    for keys in [["lead"],list(X)]:
        model = HistGradientBoostingClassifier(max_iter=75,early_stopping=False,random_state=7)
        pred = model.fit(X.loc[train,keys],y[train]).predict_proba(X.loc[test,keys])[:,1]
        print(keys,average_precision_score(y[test],pred),brier_score_loss(y[test],pred))


if __name__=="__main__":
    main()
