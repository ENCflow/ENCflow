# test/sliver — a channel with and without subgrid channel cells of nearly zero width (slivers of the covered fraction)

> English mirror of test/sliver/README.md. The Japanese file is the master copy.

[日本語](../README.md)

When the width of a subgrid channel (`fn_width` in `&list_channel`) is given from the fraction of each coarse cell covered
by the channel (the covered fraction), taken from a channel polygon or a high-resolution channel mask, cells that the edge
of the channel only grazes at a corner (slivers a few metres wide) appear. This test computes the same channel with added
channel cells 0.01 m wide (`tiny`) and without them (`none`) and checks that the channel levels agree
([Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §4.3,
[Channels explained](../../../docs/en/users_guide/channel_models.md) §2).

In the 45° one-cell channel (`dg`), the difference in level with and without slivers is at most 0.7 mm (tolerance
2 mm). In the two-cell channel along the grid (`ax`), a difference of at most 17.5 mm (tolerance 1 % of the normal
depth = 25 mm) remains over 20–80 % of the reach. It comes from the advection term counting the row of slivers as a wet
neighbour and does not depend on the width of the slivers. The depth of the configurations without slivers is within
0.05 % of the Manning normal depth.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: plan, close-ups and the reassignment of openings](figs/setup.webp)

**Figure 1** Setup. (a) The whole of `dg` (`tiny`). A 45° straight channel is represented by resolved cells, one per column
(8-connected; light blue), and the corner cells of the diagonal steps (orange) are made channel cells 0.01 m wide. In
`none` the corner cells are outside the domain. The discharge is given by an inflow section in the single cell at the west
end (blue frame), and the cell at the east end (black frame) prescribes the level of the normal depth. (b) Close-up of
`dg`. The two cells beside a diagonal edge are slivers. (c) West end of `ax`. A row of slivers is added north of the two
channel rows along the grid. (d) Reassignment of the openings of a diagonal edge. The line thickness is the passage width.

| Item | Value |
|---|---|
| Grid | Δx = Δy = 100 m. `dg` 40 columns × 42 rows, `ax` 40 columns × 4 rows |
| Channel | slope 1/1000, roughness 0.03. Outside the channel is outside the domain |
| Width (`fn_width`) | 9999 m for resolved cells (resolved cells with a width), 0.01 m for slivers |
| Upstream and downstream ends | inflow section in the channel cell at the west end. The channel cell at the east end prescribes the level of the normal depth |
| Initial state | channel at the normal depth |
| Time step, duration | Δt = 2 s, 3 hours |
| Output | level E and depth H every hour. The checks read 2 hours (E0002) and 3 hours (E0003, H0003) |

| Shape | Channel | Discharge | Cases |
|---|---|---|---|
| `dg` | a 45° straight line represented by resolved cells, one per column (8-connected). 40 columns | 300 m³/s (normal depth 2.31 m with the natural diagonal width of 70.7 m) | `dg_none`, `dg_tiny` (the corner cells of the diagonal steps on both sides made channel cells 0.01 m wide) |
| `ax` | a straight line along a grid axis represented by 2 rows of resolved cells. 40 columns | 1,000 m³/s (normal depth 2.54 m with a width of 200 m) | `ax_none`, `ax_tiny` (one row on the north side made channel cells 0.01 m wide) |

## Theory

**A sliver carries hardly any water.** The discharge a cell 0.01 m wide can carry is 0.01 m worth of the unit-width
discharge of the channel, negligible compared with the channel discharge (300 and 1,000 m³/s). Physically, the channel
flow does not depend on whether slivers are added.

**Reassignment of passage widths.** The ENC grid divides each side shared with a neighbouring cell into three, giving the
middle to the axis edge and the two ends to the diagonal edges that go around the corners[^tada26]. With the default
$`p_d \approx 0.586`$, all eight are $`0.414\Delta`$. A blocked share is returned to the open edges sharing the same side,
up to the natural width (a rule of ENCflow's own; [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md)
§4.1). For a diagonal edge, the passage width is set according to the blocked fraction $`m_b`$ (0–2) of the two cells
beside it.

```math
L_{\mathrm{diag}}' = L_{\mathrm{diag}} + m_b\,\frac{0.707\,\Delta - L_{\mathrm{diag}}}{2},
\qquad
L_{\mathrm{diag}} = \frac{p_d}{2}\sqrt{2}\,\Delta
```

The diagonal edges of `dg_none` have both side cells outside the domain, so $`m_b = 2`$ and the passage width returns to
the natural diagonal width $`0.707\Delta`$. If the side cells are slivers, they have the same bed and are wet, so they
are counted as "open" ($`m_b = 0`$) and the passage width stays at $`0.414\Delta`$. The path through a sliver is almost
closed by the width cap of the sliver $`\min(W/\ell, 1)`$, so that much conveyance is lost (middle of Figure 1 (d)). The
same happens at edges along the grid: if the cell diagonally ahead is a sliver, the diagonal shares at both ends of the
edge are not returned.

**Conveyance ratio.** The velocity of a cell with a width is divided back by the ratio of the sums of the width caps of
the surrounding edges (the conveyance ratio) to give the velocity inside the channel. If a neighbour is a sliver, the
small cap of that edge enters the ratio and lowers the conveyance ratio, overestimating the velocity of the neighbouring
resolved cell and increasing friction.

**The rule.** When both end cells c and o of an edge and the cell d that can block it are all channel cells and the width
of d is below 5 % of the narrower width of the two ends (capped by the face length of that path), d is counted with a
blocking ratio of 1, the same as outside the computational domain (right of Figure 1 (d)). For the conveyance ratio too,
an edge to a neighbour n whose width is below 5 % of the width of the own cell c (capped by the face length of the edge)
is left out of the sums of openings. The 5 % is a value of ENCflow's own (developer.md §137.4).

```math
W_d < 0.05\,\min\left(W_c,\ W_o,\ \ell_{c \to d}\right)
\ \Longrightarrow\ s_d = 1,
\qquad\qquad
W_n < 0.05\,\min\left(W_c,\ \ell_{c n}\right)
\ \Longrightarrow\ \omega_{cn} = 0
```

$`\omega_{cn}`$ is the weight with which the edge (c, n) enters the sums of openings of the conveyance ratio (numerator and
denominator; normally 1). Without this rule, the difference in channel level with and without slivers would be 1.216 m
for `dg` and 0.329 m for `ax` (developer.md §137.5).

**The remaining difference.** The neighbour checks of the advection term (the upwind donor of a streamwise face, the
parallel link of a lateral face and others) count a sliver as a wet neighbour regardless of this rule. This part does not
depend on the width of the slivers and gives a difference of about 0.6 % of the depth in the two-row channel along the
grid (−14.6 mm in the middle of the reach with either 0.01 m or 0.001 m; +37 mm with scheme 1; developer.md §137.2 and
§137.6). The tolerance of check 2 (1 % of the normal depth) includes this part.

**Normal depth.** The middle of the reach of the configurations without slivers is Manning uniform flow[^chow59]. The
$`W`$ of the unit-width discharge $`q = Q/W`$ is the natural diagonal width $`\Delta/\sqrt{2}`$ = 70.7 m for `dg` and the
width of the two cells, 200 m, for `ax`.

```math
h_n = \left(\frac{n\,q}{\sqrt{S}}\right)^{3/5}
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`\Delta`$ | grid spacing (100) | m |
| $`p_d`$ | fraction of a side given to the diagonal edges (`p_diagratio`) | — |
| $`L_{\mathrm{diag}}`$, $`L_{\mathrm{diag}}'`$ | passage width of a diagonal edge (default, after the reassignment) | m |
| $`m_b`$ | blocked fraction of the two cells beside a diagonal edge (0–2) | — |
| $`W`$, $`W_c`$, $`W_o`$, $`W_d`$, $`W_n`$ | width of the subgrid channel (cells c, o, d, n) | m |
| $`\ell`$, $`\ell_{c \to d}`$, $`\ell_{cn}`$ | face length | m |
| $`s_d`$ | blocking ratio of cell d | — |
| $`\omega_{cn}`$ | weight with which the edge (c, n) enters the sums of openings of the conveyance ratio | — |
| $`i`$, $`n_x`$ | column number (0 at the west end) and number of columns (40) | — |
| $`h_n`$ | Manning normal depth | m |
| $`Q`$, $`q`$ | discharge and unit-width discharge | m³/s, m²/s |
| $`n`$, $`S`$ | roughness coefficient (0.03), bed slope (1/1000) | s/m^(1/3), — |

## Pass criteria

`Check_sliver.py` reads the level E0003 and depth H0003 at 3 hours and the level E0002 at 2 hours and judges with the
following inequalities over the channel cells (the resolved channel cells that are not slivers). It also checks that the
channel cells are at the same positions in `tiny` and `none`. There is no comparison with a reference.

**1. The level of `dg` does not depend on the slivers.**

```math
\max_{\mathrm{ch}}\left|\eta^{\mathrm{dg\_tiny}} - \eta^{\mathrm{dg\_none}}\right| \le 0.002\ \mathrm{m}
```

**2. The level of `ax` does not depend on the slivers.** Over the channel cells of the columns in 20–80 % of the reach:

```math
\max_{\mathrm{ch},\ 0.2 \le i/n_x < 0.8}\left|\eta^{\mathrm{ax\_tiny}} - \eta^{\mathrm{ax\_none}}\right| \le 0.01\,h_n
\qquad (h_n = 2.54\ \mathrm{m})
```

**3. Steady** (4 cases).

```math
\max_{\mathrm{ch}}\left|\eta^{(3\,\mathrm{h})} - \eta^{(2\,\mathrm{h})}\right| \le 0.002\ \mathrm{m}
```

**4. Normal depth** (`dg_none`, `ax_none`). The mean $`\bar h`$ of the depth of the channel cells in the middle of the reach
(40–60 % of the columns).

```math
\left|\frac{\bar h}{h_n} - 1\right| \le 0.01
```

## Results

![Results: level differences with and without slivers, normal depth and steadiness](figs/result.webp)

**Figure 2** (a) Level difference at 3 hours in the channel cells of `dg` (`dg_tiny` − `dg_none`). (b) Level difference
in the two channel rows of `ax` (`ax_tiny` − `ax_none`; blue is the north row next to the slivers, orange the south
row). The yellow ranges are not judged. (c) Channel depth (column mean) divided by the Manning normal depth. Solid lines
are `none` and dashed lines `tiny`; the judgement uses the mean of `none` over the yellow range (40–60 %). (d) Largest
change in channel level from 2 to 3 hours. The grey bands are the tolerances.

| Item | Cases | Value | Tolerance |
|---|---|---|---|
| 1. Level difference (`dg`) | `dg_tiny` − `dg_none` | at most 0.7 mm (mean −0.5 mm) | 2 mm |
| 2. Level difference (`ax`; 20–80 % of the reach) | `ax_tiny` − `ax_none` | at most 17.5 mm (mean −13.1 mm) | 25 mm |
| 3. Steady (2 → 3 hours) | `dg_none`, `dg_tiny`, `ax_none`, `ax_tiny` | 0.10, 0.10, 0.00, 0.00 mm | 2 mm |
| 4. Ratio to the normal depth | `dg_none`, `ax_none` | 0.9999 (2.306 m / 2.306 m), 0.9995 (2.543 m / 2.545 m) | ±1 % |

- **In the 45° one-cell channel, the level hardly changes with or without slivers** (item 1). The difference is
  −0.7 to +0.1 mm over all channel cells.
- **In the two-cell channel along the grid, adding slivers lowers the level** (item 2). Over 20–80 % of the reach, the
  north row next to the slivers is 3.6–17.5 mm lower and the south row 3.2–15.8 mm lower, a margin of about 8 mm to
  the tolerance (1 % of the normal depth 2.545 m = 25.4 mm). The depth of `ax_tiny` in the middle of the reach is 0.9937 times the normal depth (the orange
  dashed line in Figure 2 (c)); this is the part from the advection term counting slivers as wet neighbours ("The
  remaining difference" in Theory).
- **At both ends, which are not judged, the difference exceeds the tolerance.** In the two westernmost columns, where
  the discharge is given, the north row is +38.2 mm and −58.2 mm and the south row −46.9 mm and +29.2 mm; just above
  the east end, where the level is prescribed, the south row is +20.8 mm (the yellow ranges in Figure 2 (b)).
- **All 4 cases are steady** (item 3). The change in level from 2 to 3 hours is 0.10 mm or less.
- **The depth of the configurations without slivers matches the normal depth in the middle of the reach** (item 4).
  `dg_tiny`, with slivers, is also 0.9996 times. In the column one above the east end, the depth is shallower than the
  normal depth even without slivers (by 1.3 % in `dg_none` and 0.9 % in `ax_none`; not judged).

## Limitations

- Slivers of about 5 % width. The treatment jumps across the threshold (the sensitivity to where the threshold lies is in
  developer.md §137.3). The 5 % has been checked only on the straight bands and arcs of the example
  [examples/coarse_channel](../../../examples/coarse_channel/en/README.md).
- What the advection term adds by counting slivers as wet neighbours is included in the tolerance of check 2. Treating
  slivers like the far side of a wall in the neighbour checks of the advection term is possible, but it is a change of
  behaviour that alters the rules of the advection term, so the design has to be discussed first (developer.md §137.6,
  item 00an of docs/handoff.md).
- Real oblique bands and bends made from the covered fraction (the no-cutoff cases of the example
  [examples/coarse_channel](../../../examples/coarse_channel/en/README.md)), slivers of real channel polygons, and places
  where a channel of extremely small width joins a resolved river are not checked by this test. When making widths from
  the covered fraction, a lower bound that does not make cells with a covered fraction below 5 % into channel cells is
  recommended in preprocessing ([Channels explained](../../../docs/en/users_guide/channel_models.md) §2).

## How to run

```
make
./Run.sh            # serial (about 4 seconds for the 4 cases)
./Run_MPI.sh 2      # MPI (N ranks, default 2; dg_tiny and ax_tiny are byte-compared with 1 rank)
python3 Fig.py      # draws Figures 1 and 2 in figs/ (python3 Fig.py en draws the English version in en/figs/)
```

There is no comparison with a reference. `Check_sliver.py` judges pass or fail (the exit code of `Run.sh`). `Run_MPI.sh`
runs all cases with N ranks (N ≤ 4; up to 2 ranks for `ax_*`, which compute only 2–3 rows) and checks them, and compares
`dg_tiny` and `ax_tiny` with 1 rank (the same executable) (byte comparison of `Log.txt`, E0003 and H0003; the band
boundaries cross the channel and the slivers).

| File | Contents |
|---|---|
| `make_sliver.py` | makes the inputs (ground, roughness, mask, initial depth, channel mask, channel width, boundary tables) and the settings `p_<case>.txt` |
| `Run.sh`, `Run_MPI.sh` | input generation, runs of the 4 cases, checks |
| `Check_sliver.py` | checks (items 1–4) |
| `Fig.py` | Figures 1 and 2 |
| `d_<case>/` | inputs (made by `Run.sh`) |
| `result_<case>/` | results |

## Related documents

- [Passage-width adjustment](../../../docs/en/users_guide/passage_width.md) §4 — reassignment of passage widths and blocking ratios (channel cells of extremely small width)
- [Channels explained](../../../docs/en/users_guide/channel_models.md) §2 — subgrid channel widths and cells of extremely small width
- developer.md §137 (the paths by which slivers lower the conveyance, the options compared, the rule, verification, what remains)
- [examples/coarse_channel](../../../examples/coarse_channel/en/README.md) (conveyance of channels made from the covered fraction), [test/wallpond](../../wallpond/en/README.md) (a pond behind virtual wall faces)

## References

[^chow59]: Chow, V. T. (1959): *Open-Channel Hydraulics*. McGraw-Hill, New York. (Manning uniform flow)
[^tada26]: Tada, T. (2026): An eight-neighborhood connected collocated grid scheme for overland flow simulation. *Hydrological Research Letters*, 20(2), 113–118. doi:10.3178/hrl.25-00052. (the original paper of the ENC grid: the eight-neighborhood connected collocated grid and the split of passage widths)
