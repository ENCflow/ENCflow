# test/bankspill — Spilling into a hollow in the bank (independent of the time step, and never above the upstream energy head)

> English mirror of test/bankspill/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check looks at what happens when the channel water level rises slowly and water starts to spill into a low bank
cell next to the channel (a hollow in the bank). The rule under test caps the edge depth toward higher ground by the
energy head (`f_dry_head_cap` of `&list_enc`;
[The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md)). For a hollow beside a
straight reach and a hollow on the outside of a bend, directly ahead of the flow, it confirms that the onset of spilling
does not depend on the time step, that water does not rush in at once when the edge opens, and that the level in the
hollow does not exceed the upstream energy head.

With the default set of four values and with `f_dry_head_cap = 3`, the level at the onset of spilling into the hollow
ahead of the flow is the same within 0.002 m for time steps of 6 s and 1.5 s. The depth rises by 0.08 m in the minute
the edge opens (allowed 0.15 m), and the level in the hollow stays 0.55 m below the upstream energy head. With
`f_dry_head_cap = 2`, the onset level differs by 0.137 m and 5 minutes between the time steps, 0.52 to 0.90 m of water
enters in the minute the edge opens, and the level in the hollow exceeds the energy head by 0.18 to 0.19 m (recorded as
the limits of 2, not judged).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, close-up of the bend, cross-section, discharge](figs/setup.webp)

**Figure 1** Setup. (a) Plan (the vertical scale is stretched 2×). A one-cell-wide channel flows east, shifts one row to
the south-east at column 31, and flows east again. Only two cells of the terrace are hollows S and H at bed + 7.2 m.
Dots are probes and the thick line is the downstream transect. (b) Close-up of the bend. H is the east neighbour of the
channel cell before the bend, directly ahead of the flow from upstream, and it also touches the channel cells after the
bend. Once water enters, it becomes a shortcut across the bend (orange). (c) Cross-section through S (column 15). While
the discharge rises and falls, the uniform-flow level crosses the ground of the hollow from below to above and back.
(d) Normal depth of the discharge at the upstream end.

Cells are written as (column, row), with rows counted from the north.

| Item | Value |
|---|---|
| Domain | 12 km × 1.6 km (60 × 8 cells, Δx = Δy = 200 m) |
| Channel | one cell wide, slope 0.0015 (higher in the west), n = 0.03. Row 4 for columns 1 to 30, then diagonally to row 5 at column 31, up to column 60 |
| Terrace | bed + 25 m (water does not climb it) |
| Hollow S | (15, 3), the north neighbour of the channel cell (15, 4) on the straight reach. Ground at bed + 7.2 m. The flow is parallel to the bank |
| Hollow H | (31, 4), the east neighbour of the channel cell (30, 4) before the bend. Ground at bed + 7.2 m. It also touches the channel cells (31, 5) and (32, 5) after the bend |
| Inflow | a source in the upstream cell (1, 4): 4,030 m³/s (normal depth 5.2 m) for a 60-minute spin-up, raised over 100 minutes to 7,921 m³/s (7.8 m), held for 20 minutes, lowered back over 100 minutes and held for 20 minutes (300 minutes in all) |
| Flow | subcritical, velocity 3.9 to 5.1 m/s (velocity head 0.8 to 1.3 m, Froude number 0.54 to 0.58) |
| Downstream end | free outflow at the east edge |
| Initial state | everything dry. The wet configurations put a 0.05 m³/s source in each of hollows S and H, wetting them with a 3.5 mm film |
| Records | every minute. Probes 1 to 3 = the channel cell diagonally upstream of S (14, 4), the channel cell beside S (15, 4), and S. Probes 4 to 6 = the channel cell before H (30, 4), H, and the channel cell after the bend (31, 5). The transect is rows 4 to 6 of column 50 |

| Configuration | Hollow | Time step | `f_dry_head_cap` | `f_advection_donor`, `_bend`, `_lateral` |
|---|---|---|---:|---|
| `wet_dt6`, `wet_dt15`, `dry_dt6`, `dry_dt15` | wet, dry | 6 s (dt6), 1.5 s (dt15) | 2 | 3, 1, 1 |
| `c3_` + the same four | same | same | 3 | 3, 1, 1 |
| `c4_` + the same four | same | same | 4 | 4, 2, 2 |

The parameters are in `param_<configuration>.txt`, and `make_bankspill.py` writes the ground `bs_z.txt`. Every
configuration sets all four switches of the advection rules explicitly (none relies on the defaults). The four values of
`c4_` are the default set. 2 is run with the same 3, 1, 1 as 3 (the set used while 2 was the default was 3, 1, 0; §7 of
the [guide](../../../docs/en/users_guide/dry_head_cap.md)).

## Theory

**Uniform flow.** The uniform flow of the one-cell-wide channel is the unit-width Manning formula multiplied by the grid
spacing (no wall friction)[^chow59]. A normal depth $`h_n`$ of 5.2 m gives 4,030 m³/s, 7.8 m gives 7,921 m³/s, and the
height of the hollow ground, 7.2 m, gives 6,932 m³/s.

```math
Q = \Delta x\,\frac{h_n^{5/3}\,S_0^{1/2}}{n}
```

**Flow parallel to the bank (S).** With no velocity component toward the bank, water should start to spill when the
level $`\eta`$ of the neighbouring channel cell reaches the ground $`z_p`$ of the hollow. The neighbouring channel cell
is the diagonal neighbour upstream, (14, 4), whose level is 0.3 m higher than the cell beside the hollow because of the
bed slope.

```math
\eta - z_p \approx 0
```

**Flow ahead (H).** Water can climb a bank directly ahead of the flow by its velocity head. The upper limit is the
upstream energy head $`E`$ (the stagnation level; Bernoulli[^chow59]). Water should not enter before $`E`$ reaches the
ground of the hollow, and once it enters, the level in the hollow should not exceed $`E`$. $`\eta`$ and $`(u, v)`$ are
the level and velocity of the channel cell (30, 4) before the bend, and $`h_p`$ is the depth in the hollow.

```math
E = \eta + \frac{u^2 + v^2}{2g},
\qquad
z_p + h_p \le E
```

**The discrete rule.** The cap limits the edge depth $`h_e`$ from the sender (the channel) to the receiver (the hollow)
to the amount by which the energy head of the sender exceeds the ground of the receiver. All of these rules are specific
to ENCflow (§1 of the [guide](../../../docs/en/users_guide/dry_head_cap.md)). The formula of 3 is below. 4 limits the
speed of the incoming flow from above by the component, along the edge, of the mean velocity of the sender cell (§3 and
§4.1 of the guide).

```math
h_e \le \max(w\,h_\mathrm{harm},\ \sigma + v_h,\ 0),
\qquad
v_h = \max\!\left(\frac{u_n^2}{2g},\ v_a\right)
```

$`\sigma`$ is the level of the sender minus the ground of the receiver. It is the same quantity as in flood models that
take the flow depth between cells as the higher water level minus the higher bed level[^bates10]. $`u_n`$ is the
velocity on this edge, $`v_a`$ is the velocity head of the flow entering the sender along the same line (for
supercritical flow, up to the specific energy of critical flow at the same discharge), $`h_\mathrm{harm}`$ is the
harmonic mean of the depths on the two sides, and $`w = \min(\max(\sigma/h_r, 0), 1)`$ ($`h_r`$ is the depth of the
receiver).

**Why 2 depends on the time step.** 2 takes the velocity head only from the velocity on this edge, $`u_n^2/2g`$. The
velocity on an edge closed by the cap is reset to 0 every step, so whether the edge opens is decided by the velocity the
edge gains in one step, which depends on the time step. The transition at the threshold of the cap toward a wet receiver
(its width is proportional to the time step; [test/bankcap](../../bankcap/en/README.md)) acts in the same direction. In
addition, the condition for opening (the velocity head while the edge velocity is almost 0) disagrees with the level
reached after opening (close to the upstream energy head), so water rushes in at the moment the edge opens. 3 and 4 use
the velocity head of the incoming flow, $`v_a`$, which has a value even when the edge is closed. Water therefore starts to
enter shallowly when the energy head reaches the ground and increases continuously with the level (§3 of the guide).

## Pass criteria

$`\eta_1`$ and $`\eta_4`$ are the levels at probes 1 and 4, $`E_4`$ is the energy head at probe 4 (the formula above),
and $`h_p`$ is the depth in the hollow (probes 3 and 5). The onset record $`k`$ is the first record (every minute) after
60 minutes in which the depth in the hollow exceeds the film $`h_f`$ at the end of the spin-up (mean of 40 to 60 minutes)
by 1 cm. Levels and energy heads are taken at the record just before, $`k-1`$. The subscripts 6 and 1.5 are the time step
(s); time steps are compared within the wet pair and within the dry pair. Items 1 to 5 are judged for every set; items 6
to 8 are judged for 3 and 4 and recorded for 2 (the limits of 2).

```math
h_p^{(k)} > h_f + 0.01\ \mathrm{m}
```

**1. The channel is in uniform flow at the end of the spin-up.** $`h`$ is the depth at probe 2 at 60 minutes.

```math
\max \left\lvert \frac{h}{5.2\ \mathrm{m}} - 1 \right\rvert < 0.01
```

**2 and 3. S starts to spill when the level reaches the ground, independently of the time step.** $`t_k`$ is the time
of the onset.

```math
\left\lvert \eta_1^{(k-1)} - z_p \right\rvert < 0.15\ \mathrm{m},
\qquad
\left\lvert \eta_{1,6}^{(k-1)} - \eta_{1,1.5}^{(k-1)} \right\rvert < 0.02\ \mathrm{m},
\qquad
\left\lvert t_{k,6} - t_{k,1.5} \right\rvert \le 1\ \mathrm{min}
```

**4 and 5. Water does not enter H before the energy head reaches the ground, and the depth after opening does not
depend on the time step.** Item 5 uses the records every minute from 140 minutes to 200 minutes, 20 minutes after the
discharge starts to fall.

```math
E_4^{(k-1)} - z_p > -0.02\ \mathrm{m},
\qquad
\max_{140 \le t \le 200} \left\lvert h_{p,6}(t) - h_{p,1.5}(t) \right\rvert < 0.02\ \mathrm{m}
```

**6. The onset at H does not depend on the time step** (judged for 3 and 4).

```math
\left\lvert \eta_{4,6}^{(k-1)} - \eta_{4,1.5}^{(k-1)} \right\rvert < 0.02\ \mathrm{m},
\qquad
\left\lvert t_{k,6} - t_{k,1.5} \right\rvert \le 1\ \mathrm{min}
```

**7 and 8. Water does not rush into H, and the level in the hollow does not exceed the energy head** (judged for 3 and
4). Item 7 is the largest rise of the depth in one minute from the onset to the end. Item 8 uses the records from the
opening until the discharge starts to fall at 180 minutes in which the depth in the hollow is at least 1 cm above the
film.

```math
\max_{m \ge k} \left(h_p^{(m)} - h_p^{(m-1)}\right) < 0.15\ \mathrm{m},
\qquad
\max_{m \ge k,\ t_m \le 180} \left(z_p + h_p^{(m)} - E_4^{(m)}\right) < 0.02\ \mathrm{m}
```

The roughness of the discharge $`Q`$ at the downstream transect over one minute (the largest second difference after
65 minutes) is only recorded, for every set.

```math
\max_m \left\lvert Q^{(m+1)} - 2\,Q^{(m)} + Q^{(m-1)} \right\rvert
```

## Results

All 12 configurations run to the end, and every judged item passes (`=== bankspill verification PASS ===`).

| Item | 2 | 3 | 4 | Allowed |
|---|---|---|---|---|
| 1. Largest relative difference from the normal depth | 1.2e-3 | 1.2e-3 | 1.3e-3 | < 0.01 |
| 2. Level at the onset at S (from the ground) | +0.022 to +0.051 m | +0.080 to +0.107 m | +0.085 to +0.112 m | ±0.15 m |
| 3. Difference at S between time steps | 0.003 m, 0 min | 0.001 m, 0 min | 0.002 m, 0 min | < 0.02 m, ≤ 1 min |
| 4. Smallest energy head at the onset at H (from the ground) | +1.001 m | +0.667 m | +0.708 m | > −0.02 m |
| 5. Difference in the depth in H after opening between time steps | 0.002 m | 0.002 m | 0.002 m | < 0.02 m |
| 6. Difference at H between time steps | 0.137 m, 5 min (recorded) | 0.001 m, 0 min | 0.002 m, 0 min | < 0.02 m, ≤ 1 min |
| 7. Largest rise of the depth in H in one minute | 0.90 m (recorded) | 0.08 m | 0.08 m | < 0.15 m |
| 8. Largest level in the hollow minus the energy head | +0.19 m (recorded) | −0.55 m | −0.55 m | < 0.02 m |

![Results: level in hollow H and the upstream energy head](figs/result.webp)

**Figure 2** Level in hollow H (from its ground) and the level and energy head of the channel cell before the bend
(wet hollow). Dots are the onset records, and yellow marks the period of held discharge. (a) With 2, water does not enter
for about 30 minutes after the energy head passes the ground, then the edge opens at once, at 116 minutes with a time
step of 6 s and at 121 minutes with 1.5 s. (b) 3 and (c) 4 start to fill shallowly at 95 minutes, and the two lines for
the two time steps overlap. The dotted line is the energy head counted with only the eastward velocity component (for
reference).

![Results: the judged quantities](figs/result_items.webp)

**Figure 3** The judged quantities (12 configurations). Grey bands are the allowed ranges and open markers are recorded
values (not judged). (a) Item 2. (b) Level of item 6 (the numbers are the larger of the differences between 6 s and
1.5 s). (c) Item 4. (d) Item 7. (e) Item 8. (f) Roughness of the downstream discharge over one minute.

| Configuration | S: time | S: level | H: time | H: level | H: energy head | H: rise in 1 min | H: level − energy head | Downstream roughness |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `wet_dt6` | 132 min | +0.022 m | 116 min | −0.162 m | +1.001 m | 0.640 m | +0.179 m | 245 m³/s |
| `wet_dt15` | 132 min | +0.025 m | 121 min | −0.025 m | +1.172 m | 0.530 m | +0.188 m | 162 m³/s |
| `dry_dt6` | 133 min | +0.050 m | 120 min | −0.051 m | +1.344 m | 0.904 m | +0.177 m | 187 m³/s |
| `dry_dt15` | 133 min | +0.051 m | 121 min | −0.025 m | +1.172 m | 0.517 m | +0.187 m | 112 m³/s |
| `c3_wet_dt6` | 134 min | +0.082 m | 95 min | −0.755 m | +0.681 m | 0.076 m | −0.555 m | 24 m³/s |
| `c3_wet_dt15` | 134 min | +0.080 m | 95 min | −0.756 m | +0.667 m | 0.075 m | −0.554 m | 19 m³/s |
| `c3_dry_dt6` | 135 min | +0.107 m | 95 min | −0.755 m | +0.683 m | 0.077 m | −0.555 m | 24 m³/s |
| `c3_dry_dt15` | 135 min | +0.105 m | 95 min | −0.756 m | +0.668 m | 0.077 m | −0.554 m | 20 m³/s |
| `c4_wet_dt6` | 134 min | +0.086 m | 95 min | −0.736 m | +0.719 m | 0.077 m | −0.555 m | 28 m³/s |
| `c4_wet_dt15` | 134 min | +0.085 m | 95 min | −0.738 m | +0.708 m | 0.076 m | −0.554 m | 20 m³/s |
| `c4_dry_dt6` | 135 min | +0.112 m | 95 min | −0.737 m | +0.720 m | 0.078 m | −0.556 m | 28 m³/s |
| `c4_dry_dt15` | 135 min | +0.110 m | 95 min | −0.738 m | +0.709 m | 0.078 m | −0.555 m | 20 m³/s |

Levels and energy heads are heights above the ground of the hollow at the record just before the onset.

**With 2, the hollow ahead of the flow opens earlier for a larger time step.** The wet hollow opens at 116 minutes with
6 s, while the upstream level is still 0.16 m below its ground, and at 121 minutes with 1.5 s, 0.03 m below. For about
30 minutes before opening, no water enters even though the upstream energy head is 1.0 to 1.3 m above the ground.

**With 2, water rushes in at the moment the edge opens.** 0.52 to 0.90 m enters in one minute (20,000 to 40,000 m³ in a
200 m cell), and the downstream discharge shows a roughness of 112 to 245 m³/s over one minute. After opening, the level
in the hollow exceeds the upstream energy head by 0.18 to 0.19 m. This goes with the edge depth becoming the mean of the
deep channel and the shallow hollow, which lets a large flow take the shortcut through the hollow.

**3 and 4 start to fill shallowly, independently of the time step and of whether the hollow is wet.** The edge opens at
95 minutes, while the upstream level is 0.74 to 0.76 m below the ground of the hollow, with differences within 0.002 m
and 0 minutes. The depth rises by at most 0.08 m in one minute and increases continuously with the level, and the
roughness of the downstream discharge is 1/6 to 1/10 of that of 2 in the same configuration. The level in the hollow
stays 0.55 m below the upstream energy head. 4 gives almost the same values as 3 (it opens at a level 0.02 m higher).
The cap of 4 limits the speed of the incoming flow from above by the component, along the edge, of the mean velocity of
the sender cell; for the flow in this check (subcritical, along the channel), that gives the same speed as 3.

**Item 4 counts the energy head with the magnitude of the velocity.** Probe 4 is just before the bend, where the flow
starts to turn south-east, so the velocity has a north-south component (at 82 minutes, 3.8 m/s east-west and 1.9 m/s
north-south). The energy head counted with the magnitude of the velocity reaches the ground of the hollow at 87 minutes,
and at 94 minutes, just before 3 and 4 start to spill, it is 0.67 to 0.72 m above the ground. $`\eta + u^2/2g`$ counted
with only the eastward component (the dotted line in Figure 2) first exceeds the ground in the record at 93 minutes, and
the hollows of 3 and 4 hold 3 to 9 mm of new water in the next record at 94 minutes. Item 4 looks only at the side "no
water before the head reaches the ground", so counting with the magnitude of the velocity is the looser test.

**S starts to spill when the level reaches the ground, for every set.** The depth in the hollow rises by 1 cm in the
record after the one in which the neighbouring channel level is 0.02 to 0.11 m above the ground of the hollow. The
channel level rises by about 0.025 m per minute, so this value contains the 1 to 4 minutes or so taken to collect 1 cm.
3 and 4 are 2 minutes later than 2, and the dry hollow is 1 minute later than the wet one.

**The level before the bend differs between the sets once the hollow is open.** Before opening (up to 90 minutes), the
three sets differ by at most 0.015 m. After the held discharge (187 minutes), the level is 0.92 m (2), 1.27 m (3) and
1.66 m (4) above the ground of the hollow, which is 0.02, 0.37 and 0.76 m above the uniform-flow level for this
discharge (0.90 m). The largest levels in the hollow also differ: 2.27, 1.88 and 2.08 m.

## Limitations

- How far the water surface rises against the outer bank of a bend (centrifugal force, stagnation) cannot be resolved
  in a one-cell-wide channel. 3 and 4 satisfy only the upper limit (not exceeding the energy head). This check does not
  show that the amount entering the hollow, or the level before the bend (which differs by 0.7 m between the sets), is
  right (there is no theory to compare with).
- Item 4 looks only at the side "no water before the head reaches the ground". How long after that the water starts to
  enter (for 3 and 4, 7 to 8 minutes after the energy head counted with the magnitude of the velocity reaches the ground)
  is not judged.
- The ±0.15 m allowed in item 2 is 6 minutes of level rise at about 0.025 m per minute in this setup, and includes the
  delay due to the records every minute and the 1 cm threshold. With records every minute, the time of the onset is
  resolved to 1 minute.
- Only a one-cell-wide channel and a one-cell hollow are examined. With a subgrid channel (`fn_width`), the transition
  of 2 becomes wider, and there is an example in which water started to enter while the channel level was still 1.1 m
  below the bank (§5.2 of the [guide](../../../docs/en/users_guide/dry_head_cap.md)). That form is not included in this
  check.
- The grid, the way the discharge is raised (3,891 m³/s over 100 minutes) and the height of the hollows are a single
  choice.
- Items 6 to 8 are not judged for the configurations of 2. If one-minute steps matter for reading results computed with
  2, check with half the time step, or compute with the default (the set of four values) or with `f_dry_head_cap = 3`.

## How to run

```
make
./Run.sh            # serial (12 configurations, about 30 seconds)
./Run_MPI.sh 2      # MPI (the boundary between the channel before and after the bend becomes a band boundary)
python3 Fig.py      # draws Figures 1 to 3 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. Pass or fail is decided by `Check_bankspill.py`. `Run_MPI.sh N` runs the same
12 configurations with N ranks and applies the same checks. With np = 2, the boundary between the channel before the
bend (row 4) and after it (row 5) becomes a band boundary, and the diagonal edge of the bend and the edges from hollow H
to the channel after the bend cross it.

| File | Contents |
|---|---|
| `make_bankspill.py` | generates the ground `bs_z.txt` and holds the constants; shares them with `Check_bankspill.py` and `Fig.py` |
| `param_<configuration>.txt` | parameters of the 12 configurations |
| `Run.sh`, `Run_MPI.sh` | generate the ground, run the 12 configurations, judge |
| `Check_bankspill.py` | items 1 to 8 |
| `Fig.py` | Figures 1 to 3 |
| `result_<configuration>/` | results: records every minute of the 6 probes in `probes/` and of the downstream transect in `fluxes/` |

## Related documents

- [The cap on the edge depth toward higher ground](../../../docs/en/users_guide/dry_head_cap.md) — the rules (§3 and
  §4.1), the transition and steps of 2 (§5.2), reproducing earlier results (§7)
- [Advection schemes](../../../docs/en/users_guide/advection.md) §4.4 — the three switches of the advection term used
  together with the cap
- [Shallow water flow computation](../../../docs/en/users_guide/swflow.md) — parameters of `&list_enc`
- [Measurement](../../../docs/en/users_guide/record.md) — probes and flux transects
- developer.md §68.16 (cap toward a dry receiver), §108 (extension to wet receivers and the transition), §110.22 to
  §110.24 (this check and 3), §114 (the change of defaults)
- [test/bankcap](../../bankcap/en/README.md) — with flow parallel to the bank, channel water below the bank does not
  climb onto it; the formula of the transition of 2
- [test/chutepool](../../chutepool/en/README.md), [test/cascade](../../cascade/en/README.md) — how supercritical
  incoming flow is counted, and the limits of 2 in steep channels

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Uniform flow by the Manning formula, and open channels treated with the energy head.)

[^bates10]: Bates, P. D., Horritt, M. S. and Fewtrell, T. J. (2010): A simple inertial formulation of the shallow water equations for efficient two-dimensional flood inundation modelling. *J. Hydrol.*, 387, 33–45. (the flow depth between cells taken as the higher water level minus the higher bed level; the original has not been checked)
