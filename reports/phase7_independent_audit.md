# Independent audit of the local DataCo artifact

The saved model reproduces the following line-level results at 0.5. Average precision (PR-AUC) was 0.809159, ROC-AUC 0.734014, precision 82.7546%, recall 54.9035%, F1 0.660116, Brier 0.196814 and ECE 0.011825. See reproduction.txt for counts. This verifies inference with the existing artifact. It does not establish training provenance by refitting.

The loader retained 180,519 lines before and after cleaning. The current timestamp split has 99,282 training, 36,104 calibration and 45,133 test lines. The older dataco_experiment_summary.md used 99,285 and 45,130 and described lines as orders. Across the file 45,902 of 65,752 orders have multiple lines. Repeated lines overweight large baskets in historical prediction metrics. Group checks found consistent timestamps, durations and delivery status within orders and no order crossed partitions.

## Historical opportunity only

A separate sort and daily group calculation in scripts/phase7.py reproduced the original screen using mean line probability per order. Weighted multiplies it by mean positive excess for the schedule in training. Ties use booking time then order ID. The 20,610 test orders include 904 cancellations and 1,537 severe cases. Every policy gets 2,170 slots, rounding 10% up each day.

|Ranking|Excess days per slot|Cases at least three days late|
|---|---:|---:|
|FIFO|0.8498|155|
|Schedule mean|1.8917|810|
|Risk|1.1120|111|
|Weighted|1.9433|837|
|Perfect hindsight|3.0124|1,434|

Full review_value.txt retains the original 49-week paired analysis. Weighted gained 0.8313 days per slot over risk and 0.0516 over schedule (95% interval 0.0077 to 0.0941). The severe precision difference versus schedule spans zero (-0.1396 to 2.6171 percentage points). Selection identifies historical exposure only.

## Leakage and interpretation

* The full-file label matches positive integer excess with cancellations assigned zero on every line. All 2,855 cancelled orders stay in denominators and consume slots if chosen. Delivery status, actual days, shipping timestamp, target and order status must remain outside prediction. IDs only group and break ties. Scheduled duration is known by assumption and mechanically defines part of the target. Its strong signal can disappear under changed promises.
* Shipping timestamps lag booking by 0.5 to 6 days. They differ from recorded durations by +0.5 on 5,080 lines and -0.5 on 4,657. Keep integer durations for replication. Shipping does not establish customer receipt. Cancellation notification, final basket availability and historical feature revisions lack as-of logs.
* At the first and second timestamp boundaries, 182 and 195 earlier orders respectively had shipping times at or after the cutoff. Strict date ordering alone leaves potential unavailable labels. Rolling folds allow seven full intervening days before calibration and evaluation, sufficient for recorded shipping times. Final status latency remains unknown.
* Earlier simulator, sensitivity, dependence and H3 work evaluates assumed losses or ranking overlap. The subgroup and Mondrian reports show why pooled coverage cannot guarantee individual reliability. Neither conformal sets nor model disagreement measure intervention efficacy. The causal assessment in docs/04 remains applicable. Shipping mode is self-selected and no treatment log supports causal attribution.
* The artifact and earlier reports have already used this history. No genuinely fresh labeled period was identified. All comparisons are exploratory. The new rolling replay ends before the artifact test date and does not use its weights. Repeated customers may span dates. Results describe recurring operations and do not establish generalization to new customers or networks.
