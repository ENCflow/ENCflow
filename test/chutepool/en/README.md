# test/chutepool — Supercritical flow falling into a pool after a drop (the pool discharge matches the inflow and does not oscillate)

> English mirror of test/chutepool/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check covers a steep channel where fast flow (supercritical flow) that has fallen down a drop turns and falls into
a deep pool. Directly ahead of the flow in the cell below the drop there is a slope cell higher than the water level. The
rule under test is the part of the cap on the edge depth toward higher ground by the energy head (`f_dry_head_cap` of
`&list_enc`; [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md)) that
counts supercritical incoming flow by the specific energy of critical flow at the same discharge. The check confirms that
the discharge at a transect in the pool matches the given inflow and does not oscillate.

In all three configurations, the discharge at the transect over the last 5 minutes is within −0.15 to −0.13 % of the
given 5,000 m³/s, and the largest deviation from the 1-minute moving average after 45 minutes is 38 m³/s (2), 4 m³/s
(3) and 1 m³/s (default set) (allowed 80 m³/s). The slope cell ahead stays dry. The velocity head of the flow below the
drop (12 m) exceeds the height of the slope (8.6 m above the water level), but 3 counts only 5.2 m, the specific energy
of critical flow minus the depth.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, around the drop, inflow, profile of the main channel](figs/setup.webp)

**Figure 1** Setup. (a) Plan of the area cut out from the terrain of test/chichibu. Blue outlines are cells of the
channel mask, dots are probes, and the thick line is the transect in the pool. (b) Ground of the cells around the drop.
The main channel falls east down the drop, turns north-east at once and enters the pool. Directly ahead of the flow in
the cell below the drop (probe 1) is a slope cell higher than the water level (probe 2). (c) Inflow discharge. (d)
Ground along the main path (the line of the channel mask).

| Item | Value |
|---|---|
| Terrain | 32 × 21 cells cut out of the data of [test/chichibu](../../chichibu/en/README.md) (100 m grid, depression-filled elevation `Chichibu_100m_filled2`), columns 285 to 316 and rows 194 to 214 |
| Roughness | slopes 0.15, channel-mask cells 0.02 (the same as test/chichibu) |
| Inflow | a source in the channel cell at the west end of the cut-out, (285, 200): raised to 2,500 m³/s in 5 minutes and held until 40 minutes, raised over 150 minutes to 5,000 m³/s and held for 20 minutes (210 minutes in all) |
| Downstream end | free outflow at the north edge (the outlet of the main channel) |
| Time step | 2.5 s |
| Records | every 10 s. Probe 1 = the channel cell below the drop (293, 208), 2 = the slope cell ahead of it (294, 208), 3 = the pool entrance (294, 207), 4 = the cell of the transect in the pool (296, 206). The transect is rows 204 to 207 of column 296 in the pool (the same position as transect 3 of test/chichibu) |

Cell numbers are (column, row) of the original grid, with rows counted from the north.

| Place | Cell | Ground (m) |
|---|---|---|
| Top of the drop | (292, 208) | 393.1 |
| Below the drop (the flow enters eastward and turns north-east) | (293, 208) | 380.1 |
| Slope directly ahead of the flow in the cell below the drop | (294, 208) | 391.3 |
| Pool entrance | (294, 207) | 370.5 |
| Pool (6 to 13 m deep at 5,000 m³/s) | (296, 206) to (309, 204) | 369.0 to 360.4 |
| Drop at the pool outlet | (309, 203) to (309, 201) | 360.4 → 348.5 |

| Configuration | `f_dry_head_cap` | `f_advection_donor`, `_bend`, `_lateral` |
|---|---:|---|
| c2 | 2 | 3, 1, 1 |
| c3 | 3 | 3, 1, 1 |
| c4 | 4 | 4, 2, 2 (default set) |

The parameters are in `param_<configuration>.txt`. Every configuration sets all four switches of the advection rules
explicitly (none relies on the defaults).

## Theory

**Specific energy and critical flow.** The specific energy $`E`$ of a flow with unit discharge $`q`$ and depth $`h`$ is
given below. For the same $`q`$, the depth at which $`E`$ is smallest is the critical depth $`h_c`$, and its specific
energy is $`E_c`$[^chow59].

```math
E = h + \frac{q^2}{2 g h^2},
\qquad
h_c = \left(\frac{q^2}{g}\right)^{1/3},
\qquad
E_c = \frac{3}{2}\,h_c
```

**How high the flow can climb the slope ahead.** Flow can climb higher ground directly ahead by its velocity head
(Bernoulli[^chow59]). When 4,000 m³/s is given (130 minutes), the flow in the cell below the drop is 2.6 m deep at
15 m/s (Froude number 3.0), and its velocity head is 12 m. The ground of the slope cell ahead is 8.6 m above the water
level of this cell, so counting the velocity head as it is would let water climb the slope.

**The height counted by 3 and 4.** The cap of 3 counts the velocity head $`v_a`$ of the flow entering the sender cell
along the same line (§3 of the [guide](../../../docs/en/users_guide/dry_head_cap.md)). If the speed of the incoming flow
$`u_a`$ (the unit discharge of the edge one step upstream divided by the depth of the sender $`h_s`$) is supercritical,
it takes not the velocity head itself but the specific energy of critical flow at the same discharge minus the depth of
the sender.

```math
v_a = \frac{3}{2}\,h_c - h_s
\qquad
\left(u_a^2 > g\,h_s\right)
```

In the cell below the drop, a unit discharge of 37 m²/s gives $`h_c`$ = 5.2 m and $`E_c`$ = 7.8 m, so $`v_a`$ = 7.8 −
2.6 = 5.2 m. It does not reach the 8.6 m height of the slope, so the edge to the slope stays closed. 4 further limits
$`u_a`$ from above by the component, along the edge, of the mean velocity of the sender cell (§4.1 of the guide). These
rules are specific to ENCflow (§1 of the guide).

**Why the specific energy of critical flow.** For the same discharge, the slope of the specific energy with respect to
the depth is $`1 - \mathrm{Fr}^2`$, −8 at a Froude number of 3. In supercritical flow, a slight rise of the depth lowers
the velocity head a lot.

```math
\frac{\partial E}{\partial h} = 1 - \frac{q^2}{g h^3} = 1 - \mathrm{Fr}^2
```

Counting the velocity head as it is makes the amount of water climbing the slope change a lot with slight changes of the
depth in the cell below the drop; the water that goes round the slope into the pool then rises and falls, and the pool
discharge oscillates. The specific energy of critical flow depends only on the discharge, so the counted height does not
change when the depth changes.

## Pass criteria

$`Q_i`$ is the 10-second value of the discharge at the transect in the pool, and $`Q_0`$ = 5,000 m³/s is the upper value
of the given discharge. Items 1 and 2 are judged for all three configurations.

**1. Mass balance.** $`\overline{Q}`$ is the mean over the last 5 minutes (205 to 210 minutes).

```math
\left\lvert \frac{\overline{Q}}{Q_0} - 1 \right\rvert < 0.01
```

**2. The pool discharge does not oscillate.** After 45 minutes, the largest deviation of the 10-second values from the
7-point (1-minute) moving average, 3 points on each side, is below 80 m³/s, and there are no successive reversals (two
10-second changes $`\Delta_i = Q_i - Q_{i-1}`$ in a row that change sign, both larger than 20 m³/s).

```math
\max_i \left\lvert Q_i - \frac{1}{7}\sum_{m=-3}^{3} Q_{i+m} \right\rvert < 80\ \mathrm{m^3/s},
\qquad
\#\left\{ i : \Delta_{i-1}\,\Delta_i < 0,\ \min\left(\lvert \Delta_{i-1} \rvert, \lvert \Delta_i \rvert\right) > 20\ \mathrm{m^3/s} \right\} = 0
```

**3. Recorded: the largest depth over the run in the slope cell ahead (probe 2).** Not judged.

## Results

All three configurations pass (`=== chutepool verification PASS ===`).

| Configuration | Discharge over the last 5 minutes | Largest deviation from the 1-minute moving average | Successive reversals | Largest depth in the slope cell |
|---|---:|---:|---:|---:|
| c2 | 4,993.5 m³/s (−0.13 %) | 38 m³/s (128.0 min) | 0 | 0.00 m |
| c3 | 4,992.4 m³/s (−0.15 %) | 4 m³/s (80.7 min) | 0 | 0.00 m |
| c4 | 4,993.6 m³/s (−0.13 %) | 1 m³/s (182.3 min) | 0 | 0.00 m |

![Results: transect discharge, deviation, heads below the drop, profile of the water level](figs/result.webp)

**Figure 2** (a) Discharge at the transect in the pool and the discharge given at the upstream end. (b) Deviation of
item 2; the grey band is the allowed range. (c) In the cell below the drop: the velocity head, the height counted by 3
(computed from the unit discharge of the cell), and the ground of the slope ahead minus the water level (c3). While the
height counted by 3 is below the height of the slope, the edge to the slope is closed. (d) Profile of the water level
along the main path at 210 minutes.

**None of the three configurations lets water climb the slope ahead, which is higher than the water level.** The depth
in the slope cell is 0.00 m throughout. The transect discharge follows the rise of the given discharge about 8 minutes
behind (it reaches 4,000 m³/s at 138 minutes; the difference is stored in the pool).

**The height counted by 3 stays below the height of the slope** (Figure 2 (c)). In c3, the velocity head in the cell
below the drop exceeds the height of the slope (ground minus level) from 23 minutes on and reaches 13.2 m at 210 minutes
(the slope is then 8.1 m high), but the height counted by 3 is at most 6.0 m. In c4 it is at most 6.3 m.

**The oscillation is small, and there are slow dips.** The largest deviation from the 1-minute moving average is 38 m³/s
for c2 (128 minutes), and 4 and 1 m³/s for c3 and c4. The transect discharge dips once and recovers while the given
discharge is rising (c2 by about 60 m³/s at 78 and 130 minutes, c3 by 38 m³/s at 81 minutes, c4 by 38 m³/s at 39
minutes). Item 2 does not look at dips longer than one minute. Their cause has not been investigated.

**The pool level differs between the sets.** At 210 minutes, the level is 4.1 m lower for c4 than for c2 and c3 in the
pool entrance cell (294, 207), and 1.5 to 2.6 m lower in the middle of the pool (2,800 to 3,200 m along the main path).
In c4 the flow that has fallen down the drop enters the pool while still fast. From the transect cell (296, 206) to
2,500 m along the path, the three configurations differ by at most 0.4 m (1.2 m in (295, 207) just upstream).

**Counting the velocity head as it is makes the pool discharge keep oscillating** (a computation that `Run.sh` does
not run; developer.md §110.26 and §110.30). With a 3 that counts the velocity head of supercritical incoming flow as it
is, the pool discharge keeps oscillating with a period of about 1 minute while the given discharge is between 2,600 and
4,300 m³/s (46 to 146 minutes). The largest deviation from the 1-minute moving average is 323 m³/s, there are 121
successive reversals, and the largest depth in the slope cell is 1.93 m.

## Limitations

- This check cuts out a single place of real terrain. Item 2 means "no oscillation with this terrain and this way of
  raising the discharge", not that there is no oscillation elsewhere.
- Item 2 looks at deviations from the 1-minute moving average, so it does not see dips of the discharge longer than one
  minute (such as the roughly 60 m³/s of c2).
- The roughness of 0.02 for channel-mask cells is small for a mountain stream with a series of drops, and the velocity
  (15 m/s) comes out larger than in reality. The oscillation when the velocity head is counted as it is depends on the
  size of the velocity head this velocity produces.
- The hydraulic jump, air entrainment and run-up on the slope ahead when the flow falls into the pool cannot be
  represented by depth-averaged equations. 3 and 4 lean toward counting the height that supercritical flow climbs on the
  slope ahead lower than the actual velocity head (up to the specific energy of critical flow at the same discharge).
- The level at the pool entrance and in the pool differs by up to 4 m between the sets (lower for c4). There is no
  theory or observation to compare with, and it is not judged.
- The terrain is depression-filled elevation, and the first 1.3 km from the upstream end is flat (14 m deep at
  5,000 m³/s). The pool also includes areas that became flat by filling.

## How to run

```
make
./Run.sh            # serial (3 configurations, about 10 seconds)
./Run_MPI.sh 2      # MPI (for np = 2 and 4, a band boundary runs along the north end of the pool)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. Pass or fail is decided by `Check_chutepool.py`. `Run.sh` first cuts the
terrain out of the data of test/chichibu with `make_chutepool.py` (`cp_z.txt`, `cp_rw.txt`, `cp_mask.txt`) and then
computes. `Run_MPI.sh N` runs the same three configurations with N ranks and applies the same checks. The cut-out has 21
rows (the pool is in rows 11 to 15), and for np = 2 and 4 a band boundary runs along the north end of the pool (between
rows 10 and 12).

| File | Contents |
|---|---|
| `make_chutepool.py` | cuts the data of test/chichibu and holds the constants; shares them with `Check_chutepool.py` and `Fig.py` |
| `param_c2.txt`, `param_c3.txt`, `param_c4.txt` | parameters of the three configurations |
| `Run.sh`, `Run_MPI.sh` | cut out the terrain, run the three configurations, judge |
| `Check_chutepool.py` | items 1 and 2 and the recorded item 3 |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | results: records every 10 s in `fluxes/` and `probes/`, depth at 210 minutes in `H0001.txt` |

## Related documents

- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) — the formula of 3 and
  how supercritical incoming flow is counted (§3), 4 (§4.1)
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the three switches of the advection term used
  together with the cap
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — parameters of `&list_enc`
- developer.md §110.24 (3), §110.26 (the oscillation when the velocity head is counted as it is), §110.30 (supercritical
  incoming flow counted up to the specific energy of critical flow)
- [test/chichibu](../../chichibu/en/README.md) — the terrain the area is cut from (the origin of the elevation data is
  in [tutorials/chichibu](../../../tutorials/chichibu/en/README.md))
- [test/bankspill](../../bankspill/en/README.md) — onset of spilling from a subcritical channel into a hollow in the bank
- [test/cascade](../../cascade/en/README.md) — in a steep channel with a series of drops, the flow head does not exceed
  the level at the upstream end

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (specific energy and critical flow, the Bernoulli relation)
