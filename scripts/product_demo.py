"""Build browser-safe fixtures without accessing models or order-level files."""
import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pisdr.product import Settings, Workload, plan, Booking

presets = [
    ("Normal operations",{},"The selected actions are compared with doing nothing."),
    ("Limited budget",{"budget":12},"The fee budget falls to 12 units. Individual offer prices stay the same."),
    ("Severe shipment delays",{"severe":True},"Assumed delay increases by two days, capped at six."),
    ("Reduced effectiveness",{"effectiveness":50},"The original actions stay fixed while assumed success falls by half."),
    ("Premium carrier outage",{"outage":"premium"},"The preset keeps the original premium attempts. They incur fees and save no days during the outage."),
    ("Capacity shortage",{"slots":3},"Only three attempts are available across the entire day."),
    ("Expiring windows",{"wait":36},"An extra 36 hours of waiting closes some intervention windows."),
    ("Excessive conservatism",{"objective":"margin","premium":8},"A two-unit minimum gain rules out all actions. The net objective would still select some.")
]
out = Path("frontend/public")
demo = []
for name,opts,guide in presets:
    cfg = Settings(**opts)
    demo.append(dict(name=name,guide=guide,settings=cfg.model_dump(),
                     result=plan(Workload(settings=cfg)).model_dump()))
with open("reports/robust_policy_comparison.csv") as stream:
    policies = [{k:float(r[k]) if k!="policy" else r[k] for k in
                 ("policy","savings","days","fees","selected","failures","hits","truth")}
                for r in csv.DictReader(stream) if r["hours"]=="6" and r["truth"] in
                ("0.0","0.25","0.5","0.75","1.0","1.25") and r["policy"]!="prior"]
with open("reports/phase13_intervals.csv") as stream:
    intervals = [{k:r[k] if k=="other" else float(r[k]) for k in ("other","delta","low","high")}
                 for r in csv.DictReader(stream) if r["scenario"]=="nominal" and r["ref"]=="expected"]
sample = Booking(order_date="2017-02-15",scheduled_days=2,quantity=3,discount_rate=0,
                 order_item_total=75,product_price=25,type="DEBIT",shipping_mode="Second Class",
                 customer_segment="Consumer",market="Pacific Asia",order_region="Southeast Asia",
                 category_name="Cleats",department_name="Apparel",hours=48,severity=2,minute=0)
with (out/"template.csv").open("w",newline="") as stream:
    writer = csv.DictWriter(stream,fieldnames=Booking.model_fields)
    writer.writeheader()
    writer.writerow(sample.model_dump())
(out/"demo.json").write_text(json.dumps(dict(presets=demo,policies=policies,
    intervals=intervals,sample=sample.model_dump(mode="json")),allow_nan=False),encoding="utf8")
