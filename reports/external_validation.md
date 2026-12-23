# External validation scope

## Candidate screening before retrieval

[Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) covers Brazilian marketplace orders with purchase timestamps, estimated delivery dates, actual customer delivery and carrier handoff dates. Related files describe freight, products and seller/customer geography. These offer route proxies but no verified carrier identity, route execution or randomized rescue information in the selected table. Late delivery can be derived. The [source inventory](https://github.com/profadept/olist-brazilian-ecommerce/blob/main/SOURCE.md) reports CC BY-NC-SA 4.0. The original Kaggle license panel was inaccessible during the earlier review. The publication audit subsequently confirmed the CC BY-NC-SA 4.0 listing. Treat this as noncommercial analysis and verify terms before reuse.

[Amazon's 2021 routing challenge](https://registry.opendata.aws/amazon-last-mile-challenges/) provides obfuscated US route, stop and package data under CC BY-NC 4.0. The [route description](https://www.math.uwaterloo.ca/tsp/amz/data.html) documents actual sequence, package sizes, travel times and stop windows. These are useful routing inputs. The documented fields did not establish a matched purchase timestamp, customer promise, realized receipt date and intervention history for this objective. A stop sequence alone cannot determine late delivery. No Amazon files were downloaded.

## Independent temporal prediction replication

Selected Olist for the date fields. scripts/external13.py fetched only the [orders CSV from the public mirror](https://huggingface.co/datasets/aviahYadler/Olist_Ecommerce_Dataset/tree/main), keeping three dates in memory. No raw file or identifiers were saved. The retrieved SHA-256 was 8df58ef3d2d7e9944010f7beecd9b75367f5588ec6e3c91cec19ae3345ef9ecf. The mirror can change.

Of 99,441 rows, 96,476 had all three dates. Eligibility requires observed delivery and nonnegative calendar lead. Train on purchases before 2018-04-01 minus 90 days delivered before April 1 (43,691). Evaluate April through June 2018 purchases with observed outcomes (19,643). Delivery after the estimated calendar date defines lateness, prevalence 4.1745%. Both models were trained locally on Olist, using 75 boosting iterations with no tuning on this period.

|Booking inputs|Average precision|Brier|
|---|---:|---:|
|Promised calendar lead|0.043102|0.040436|
|Lead, weekday, month, hour|0.044096|0.041339|

The AP difference is small and Brier worsened. Seasonal shift, outcome-conditioned inclusion and unverified promise revisions constrain interpretation. Olist measures customer receipt while DataCo records shipping durations. Missing deliveries and cancellations cannot be scored the same way. This independently evaluates a prediction protocol in a different domain. It does not validate the saved DataCo model, demonstrate contemporary performance or measure recovery effectiveness. No interventions were imputed.
