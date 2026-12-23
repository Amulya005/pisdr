# Booking and intervention timing

Each booking day starts with six slots and 24 fee units independent of future order counts. Orders enter the first interval closing at or after booking, including exact boundary arrivals. Immediate groups identical timestamps. Each decision is final. Only current arrivals compete for remaining resources. No queue carries rejected orders forward. Prefix tests compare full-day decisions to truncated arrival streams.

The deadline proxy is booking plus scheduled days. Basic requires nonnegative remaining time, premium at least 24 hours. No observed availability updates, carrier acceptance or intra-window efficacy decay exist. The model assumes eligible offers stay actionable even if the shipment has already moved. The premium expiration column counts originally eligible orders losing that option by decision time, including unselected orders.

|Interval|Premium expirations|Expected policy attempts|Severe selected|Nominal savings|Greedy savings|Paced savings|
|---|---:|---:|---:|---:|---:|---:|
|Immediate|0|1613|301|1560.8|1560.8|n/a|
|Hourly|2324|1613|306|1628.6|1626.4|1454.4|
|Six hours|2358|1613|327|1765.8|1798.8|2025.4|
|Day close|2363|1610|411|2140.6|2102.6|2144.6|

Larger batches let more orders compete before resources run out. The daily close has little wait for late bookings. Phase 7's extra 24 hours after day close was a different delay. This table does not show that waiting an extra day helps. Midnight bookings can also be decided at time zero, explaining small differences between paced and unpaced daily runs.

Pacing limits cumulative slots and fee authority to the ceiling of each daily allowance times the elapsed fraction. Earlier unused resources remain available. At six hours this used 1,525 slots versus 1,613 and added 259.6 nominal units (paired interval -15.82 to 531.61). Hourly pacing instead lost 174.2 relative to unpaced. Reserving resources can strand capacity when valuable offers arrive early. The paced six-hour policy still lost 2,645.8 at half success. This is an allocation sensitivity study, with no validated production cadence.
