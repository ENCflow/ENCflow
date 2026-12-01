# test/fluvroute — Bed load routed along the water edge fluxes (fluv_route)

> English mirror of test/fluvroute/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Verification of `fluv_route = 1` (developer.md §152.3; in Japanese), which changes the distribution of the bed load
over the 8 directions from the geometric pass widths (`fluv_diagratio`; the former scheme) to one that follows the water
edge fluxes of the shallow-water solver. The bed load through edge k is G_k = (q_b/q_w) Q_k + q_b (secondary-flow term −
bed-slope term) w_k (q_b and q_w = h|V| are two-cell averages, Q_k is the water flux through the edge from the
shallow-water solver, w_k is the geometric pass width).

With the former distribution, the 8-direction flow can gather water into a diagonal chain of deep cells (cells of the
same parity), while the bed load is still sent through the axis edges to the shallow cells beside the chain, where it
deposits; the deep chain gets deeper, a positive feedback. In a steep channel (Froude number about 0.8) whose inflow is
uneven across the section, a checkerboard bed oscillation with a two-cell period grows from the inlet. With the
distribution along the water edge fluxes the sand goes where the water goes, and the oscillation does not grow.

## Setup

| Case | Terrain | Bed load | Purpose |
|---|---|---|---|
| uni0, uni1 | 9 × 60 cells (Δx = 20 m), flat valley floor with slope 0.01. The north and south edges are lateral Neumann (the same channel continues outside); Q = 180 m³/s from all cells of the west edge; free outflow at the east edge | MPM, d50 = 2 cm, capacity feed. `fluv_route` = 0, 1 | In a flow uniform across the section the two distributions give the same result |
| cross0, cross1 | 15 × 100 cells (Δx = 20 m), slope 0.01. A valley floor of 7 cells (cross slope 0.01 toward the centre) and 31° valley walls. Q = 200 m³/s from the valley floor of the west edge (conveyance-weighted) | Same + the bed-slope direction term. `fluv_route` = 0, 1 | Reproduce the oscillation of the former distribution and show that it does not grow along the water edge fluxes |
| box1 | Closed box (40 × 20 cells, Δx = 10 m) with a flat movable bed. A step of water depth (2 m in the west half, 0.5 m in the east half) collapses | Ashida–Michiue, d50 = 2 mm, bed-slope and secondary-flow direction terms, `fluv_route = 1` | Conservation of the sediment volume |

make_init.py writes the inputs (at the start of Run.sh and Run_MPI.sh).

## Checks (Check_fluvroute.py)

1. **Uniform flow (uni)**: the difference of the bed change after 60 minutes, max|Δz₁ − Δz₀|, is below 1 mm in columns
   21-55 (the transient from the inlet and the outlet end excluded), and both mean |Δz| < 5 mm (close to equilibrium).
   In a uniform flow the distribution of the water over the edges equals the geometric pass widths (when
   `fluv_diagratio` and `p_diagratio` have the same default value), so the bed load does not change. The difference
   is the rounding of the 4-digit output and the difference of the transient coming from the inlet (measured 3e−4 m)
2. **Steep channel with an inflow uneven across the section (cross)**: the rms of the second difference along the flow
   of the valley-floor elevation after 2 hours is below 5 mm with `fluv_route = 1` (measured 1.8 mm) and above 2 cm with
   `fluv_route = 0` (measured 4.2 cm). This checks the reproduction of a property, not a comparison with a theoretical
   solution
3. **Closed box (box1)**: with the bed elevation of save_box1/state.dat, the sediment volume Σ(z − z0) is conserved
   within a relative 1e−10 (measured 4e−13). It also checks that sediment moved (max |Δz| > 1 mm)

Run_MPI.sh runs the same checks with MPI and checks bit identity with save_*_serial.

## Usage

```
make
./Run.sh            # serial (5 runs, about 2 minutes)
./Run_MPI.sh 2      # MPI
```

## Limitations

- Only the advective part follows the water edge fluxes; the bed-slope and secondary-flow direction terms are still
  distributed on the geometric pass widths
- The agreement in a uniform flow holds when `fluv_diagratio` and `p_diagratio` have the same value. With different
  values, the advective part of `fluv_route = 1` follows the distribution of the water (`p_diagratio`)
- It cannot be combined with the wave-driven bed load (`f_wfsed = 1`; the wave transport is not carried by the water
  edge fluxes; stops at initialization)
