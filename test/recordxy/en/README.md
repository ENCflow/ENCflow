# test/recordxy — The header coordinates of the recording CSVs are the real coordinates of the same cell centre, whether given by cell indices or by real coordinates

> English mirror of test/recordxy/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This check compares the coordinates and cell indices written in the header at the top of the probe and transect CSVs of
recording (`fn_record`) between a run that gives the locations by cell indices and a run that gives the real
coordinates of the same cell centres, and holds them against the formula for the real coordinates of a cell centre. On
two grids, one in local coordinates without a georeference (origin at the south-west corner) and one in absolute
coordinates of a projected coordinate system (bil + hdr), it confirms that all header coordinates of the 4 runs match
the cell-centre formula, that the transect lengths in the header match their defining formula, and that the depth of the
first record shows that the given cell (with rows counted from the north) is the one recorded. The meaning of the header lines is in the chapter [Recording](../../../docs/en/users_guide/record.md),
and the coordinate conventions in the chapter [Coordinate systems](../../../docs/en/users_guide/coordinates.md).

In all 4 runs the difference between the header coordinates and the cell centres is 0.000 m (tolerance 0.0015 m; the
header has 3 decimals), and both the cell indices and the depth of the first record belong to the given cell. The
transect lengths also equal their defined values to 0.000 m (720.351 m for the oblique transect 3 on this grid with
Δx ≠ Δy).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: grid, initial depth, probes, transects, and the directions of the row index and y](figs/setup.webp)

**Figure 1** Setup. (a) The grid of 8 columns × 12 rows (local coordinates). The colour is the initial depth, which
differs from cell to cell, so the depth in the first line of a record tells which cell was recorded. P marks a probe
and F a transect; ■ is the start R and the arrow head the end L. The georeferenced grid has the same layout, with the
outer north-west corner at (500000, 4000600). (b) The row index j counts from the north, while the real coordinate y
is positive northward. The header converts the cell-centre position to real coordinates by flipping it north–south.

| Item | Value |
|---|---|
| Grid | 8 columns × 12 rows, Δx = 100 m, Δy = 50 m (different sizes in x and y, so that mixing up x and y is also caught). Flat ground (10 m), n = 0.03 |
| Initial depth | 1.0 + 0.01 i + 0.1 j (m) in cell (i, j) (i counts from the west column, j from the north row, both from 1) |
| Georeference | local coordinates (no georeference; origin at the south-west corner) and absolute coordinates of a projected coordinate system (bil + hdr; outer north-west corner at (500000, 4000600); ULXMAP and ULYMAP of the hdr are the centre of the north-west cell, (500050, 4000575)) |
| Probes | cells (1, 1), (8, 12), (3, 2), (6, 9) (the north-west corner, the south-east corner and 2 interior points) |
| Transects | cells (2, 1) → (2, 12) (north–south), (1, 5) → (8, 5) (east–west), (2, 3) → (7, 11) (diagonal) |
| Boundaries | default (walls along the domain edges) |
| Computation | Δt = 1 s, 4 s. Probes and transects are recorded every 1 s (5 lines, t = 0–4 s) |
| Output | probe and transect CSVs (`probes/`, `fluxes/`), depth map |

There are 4 configurations (2 grids × 2 ways of specifying). The real-coordinate runs give the centres of the same cells
as the cell-index runs.

| Configuration | Grid | Specification |
|---|---|---|
| `param_local_cell.txt` | local coordinates | cell indices (`pbxytype = 0`, `flxytype = 0`) |
| `param_local_xy.txt` | local coordinates | real coordinates (`pbxytype = 1`, `flxytype = 1`); e.g. cell (3, 2) is (250, 525) |
| `param_geo_cell.txt` | georeferenced (`f_input_mode = 2`; the grid size also comes from the hdr) | cell indices |
| `param_geo_xy.txt` | georeferenced | real coordinates (absolute); e.g. cell (3, 2) is (500250, 4000525) |

## Theory

**What the runs are compared with.** Not an analytic solution but the formulas of the coordinate conventions. The
conventions for cell indices and real coordinates are ENCflow's own (chapter
[Coordinate systems](../../../docs/en/users_guide/coordinates.md)); no literature is followed. The check looks at whether
the headers and records of two runs that specify the same cells in two ways match these formulas and each other.

**Real coordinates of a cell centre.** In the cell index (i, j), i counts from the west column and j from the north
row, both from 1. Real coordinates take x positive eastward and y positive northward; without a georeference they are
local coordinates with the origin at the south-west corner, and with one they are absolute coordinates in the
coordinate system of the input raster. The header of a cell-index specification gives the real coordinates of the cell
centre. In local coordinates the formula is as follows.

```math
x_c = \left(i - \tfrac{1}{2}\right)\Delta x, \qquad y_c = \left(n_y - j + \tfrac{1}{2}\right)\Delta y
```

On a georeferenced grid they are measured from the outer north-west corner $`(x_{ul}, y_{ul})`$ (this grid is in
projected coordinates, with cell sizes in m).

```math
x_c = x_{ul} + \left(i - \tfrac{1}{2}\right)\Delta x, \qquad y_c = y_{ul} - \left(j - \tfrac{1}{2}\right)\Delta y
```

For example, the centre of cell (3, 2) is (250, 525) in local coordinates and (500250, 4000525) on the georeferenced
grid. The header of a real-coordinate specification gives the coordinates as given.

**From real coordinates to cell indices.** A point given in real coordinates is first converted to the distances
$`(x_i, y_i)`$ measured east and south from the outer north-west corner, and then to cell indices. In local coordinates
$`(x_i, y_i) = (x,\ n_y\Delta y - y)`$, and on the georeferenced grid $`(x_i, y_i) = (x - x_{ul},\ y_{ul} - y)`$.

```math
i = \left\lfloor \frac{x_i}{\Delta x} \right\rfloor + 1, \qquad j = \left\lfloor \frac{y_i}{\Delta y} \right\rfloor + 1
```

Given a cell centre, $`x_i/\Delta x = i - 1/2`$, so the point resolves back to the same cell (i, j).

**Transect length.** The `length of transect` in the header is a length for reporting (it is not used in the
measurement). The real-coordinate specification writes the length of the given segment (centre to centre),
$`\sqrt{l_x^2 + l_y^2}`$ ($`l_x = \lvert i_L - i_R\rvert\,\Delta x`$, $`l_y = \lvert j_L - j_R\rvert\,\Delta y`$). The
cell-index specification writes the length of the straight line through the centres of the end cells, extended along
the long direction to the outer edges of the end cells. The long direction is the one with the larger difference in
cell counts (x when they are equal).

```math
L = (n_l + 1)\,\Delta l\,\sqrt{1 + \left(\frac{n_s\,\Delta s}{n_l\,\Delta l}\right)^2}
```

For the oblique transect 3 (cell (2, 3) → (7, 11)), y is the long direction ($`n_l`$ = 8, $`n_s`$ = 5), and
$`L = 9 \times 50 \times \sqrt{1 + (500/400)^2}`$ = 720.351 m. Taking the slope from the ratio of cell counts
$`n_s/n_l`$ would give 530.661 m on this grid with Δx ≠ Δy, which differs from the length of the straight line extended to
the outer edges.

**What the check tells apart.** Writing $`(j - 1/2)\Delta y`$ as y without flipping the row index north–south gives a
position mirrored north–south (◇ in Figure 2). For cell (3, 2) that is y = 75 m, 450 m away from the correct 525 m. The
tolerance of item 2, 0.0015 m, is the rounding width of the header format (3 decimals), far smaller than this
difference or a difference of one cell (100 m in x, 50 m in y).

**How the recorded cell is identified.** The initial depth differs from cell to cell, so the depth recorded at t = 0
tells which cell was recorded.

```math
h_0(i, j) = 1.0 + 0.01\,i + 0.1\,j\ \ \mathrm{m}
```

The initial depth of the north–south mirrored cell $`(i,\ n_y + 1 - j)`$ differs by $`0.1\,(n_y + 1 - 2j)`$ m (2.21 m
against 1.11 m for cell (1, 1)).

| Symbol | Meaning | Unit |
|---|---|---|
| $`i`$, $`j`$ | cell indices (from the west column, from the north row, both from 1) | — |
| $`n_x`$, $`n_y`$ | numbers of columns and rows (8, 12) | — |
| $`\Delta x`$, $`\Delta y`$ | cell sizes (100, 50) | m |
| $`x_{ul}`$, $`y_{ul}`$ | outer north-west corner of the georeference (500000, 4000600) | m |
| $`L`$ | transect length (`length of transect` in the header) | m |
| $`l_x`$, $`l_y`$ | x and y lengths between the centres of the end cells of a transect | m |
| $`n_l`$, $`n_s`$ | differences in cell counts between the end cells along the long and short directions | — |
| $`\Delta l`$, $`\Delta s`$ | cell sizes along the long and short directions | m |
| $`x_c`$, $`y_c`$ | real coordinates of the cell centre | m |
| $`x_h`$, $`y_h`$ | coordinates written in the header | m |
| $`x_i`$, $`y_i`$ | distances east and south of the outer north-west corner | m |
| $`h_0`$ | initial depth | m |

## Pass criteria

After the 4 runs, `Run.sh` compares, for each grid, the cell-index run with the real-coordinate run using
`Check_recordxy.py`. If any item fails it stops (exit code 1). There are 46 items per grid (4 probes × 7, 3 transects × 6).

**1. Header cell indices as specified.** In both specifications, the (ix, iy) of the probe headers and the
(ixR, iyR, ixL, iyL) of the transect headers match the given cell indices (for real coordinates, the cell found from the
coordinates is the same cell).

**2. Header coordinates at the cell centre.** In both specifications, each of the probe (x, y) and the transect
(xR, yR, xL, yL) satisfies the following against the formulas of the Theory section.

```math
\left\lvert x_h - x_c \right\rvert \le 0.0015\ \mathrm{m}, \qquad \left\lvert y_h - y_c \right\rvert \le 0.0015\ \mathrm{m}
```

**3. The given cell is the one recorded.** In both specifications, the depth $`h`$ of the first probe record (t = 0)
satisfies the following.

```math
\left\lvert h - h_0(i, j) \right\rvert < 10^{-4}\ \mathrm{m}
```

**4. The records of the two specifications match.** For each probe, the record lines of the two CSVs (the 5 lines not
starting with `#`) match line by line as strings.

**5. Transect length as defined.** In both specifications, the header length $`L_h`$ satisfies the following against the
value $`L`$ defined in the Theory section ($`\sqrt{l_x^2 + l_y^2}`$ for real coordinates).

```math
\left\lvert L_h - L \right\rvert \le 0.0015\ \mathrm{m}
```

`Run_MPI.sh N` runs the same 4 configurations on N ranks (2 by default), makes the same judgements, and compares the
probe and transect CSVs byte by byte with a 1-rank run of the same executable (rank 0 writes the headers, and the records
are gathered across the bands). The grid has 12 rows, so N ≤ 6.

## Results

![Results: header coordinates and cell centres, coordinate differences, depth of the first record](figs/result.webp)

**Figure 2** Header coordinates (dots for cell indices, × for real coordinates) and cell centres (white circles) on
(a) the grid in local coordinates and (b) the georeferenced grid. ◇ marks the position y = (j − 0.5) Δy obtained without
flipping the row index north–south. (c) Differences between the header coordinates and the cell centres. The grey band
is the tolerance of item 2. (d) Depth of the first probe record. The bars are the initial depths of the given cells,
◇ the initial depths of the north–south mirrored cells.

| Grid | Specification | 1 Cell indices | 2 Largest coordinate difference | 3 Depth difference | 4 Records match | 5 Transect lengths (difference) |
|---|---|---|---|---|---|---|
| local coordinates | cell indices | as specified | 0.000 m | 0 (5 printed digits) | 4 probes × 5 lines match | 600, 800, 720.351 m (0.000 m) |
| local coordinates | real coordinates | as specified | 0.000 m | 0 (5 printed digits) | (same) | 550, 700, 640.312 m (0.000 m) |
| georeferenced | cell indices | as specified | 0.000 m | 0 (5 printed digits) | 4 probes × 5 lines match | 600, 800, 720.351 m (0.000 m) |
| georeferenced | real coordinates | as specified | 0.000 m | 0 (5 printed digits) | (same) | 550, 700, 640.312 m (0.000 m) |

- All 92 items of the two grids pass. At every point the header coordinates equal the cell centre to 3 decimals (for
  example, the probe of cell (3, 2) has (250.000, 525.000) in local coordinates and (500250.000, 4000525.000) on the
  georeferenced grid).
- The depth of the first record is the initial depth of the given cell at all 4 probes (1.11, 2.28, 1.23, 1.96 m). The
  depths of the mirrored cells (2.21, 1.18, 2.13, 1.46 m) differ by 0.5–1.1 m, so item 3 would catch a mix-up.
- The transect lengths of the cell-index specification are one cell longer along the long direction (the north–south
  transect 1 is 12 rows × 50 m = 600 m; the real-coordinate specification gives 11 × 50 = 550 m between the centres).
- The transect records (discharges) differ between the two specifications (not judged). At t = 1 s, when the water has
  started to move along the gradient of the initial depth, the discharges are 0.9845 and 0.8998 m³/s for the north–south
  transect 1, −24.9478 and −21.1474 m³/s for the east–west transect 2, and −16.2857 and −16.3721 m³/s for the diagonal
  transect 3 (local coordinates; the first value is the cell-index specification). The cell-index specification sums the
  edge fluxes across a staircase that extends to the outer edges of the end cells, while the real-coordinate
  specification integrates along the given segment (centre to centre), so they measure across different faces.

## Limitations

- **Geographic grids**: the headers of a grid georeferenced in longitude and latitude (degrees) are not checked. The
  header has 3 decimals (0.001 degree is about 100 m), so on a geographic grid check positions by the cell indices ix
  and iy ([Recording](../../../docs/en/users_guide/record.md)).
- **Transect discharges**: the discharge values of transects are checked in [test/fluxline](../../fluxline/en/README.md).
  This check does not compare the transect records of the two specifications (as above, they differ by definition and
  do not match).
- Real coordinates are given only at cell centres. Coordinates exactly on a cell boundary can resolve to either cell by
  rounding ([Coordinate systems](../../../docs/en/users_guide/coordinates.md)) and are not checked.
- The correctness of the recorded values (whether depth and velocity are physically right) is not examined; only which
  cell is recorded.

## How to run

```
make
./Run.sh            # serial (4 runs in under 1 second)
./Run_MPI.sh 2      # MPI (N ranks, 2 by default; N ≤ 6 for 12 rows)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English labels: python3 Fig.py en, into en/figs/)
```

There is no comparison with a reference. `Check_recordxy.py` judges pass or fail, which becomes the exit code of
`Run.sh`. The per-push CI (`.github/workflows/ci.yml`) runs it in the serial and the MPI (2 ranks) jobs.

| File | Contents |
|---|---|
| `make_input.py` | writes the initial depth (text and bil) and the georeferenced ground elevation (bil + hdr) into `data_recordxy/`; called at the start of `Run.sh` and `Run_MPI.sh` |
| `param_local_cell.txt` and 3 others | parameters of each configuration |
| `Run.sh`, `Run_MPI.sh` | input generation, the 4 runs, judgement |
| `Check_recordxy.py` | items 1–5 |
| `Fig.py` | Figures 1 and 2 |
| `result_<configuration>/` | results (CSVs in `probes/` and `fluxes/`, depth maps) |

## Related documents

- [Recording](../../../docs/en/users_guide/record.md) — specifying probes and transects, the meaning of the CSV header lines
- [Coordinate systems](../../../docs/en/users_guide/coordinates.md) — conventions for cell indices and real coordinates,
  the formula from coordinates to cell indices
- developer.md §163 (aligning the header coordinates with the real coordinates of the cell centre, this check) and §36
  (real-coordinate specification in recording)
- [test/fluxline](../../fluxline/en/README.md) — angle sweep of transect discharges
