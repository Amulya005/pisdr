# When should dispatch wait?

A shipment can be almost certain to arrive late and still be a poor use of an intervention slot. PISDR asks two questions. How much delay is recoverable, and what other opportunity disappears when we act?

**Start with the dashboard.** Open Recovery planner and compare the timeline policies. In the normal synthetic scenario, maximizing current net value spends 35 of 36 units by noon. Requiring two units of gain keeps 21 available. Later bookings lift simulated value from 11.96 to 16.992. This explains the mechanism but says nothing about its frequency.

**Try to disprove the story.** On 270 previously inspected DataCo days, the same two-unit threshold performed poorly. It earned 815.6 simulated units versus 1,765.8 for sequential net. A stronger simple comparator released slots and budget in proportion to elapsed time. I tested whether the last 14 days of forecast opportunities could price remaining inventory more accurately.

**Compare decisions under equal constraints.** A small dynamic program traded each current action against an empirical estimate of later opportunities. On 15,396 orders, it earned 2,080.2 units versus 2,025.4 for pacing. The adjusted interval for the difference ran from −258.45 to 355.51. Forecasting caught more severe shipments overall, yet pacing caught 112 severe late arrivals versus 58. Both lost value when effectiveness halved.

**Decision.** Keep pacing as the simple nominal reference. Do not automate spending on this evidence. The next investment is a controlled pilot that measures real rescue costs and delivery outcomes. More model complexity does little to resolve that missing information.

[Protocol](adaptive_protocol.md) · [Results](../reports/adaptive_allocation_research.md) · [Pilot](../reports/operational_pilot_design.md) · [Reproduction](../README.md)
