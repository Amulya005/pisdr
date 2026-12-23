"""Bounded loopback-only synthetic smoke load. Sample container RSS separately."""
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter, sleep
import httpx
import numpy as np


def main():
    with httpx.Client(base_url="http://127.0.0.1:4180/api/",trust_env=False,timeout=5) as client:
        def send(_):
            start = perf_counter()
            try:
                res = client.post("simulate",json={"settings":{}})
                valid = res.status_code==200 and bool(res.headers.get("x-request-id")) and res.json()["orders"]==36
            except (httpx.HTTPError,ValueError,KeyError):
                valid = False
            return (perf_counter()-start)*1000,valid
        assert send(0)[1]
        for workers in (1,4):
            sleep(2)
            start = perf_counter()
            with ThreadPoolExecutor(max_workers=workers) as pool:
                latency,ok = zip(*pool.map(send,range(32)))
            print(workers,"rps",round(32/(perf_counter()-start),2),"ms p50 p95 p99",
                  np.percentile(latency,[50,95,99]).round(2),"errors",32-sum(ok))


if __name__=="__main__":
    main()
