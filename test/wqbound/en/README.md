# test/wqbound — Water-quality ledger for exchanges with the outside, and water-level cells

> English mirror of test/wqbound/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks that the ledger `wq.csv` counts every gram of water-quality (`fn_wq`) mass that leaves or enters the model
through its three paths to the outside — sea cells of the sea mask, open edges and water-level cells (closure). It also
checks that a water-level cell acts as "outside water" for transported substances: mass that flows into it leaves the
model instead of piling up, and water that flows back carries the boundary concentration. It further checks that the
inflow concentration and the boundary concentration of water-level cells enter in the first step of a run and in the first
step after a restart, that a saved and restarted run agrees with the straight run, including a configuration whose stage
is given as a time series, and that a distributed load does not enter sea cells, since sea cells hold no substance. The
ledger columns and the closure formula are in the
[water quality](../../../docs/en/users_guide/wq.md) chapter (Output and monitoring), and the treatment of water-level
cells is in the "water-level cells" section of the
[boundary conditions](../../../docs/en/users_guide/boundary.md) chapter.

In all three configurations the ledger closes on every row within 3e-8 of the inputs (the rounding size of the 8
significant digits printed in the ledger). In the reverse-flow configuration the concentration never exceeds the initial
1 mg/L, and the cell next to the water-level cell reaches the boundary concentration of 0.5 mg/L after the reverse flow.
The mass entering through the inflow equals the sum over all steps including the first. The state of a saved and
restarted run is bit-identical to the straight run, including the reverse-flow configuration restarted while its stage
is rising. In the configuration with a distributed load, the mass entering through the distributed load equals that of
the land cells, leaving out the sea cells.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan and long profile of param.txt, section and forcing of param_rev.txt](figs/setup.webp)

**Figure 1** Setup. (a) Plan of param.txt (colour and contours: ground level). An inflow enters through two cells of the
west edge (rows 4 and 5), and a point source sits at (10, 5). The mass leaves through three paths: the sea cells in the
east column 38, free outflow through the north edge, and the water-level cell (a drain) at (30, 8) in the south row. The
west and south edges are walls. The sea mask covers columns 38 to 40, but `f_masktype = 2` keeps only the one column that
touches land, so columns 39 and 40 are outside the domain. (b) Long profiles of the northern and southern rows of
param.txt. (c) Section of param_rev.txt. The channel is filled with water 1 m deep at 1 mg/L, and the east cell is the
water-level cell. (d) Forcing of param_rev.txt. Clean water is released at the west end from 0 to 60 min, and the stage is
raised from 0 m to 0.5 m between 60 and 90 min.

| Item | param.txt | param_rev.txt |
|---|---|---|
| Domain | 40 × 8 cells (Δx = Δy = 10 m): 37 land columns and 1 column of sea cells | 30 × 1 cells (Δx = Δy = 10 m) |
| Ground | 0.60 m (south row) to 0.67 m (north row) at the west end, falling east at 1/667 (`data_wqbound/z.txt`) | uniform −1 m |
| Roughness n | 0.03 | 0.03 |
| Initial state | dry (no mass) | water level 0 m (depth 1 m), concentration 1 mg/L (`wq_c0`; 3000 g) |
| Inputs | inflow 0.5 m³/s (rows 4 and 5) at the boundary inflow concentration 2 mg/L (`wq_in_conc`); point source 0.1 g/s (`wq_pt_load`) | internal source of clean water, 0.5 m³/s, in the west cell; 0 to 60 min |
| Exits | sea cells (column 38; no tide), free outflow through the north edge (`f_bc_n = 1`), water-level cell (30, 8) (a drain with `stage_eta = −999`) | water-level cell (30, 1) at the east end; stage 0 m, raised to 0.5 m between 60 and 90 min; boundary concentration 0.5 mg/L (`wq_stage_conc`) |
| Duration | 3600 s (Δt = 0.5 s) | 7200 s (Δt = 0.1 s) |
| Output | ledger every 5 min (`dt_recrd`), concentration C every 30 min | ledger every 5 min, concentration C every 10 min (4 decimals) |

The criteria for restart and for the inflow mass (6 and 7) use a time-series copy in addition to param.txt.
`restart_check.sh` makes the time-series copy by rewriting param.txt: the inflow concentration becomes a time series
(`wq_in_series`: 1 mg/L at day 0, 3 mg/L at day 0.04 = 3456 s, linear in between and 3 mg/L afterwards), the stage of the
water-level cell (30, 8) becomes 0.6 m, and its boundary concentration becomes a time series (`wq_stage_series`:
0.5 → 1.5 mg/L at the same times). The stage is above the ground of the neighbouring cells (about 0.17 m), so water keeps
entering from the water-level cell and the boundary concentration affects the concentrations. Both configurations are
run straight for 3600 s, and saved at 1800 s (`f_state_save = 1`) and continued to 3600 s (`f_state_restore = 1`).
param_rev.txt is also used for the restart criterion (6): it is run straight for 5400 s, and saved at 3900 s, while the
stage is rising (stage 0.083 m; 0 m at the start), and continued to 5400 s.

The criterion for the distributed load (8) uses param_map.txt. It adds a distributed load to param.txt (`fn_wq_map`: every
cell of `data_wqbound/loadmap.txt` is 50 kg/ha/day); the layout, inflow, point source, outlets and duration are those of
param.txt.

| Configuration | What it checks | Criteria |
|---|---|---|
| param.txt | the ledger counts all mass leaving through the three paths; each path is active; the inflow mass is the sum over all steps | regression, 1, 2, 6, 7 |
| param_rev.txt | mass that left into the water-level cell does not come back; reverse flow brings water at the boundary concentration; a restart while the stage is changing agrees with the straight run | 1, 3, 4, 5, 6 |
| Time-series copy | with time-series boundary concentrations too, the inflow mass is the sum over all steps and a restart agrees with the straight run | 6, 7 |
| param_map.txt | the distributed load does not enter sea cells and only the land cells receive it; the ledger closes | 1, 8 |

## Theory

**Ledger closure.** The surface mass is the sum over cells of the column mass $`c_q`$ (mass per unit area of the water
column). The transport kernel updates $`c_q`$ with fluxes made of the same edge discharge $`m_e`$ as the continuity
equation times a face concentration $`C_e`$. The ledger adds the very same face masses by destination (into sea cells,
out through open edges, in through open edges).

```math
c_{q,i}^{n+1} = c_{q,i}^{n} - \frac{\Delta t}{A_i} \sum_{e} m_e\,C_e,
\qquad
\Delta O_{\mathrm{sea}} = \Delta t \sum_{e\,:\,i \to \mathrm{sea}} m_e\,C_e
```

Because the same values are added and subtracted, the mass of the whole system closes as below. The closure holds
whatever the accuracy of the transport discretisation; only rounding and the printed digits of the ledger (es15.7,
8 significant digits) remain.

```math
M(t) = M(0) + \sum_k I_k(t) - \sum_k O_k(t),
\qquad
M = \sum_i c_{q,i}\,A_i
```

$`I_k`$ are the cumulative inputs (`in_point_g`, `in_edge_g`, `in_stage_g` and others) and $`O_k`$ the cumulative
outflows and removals (`out_sea_g`, `out_edge_g`, `out_stage_g`, `decay_g` and others). In runs with a building
effective-area ratio or a channel-width factor, the sum for $`M`$ is also multiplied by them (both are 1 in this test).
This way of counting is specific to ENCflow (developer.md §30.9).

**Sea cells and open edges.** Sea cells are excluded from the receivers of transport. Mass crossing a face from land into
a sea cell is taken from the land cell and added nowhere, so it leaves the model ($`O_{\mathrm{sea}}`$). With no tide in
this configuration the sea cells have zero depth, and no water flows from the sea onto land. Mass leaving through an open
edge is $`O_{\mathrm{edge}}`$, and mass entering through the face of an inflow is $`I_{\mathrm{edge}}`$, at the boundary
inflow concentration. Each step enters at the boundary inflow concentration of the time at the start of that step (the
first step included). The expected cumulative input is the sum over the steps ($`N = T/\Delta t = 7200`$). In param.txt,
where the boundary inflow concentration is constant, the sum becomes a product.

```math
I_{\mathrm{edge}} = \sum_{n=0}^{N-1} Q\,C_{\mathrm{in}}(n\,\Delta t)\,\Delta t = Q\,C_{\mathrm{in}}\,T = 0.5 \times 2 \times 3600 = 3600\ \mathrm{g},
\qquad
I_{\mathrm{point}} = L\,T = 0.1 \times 3600 = 360\ \mathrm{g}
```

In the time-series copy the boundary inflow concentration rises linearly from 1 to 3 mg/L between 0 and 3456 s and stays
at 3 mg/L afterwards. The concentrations of the 6913 steps of the rise (n = 0 to 6912) sum to 13826 mg/L and those of the
remaining 287 steps to 861 mg/L, so the expected value is:

```math
I_{\mathrm{edge}} = Q\,\Delta t \sum_{n=0}^{N-1} C_{\mathrm{in}}(n\,\Delta t) = 0.5 \times 0.5 \times (13826 + 861) = 3671.75\ \mathrm{g}
```

**Distributed load and sea cells.** Sea cells of the sea mask hold no substance, so the distributed load is not put into
them (as with the concentration in precipitation and surface buildup; developer.md §30.8 and §187.2). The expected mass
entering through the distributed load is the sum of the unit loads of the land cells (sea mask value 0) times the unit
conversion, the cell area and the duration. In param_map.txt the land cells are 37 columns × 8 rows = 296 cells, each at
50 kg/ha/day.

```math
I_{\mathrm{map}} = \sum_{i \in \mathrm{land}} q_i\,u\,A\,T = 296 \times 50 \times \frac{1000}{10^4 \times 86400} \times 100 \times 3600 = 6166.67\ \mathrm{g}
```

Putting the load into the sea cells too (the 8 cells of column 38) would give 6333.33 g for 304 cells, and the ledger
would not close either: the extra mass is counted as an input but never as stock.

**A water-level cell is outside water.** A water-level cell overwrites its depth with the prescribed stage. To make it
outside water for transported substances too, every step resets the column mass of the water-level cell $`s`$ to the
boundary concentration times its depth and adds the difference to the ledger. This treatment is specific to ENCflow
(developer.md §30.9).

```math
\delta = \left(c_{q,s} - C_b\,h_s\right) A_s,
\qquad
c_{q,s} \leftarrow C_b\,h_s,
\qquad
O_{\mathrm{stage}} \leftarrow O_{\mathrm{stage}} + \max(\delta, 0),
\quad
I_{\mathrm{stage}} \leftarrow I_{\mathrm{stage}} + \max(-\delta, 0)
```

At the drain of param.txt ($`\eta = -999`$ m) $`h_s = 0`$, so everything that flows in leaves as $`O_{\mathrm{stage}}`$ and
nothing comes back. When param_rev.txt raises the stage, the water entering from the water-level cell carries the
boundary concentration $`C_b`$. The current content of the water-level cell, $`C_b h_s A_s`$, is part of the surface mass.

**Upper bound and boundary concentration.** In param_rev.txt only three waters mix: the initial water (1 mg/L), the clean
source water (0) and the water entering from the water-level cell (0.5 mg/L). The default face concentration (link-wise
MUSCL) keeps the face value between the upwind and downwind cell concentrations with the van Leer limiter[^vanleer79]:

```math
C_e = C_{\mathrm{up}} + \tfrac{1}{2}\,\psi(r)\,\left(C_{\mathrm{dn}} - C_{\mathrm{up}}\right),
\qquad
\psi(r) = \frac{r + \left| r \right|}{1 + \left| r \right|},
\qquad
r = \frac{C_{\mathrm{up}} - C_{\mathrm{uu}}}{C_{\mathrm{dn}} - C_{\mathrm{up}}}
```

Since $`0 \le \psi < 2`$, the concentration should stay between 0 and 1 mg/L. If the water-level cell stored the mass
flowing into it and returned it on reverse flow, concentrations above the upper bound of 1 mg/L would appear (criterion 3
catches this error; the value in that case is in developer.md §30.9). Water entering on reverse flow carries $`C_b`$, so
the cell next to the water-level cell reaches $`C_b`$ = 0.5 mg/L once it is filled with that water.

**Restart.** A restarted run continues from the state at the saved time (depths, discharges, column masses, cumulative
ledger and others). As in the straight run, the inflow concentration and the boundary concentration of the water-level
cell enter the first step after the restart with their values at the start of that step (the saved time). The stage to
which the depth of the water-level cell is reset at the start of the restart is also the value of the saved time. The
restarted run computes the same formulas in the same order from the saved state and time, so it should be bit-identical
to the straight run (developer.md §7.4 and §30.11).

| Symbol | Meaning | Unit |
|---|---|---|
| $`c_q`$ | column mass (mass per unit area of the water column) | g/m² |
| $`C`$ | concentration $`c_q/h`$ | mg/L = g/m³ |
| $`h`$ | water depth (rectangular equivalent) | m |
| $`A`$ | cell area (100) | m² |
| $`M`$ | mass of the whole system (sum of `mass_*_g`) | g |
| $`I_k`$, $`O_k`$ | cumulative inputs, and cumulative outflows and removals, in the ledger | g |
| $`m_e`$ | edge discharge (positive out of the cell) | m³/s |
| $`C_e`$ | face concentration of the edge | g/m³ |
| $`C_{\mathrm{up}}`$, $`C_{\mathrm{dn}}`$, $`C_{\mathrm{uu}}`$ | concentrations of the upwind, downwind and next-upwind cells of a link | g/m³ |
| $`\psi`$, $`r`$ | van Leer limiter and ratio of concentration gradients | — |
| $`C_b`$ | boundary concentration of the water-level cell (`wq_stage_conc`) | mg/L |
| $`Q`$, $`C_{\mathrm{in}}`$ | inflow discharge and boundary inflow concentration | m³/s, mg/L |
| $`L`$ | load of the point source | g/s |
| $`I_{\mathrm{map}}`$, $`q_i`$, $`u`$ | cumulative mass entering through the distributed load, unit load of a cell, conversion from kg/ha/day to g/s/m² $`1000/(10^4 \times 86400)`$ | g, kg/ha/day, — |
| $`T`$, $`\Delta t`$ | duration and time step | s |
| $`N`$ | number of steps $`T/\Delta t`$ | — |

## Pass criteria

`Check_wqbound.py` judges criteria 1 to 5, 7 and 8, and `restart_check.sh` judges criterion 6. Every ledger column is the
value in `wq.csv`.

**Regression** (param.txt). `result/Log.txt` and `result/wq.csv` are compared with the reference (`Compare_ref.sh`,
ULP = 0). A byte-identical file passes. Otherwise the numbers are compared one by one, and not even one unit in the last
printed digit is allowed. All columns are compared, including column 4 of Log.txt (the Runge percentage). If param.txt
differs from reference/param.txt, the comparison is reported as impossible.

**1. The ledger closes** (param.txt, param_rev.txt and param_map.txt, every row of wq.csv). The sums run over the 8 input
columns (`in_point_g`, `in_area_g`, `in_map_g`, `in_rain_g`, `in_gwc_g`, `in_bldup_g`, `in_edge_g`, `in_stage_g`), the 5
outflow and removal columns (`decay_g`, `to_gwc_g`, `out_sea_g`, `out_edge_g`, `out_stage_g`) and the 5 mass columns
(`mass_surface_g`, `mass_gw_g`, `mass_pool_g`, `mass_dam_g`, `mass_rs_g`).

```math
\frac{\left| M(0) + \sum_k I_k(t) - \sum_k O_k(t) - M(t) \right|}{\max\left(M(0) + \sum_k I_k(t),\ 1\ \mathrm{g}\right)} \le 10^{-6}
```

**2. Both inputs and all three paths are active** (param.txt, last row).

```math
I_{\mathrm{point}} > 0,\quad I_{\mathrm{edge}} > 0,\quad O_{\mathrm{sea}} > 0,\quad O_{\mathrm{edge}} > 0,\quad O_{\mathrm{stage}} > 0
```

**3. The concentration never exceeds the initial 1 mg/L** (param_rev.txt). All cells of the 13 concentration outputs
written every 10 min (C0000 to C0012) are checked.

```math
\max_{n,\,i} C_i^{(n)} \le 1 \times \left(1 + 10^{-6}\right)\ \mathrm{mg/L}
```

**4. The cell west of the water-level cell reaches the boundary concentration** (param_rev.txt, i = 29 in the last output
C0012).

```math
\left| C_{29} - 0.5 \right| \le 10^{-3}\ \mathrm{mg/L}
```

**5. Mass is exchanged with the water-level cell** (param_rev.txt, last row).

```math
I_{\mathrm{stage}} > 0,\quad O_{\mathrm{stage}} > 0
```

**6. A restart agrees with the straight run** (param.txt, the time-series copy and param_rev.txt). The straight run and
the run saved part way and continued to the same time are compared through the three state files saved at the end
(`state.dat`, `swflow_enc.dat`, `wq.dat`: depths, discharges, column masses, cumulative ledger and others). param.txt and
the time-series copy run straight to 3600 s and are saved at 1800 s; param_rev.txt runs straight to 5400 s and is saved at
3900 s. The criterion passes if all three are byte-identical (`cmp`). If the boundary concentrations of the first step
after the restart are not the values of the saved time, `wq.dat` differs (the water state files agree); if the stage is
not the value of the saved time, all three differ.

**7. The mass entering through the inflow equals the sum over the steps** (straight runs of param.txt and of the
time-series copy, last row).

```math
\frac{\left| I_{\mathrm{edge}} - Q\,\Delta t \sum_{n=0}^{N-1} C_{\mathrm{in}}(n\,\Delta t) \right|}{Q\,\Delta t \sum_{n=0}^{N-1} C_{\mathrm{in}}(n\,\Delta t)} \le 10^{-6},
\qquad
N = 7200
```

The expected values are 3600 g for param.txt and 3671.75 g for the time-series copy (Theory). If the first step entered as
clean water, the value would fall short of the expectation by $`Q\,C_{\mathrm{in}}(0)\,\Delta t`$ (0.5 g, relative
1.4e-4, in param.txt), which criterion 7 catches.

**8. The mass entering through the distributed load equals that of the land cells** (param_map.txt, last row). The land
cells are the cells with value 0 in `data_wqbound/sw.txt`, and the unit loads are read from `data_wqbound/loadmap.txt`.

```math
\frac{\left| I_{\mathrm{map}} - \sum_{i \in \mathrm{land}} q_i\,u\,A\,T \right|}{\sum_{i \in \mathrm{land}} q_i\,u\,A\,T} \le 10^{-6}
```

The expected value is 6166.67 g (Theory). If the distributed load also entered the 8 sea cells, the value would be
6333.33 g (relative 2.7e-2), which criterion 8 catches (the extra mass is never counted as stock, so the ledger would also
fail to close by 1.6e-2, which criterion 1 catches too).

## Results

![Results: ledger time series and closure residual, concentration in the reverse flow](figs/wqbound.webp)

**Figure 2** (a) Ledger of param.txt: cumulative inputs, cumulative outflows through the three paths, and the surface
mass. The dashed line is "initial mass + inputs − outflows" and lies on the surface mass. (b) Relative closure residual
(criterion 1). The grey band is the tolerance (≤ 1e-6). Rows with zero residual are drawn at 3e-12. (c) Concentration
profiles of param_rev.txt (the water-level cell excluded): 60 min is after the push, 80 min during the reverse flow, and
120 min the end. (d) Values of criteria 3 and 4: the largest concentration over the cells and the concentration of the
cell west of the water-level cell (i = 29). The grey bar at the end is the tolerance of criterion 4 (0.5 ± 0.001).
(e) Ledger of param_rev.txt.

| Item | Configuration | Computed | Expected / tolerance | Verdict |
|---|---|---|---|---|
| Regression (Log.txt, wq.csv) | param.txt | identical | ULP = 0 | pass |
| 1. Relative closure residual (max of 13 rows) | param.txt | 2.3e-8 | ≤ 1e-6 | pass |
| 2. Inputs in_point_g, in_edge_g | param.txt | 360.0, 3600.0 g | > 0 (expected 360, 3600 g) | pass |
| 2. Outflows out_sea_g, out_edge_g, out_stage_g | param.txt | 765.1, 364.9, 621.7 g | > 0 | pass |
| 1. Relative closure residual (max of 25 rows) | param_rev.txt | 2.5e-8 | ≤ 1e-6 | pass |
| 3. Largest concentration (13 outputs) | param_rev.txt | 1.0000 mg/L | ≤ 1 × (1 + 1e-6) | pass |
| 4. Final concentration west of the water-level cell | param_rev.txt | 0.5000 mg/L | 0.5 ± 0.001 | pass |
| 5. in_stage_g, out_stage_g | param_rev.txt | 1263.6, 2404.0 g | > 0 | pass |
| 6. Three state files at the end | param.txt, time-series copy (3600 s), param_rev.txt (5400 s) | byte-identical | byte-identical | pass |
| 7. Inflow mass in_edge_g | param.txt | 3600.0 g (relative difference 0) | 3600 g ± relative 1e-6 | pass |
| 7. Inflow mass in_edge_g | time-series copy | 3671.75 g (relative difference 0) | 3671.75 g ± relative 1e-6 | pass |
| 1. Relative closure residual (largest of 13 rows) | param_map.txt | 1.5e-8 | ≤ 1e-6 | pass |
| 8. Distributed-load mass in_map_g | param_map.txt | 6166.67 g (relative difference 5e-9) | 6166.67 g ± relative 1e-6 | pass |

- At the end of param.txt the budget is: inputs 3960.0 g = outflows 1751.8 g (sea 765.1, north edge 364.9, water-level
  cell 621.7) + surface 2208.2 g. Outflow through the north edge starts within the first 5 min (1.2 g), into the
  water-level cell between 20 and 25 min, and into the sea cells between 30 and 35 min. From 45 min the surface mass stays
  nearly constant at 2208 to 2222 g.
- The drain of param.txt is always dry, so nothing comes back from it: `in_stage_g` is 0.
- At the end of param_map.txt the budget is: inputs 10126.7 g (point source 360.0, inflow 3600.0, distributed load
  6166.7) = outflows 6011.6 g (sea 2899.0, north edge 1877.2, water-level cell 1235.4) + surface 4115.0 g.
- In the time-series copy water keeps entering from the water-level cell at its stage of 0.6 m, so `in_stage_g` is 80906 g
  and `out_stage_g` is 0. The surface mass at 3600 s is 6760.6 g.
- In param_rev.txt, the 1850.1 g of `out_stage_g` at 60 min consists of 50 g from the first step, which resets the column
  mass of the water-level cell from the initial 1 mg/L to the boundary 0.5 mg/L (1 m × 100 m² × 0.5 g/m³), and 1800 g of
  original water pushed out by the 1800 m³ of clean source water.
  - The 50 g of the first step was confirmed with a copy of param_rev.txt that writes the ledger every 10 s (a calculation
    not included in Run.sh).
  - In the 60 min profile (Figure 2 (c)) the cells near the east end are still at 1 mg/L, so the pushed-out water still
    had the initial concentration.
- Raising the stage between 60 and 90 min brings in water at 0.5 mg/L from the water-level cell (`in_stage_g` grows by
  804.6 g). The largest concentration stays at 1.0000 mg/L; the original water mixes with the clean water and with the
  boundary water, and its peak falls to 0.958 mg/L by 120 min.
- After 90 min the stage is constant, but the water in the channel keeps sloshing to and from the water-level cell (a seiche
  with a period of about 5 min).
  - In these 30 min both `out_stage_g` and `in_stage_g` grow by 459 g, but the water going out and coming in is at about
    0.5 mg/L either way, so the surface mass stays nearly constant at 1853 to 1860 g.
  - The period of 308 s was measured with a copy of param_rev.txt that writes the velocity of the cell west of the
    water-level cell every 10 s (a calculation not included in Run.sh). It is close to the natural period
    4L/√(gH) = 313 s (L = 300 m, H = 1.5 m) of a channel closed at one end with a fixed water level at the other.
- The closure residual of 2e-8 is the rounding size of the ledger's printed digits (8 significant digits), 40 times below
  the tolerance of criterion 1 (1e-6).
- The restart of criterion 6 gives saved files byte-identical to the straight run in serial and with 1, 2 and 4 MPI ranks
  (param_rev.txt in serial only: a one-row channel cannot be split into bands for two or more ranks, so Run_MPI.sh does
  not run it). The files saved with 4 MPI ranks are also byte-identical to the serial ones.

## Limitations

- The closure confirms that the ledger and the concentration update use the same fluxes. It does not check the accuracy of
  the transport (numerical diffusion and the like), which [test/tracer](../../tracer/en/README.md) checks.
- Criterion 3 looks at the concentration outputs every 10 min (4 decimals). It cannot see a temporary excess between
  outputs or an excess smaller than 5e-5 mg/L (the tolerance of 1e-6 is finer than the output digits).
- With no tide the sea cells have zero depth, and no water enters land from the sea. The concentration of water coming from
  the sea (`wq_sea_conc`) is checked in [test/wqsalt](../../wqsalt/en/README.md).
- Only water quality has a boundary concentration. For suspended sediment, the salt-water layer, driftwood and debris the
  water-level cell is also outside water (with clean boundary water), but this test does not check them.
- Other paths such as groundwater and withdrawals are not used. Mass carried by structures and withdrawals is checked in
  [test/wqstruct](../../wqstruct/en/README.md).
- The distributed load of param_map.txt has the same value in every cell. Criterion 8 looks at the sum, so it cannot catch
  a misreading of individual cells of the map (such as swapped rows and columns). That a point or area source on a sea cell
  stops the run at start-up is not part of Run.sh (developer.md §187.2).

## How to run

```
make
./Run.sh            # serial (about 28 s)
./Run_MPI.sh 2      # MPI (param.txt and criteria 6 and 7; N ranks, default 2)
python3 Fig.py      # draw Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

Run.sh compares Log.txt and wq.csv of param.txt with the reference (regression) and applies criteria 1, 2 and 7 with
`Check_wqbound.py`. It then runs param_rev.txt and applies criteria 1, 3, 4 and 5, and param_map.txt and applies criteria 1
and 8. Finally `restart_check.sh` runs
param.txt, the time-series copy and param_rev.txt straight and with a restart for criterion 6, and criterion 7 is applied
to the straight run of the time-series copy. Run_MPI.sh runs param.txt on N ranks, compares Log.txt and wq.csv with the
serial reference at ULP = 0 and applies criteria 1, 2 and 7, and then applies criterion 6 (param.txt and the time-series
copy), criterion 7 of the time-series copy and criteria 1 and 8 of param_map.txt on the same N ranks. It does not run
param_rev.txt, a one-row channel that cannot be split into bands for two or more ranks.

| File | Contents |
|---|---|
| `param.txt` | configuration with the three paths (compared with the regression reference) |
| `param_rev.txt` | reverse-flow configuration |
| `param_map.txt` | configuration with a distributed load |
| `data_wqbound/z.txt`, `sw.txt` | ground level and sea mask (columns 38 to 40) |
| `data_wqbound/loadmap.txt` | unit loads of the distributed load (50 kg/ha/day in every cell) |
| `Run.sh`, `Run_MPI.sh` | runs, regression and criteria |
| `restart_check.sh` | criterion 6 (makes a copy of each configuration, runs the straight and restarted runs and compares the saved states; `--no-rev` leaves out param_rev.txt) |
| `Check_wqbound.py` | criteria (`closure` for 1, `paths` for 2, `reverse` for 3 to 5, `inflow` and `inflow_series` for 7, `map` for 8) |
| `Fig.py` | Figures 1 and 2 |
| `reference/` | regression reference (param.txt, Log.txt, wq.csv) |
| `result/`, `result_rev/`, `result_map/` | results (ledger wq.csv, concentration C and depth H maps) |
| `result_in_*/`, `result_ser_*/`, `result_rev_*/`, `save_in_*/`, `save_ser_*/`, `save_rev_*/` | results and saved states of criterion 6 (`in` is param.txt, `ser` the time-series copy and `rev` param_rev.txt; `_all` is the straight run, `_rt1` the run to the saved time (1800 s; 3900 s for `rev`), `_rt2` the restarted run, and `save_*_rt` the saves of those two) |

## Related documents

- [Water quality](../../../docs/en/users_guide/wq.md) — ledger columns and the closure formula (Output and monitoring)
- [Boundary conditions](../../../docs/en/users_guide/boundary.md) — water-level cells, and outside water for transported
  substances
- [Advection schemes](../../../docs/en/users_guide/advection.md) §7 — face concentration of scalar transport
- [Suspend and restart](../../../docs/en/users_guide/restart.md) — restarts and agreement with an uninterrupted run
- developer.md §30.8 (sea cells), §30.9 (ledger of exchanges with the outside, and water-level cells), §30.11 (filling the
  boundary concentrations at the start of a run too) and §187.2 (no loads on sea cells)
- [test/wqstruct](../../wqstruct/en/README.md), [test/wqsalt](../../wqsalt/en/README.md),
  [test/tracer](../../tracer/en/README.md)

## References

[^vanleer79]: van Leer, B. (1979): Towards the ultimate conservative difference scheme V. A second-order sequel to Godunov's method. *J. Comput. Phys.*, 32, 101–136. (MUSCL and limiters)
