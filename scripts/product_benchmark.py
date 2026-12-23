"""Sequential local API timing using synthetic, non-identifying bookings."""
from pathlib import Path
from statistics import median
from time import perf_counter
import httpx


def main():
    with httpx.Client(base_url="http://127.0.0.1:4180/api/",trust_env=False) as client:
        batch = client.post("batch", content=Path("frontend/public/template.csv").read_bytes())
        sample = batch.raise_for_status().json()[0]
        cases = {"synthetic": {"settings": {}}}
        if client.get("ready").raise_for_status().json()["prediction"]:
            for size in (1,50):
                cases[str(size)] = {"settings": {"slots":30,"budget":200},
                                    "bookings":[sample]*size}
        for label, payload in cases.items():
            elapsed = []
            for i in range(31):
                start = perf_counter()
                response = client.post("simulate", json=payload).raise_for_status()
                if i:
                    elapsed.append(1000*(perf_counter()-start))
                assert response.json()["orders"]==len(payload.get("bookings",[])) or label=="synthetic"
            print(label, "median ms",round(median(elapsed),2),"p95 ms",round(sorted(elapsed)[28],2))


if __name__=="__main__":
    main()
