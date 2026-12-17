# test/river_flowline — Moving a channel mask onto the flow lines: rebuilding the stored masks byte for byte

> English mirror of test/river_flowline/README.md. The Japanese file is the master copy.

[日本語](../README.md)

A check of the preprocessing program [utils/river_flowline](../../../utils/river_flowline/en/README.md), which
moves a channel mask onto the flow lines of the elevation. No encflow computation is run. On the four Chichibu
grids (50, 100, 200 and 500 m), it checks that the stored re-mapped channel masks are rebuilt from the original
masks byte for byte, that the flow lines gather every cell of the domain into one end point, and that bil and
GeoTIFF input and output give the same result as text. The channel mask (`fn_rw`) is described in the
[Geographic information](../../../docs/en/users_guide/geoinfo.md) chapter.

All 13 items of `Run.sh` pass. Of the original channel mask cells, 57–64 % lie on the flow lines and stay; the
rest are removed (median height above the receiving cell 11.9–28.6 m). Between 13 and 1,670 cells are added
where the original mask was broken on a flow line. The check confirms that the same input gives the same mask
as the stored one; it does not compare the flow lines with other data on where the real valley lines run.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: elevation and original channel mask of the Chichibu 100 m grid, zoom on the flow lines and the re-mapping classes, what is compared with what](figs/setup.webp)

**Figure 1** Setup. (a) Elevation in the basin of the Chichibu 100 m grid (560 × 300 cells) and the original
channel mask (9,582 cells). The black dot is the end point of the flow lines (the outlet); the box is the area of
(b). (b) Zoom (14 × 14 cells). Arrows are the receiving cell of each cell (D8); colours are the re-mapping
classes. The arrows of removed cells (orange) point to the neighbouring flow line; added cells (green) are where
the original mask was broken on a flow line. (c) What is compared with what (numbers: items judged).

| Item | Value |
|---|---|
| Tool | utils/river_flowline (Fortran; it uses the same read and write routines as the model). `Run.sh` builds it and runs it 9 times. encflow is not used |
| Input (text) | Filled elevation, basin mask and original channel mask of the four test/chichibu grids (table below) |
| Input (bil, GeoTIFF) | `Chichibu_200m_filled`, `_basin` and `_river` of the 200 m grid in tutorials/chichibu/data_chichibu (`.bil`, `.tif`; geographic 8″ × 8″, 280 × 150 cells). Basin and channel masks hold the same values as the 200 m text files; the elevation is 4-byte real (within 1.2e-4 m of the text) |
| Parameters | `param_<grid>.txt` (`f_input_mode = 1` with `nx`, `ny`); `param_200m_bil.txt`, `param_200m_tif.txt` (`f_input_mode = 2`, `4`; the grid size is read from the files). `dt` and `tt` are there only because they are required items |
| Compared with | The stored re-mapped masks `…_river_flowline.txt` (four grids) and `Chichibu_200m_river_flowline.bil` |
| Output | Re-mapped mask `wrk_<grid>.txt`, catchment area `wrk_acc_<grid>.txt`, `wrk_200m.bil`, `.tif`, the second pass `wrk_200m_twice.*`, and the printout of each run `wrk_*.log` |

| Grid | Data (test/chichibu/) | Elevation file | nx × ny | Domain cells | Original channel mask |
|---|---|---|---|---:|---:|
| 50 m | `data_chichibu_50m/` | `Chichibu_50m_filled.txt` | 1120 × 600 | 285,843 | 19,714 |
| 100 m | `data_chichibu/` | `Chichibu_100m_filled2.txt` | 560 × 300 | 71,486 | 9,582 |
| 200 m | `data_chichibu_200m/` | `Chichibu_200m_filled.txt` | 280 × 150 | 17,885 | 2,327 |
| 500 m | `data_chichibu_500m/` | `Chichibu_500m_filled.txt` | 112 × 60 | 2,870 | 192 |

The basin mask is `<name>_basin.txt`, the original channel mask `<name>_river.txt`, and the stored re-mapped mask
`<name>_river_flowline.txt` (`<name>` is `Chichibu_50m` and so on).

## Theory

**Tree of flow lines.** Each cell $`c`$ gets one receiving cell $`r(c)`$ among its 8 neighbours; a flow line
follows the receivers. So that pits and flats also get a receiver, Priority-Flood[^barnes14] first gives each
cell a spill height $`\tilde z`$. The edge cells of the domain (cells with a neighbour outside the domain or the
grid) enter a heap with $`\tilde z = z`$; cells are taken out in increasing $`\tilde z`$, and each neighbour
$`n`$ not yet entered goes in with

```math
\tilde z_n = \max\left(z_n,\ \tilde z_{p(n)}\right)
```

where $`p(n)`$ is the neighbour that entered $`n`$ (its parent). Cells with the same $`\tilde z`$ come out in
the order they went in. Then the receiver is the neighbour of steepest descent measured on the spill height
(D8[^ocallaghan84]).

```math
s_{c \to k} = \frac{\tilde z_c - \tilde z_k}{\ell_k}, \qquad \ell_k = \sqrt{\Delta i_k^2 + \Delta j_k^2}, \qquad
r(c) = \arg\max_{k \in N_8(c)} s_{c \to k}
```

A cell with no neighbour of positive slope (a cell without a lower neighbour) takes its parent $`p(c)`$ as the
receiver. An edge cell without a lower neighbour has no receiver and is an end point of the flow lines. When
several neighbours have the same slope, the first in the order NW, N, NE, W, E, SW, S, SE is taken. The receiver
is always a cell taken out earlier, so the flow lines have no loops and every cell reaches an end point.

**Re-mapping.** From each cell of the original channel mask $`M`$ the flow line is followed to the end point,
and the cells passed make the new mask $`M'`$. The starting cell itself is not counted.

```math
M' = \left\{\, r^m(c) \;:\; c \in M,\ m = 1, 2, \ldots \,\right\}
```

$`r^m`$ means following the receiver $`m`$ times. $`M \cap M'`$ are the cells on the flow lines,
$`M \setminus M'`$ the removed cells and $`M' \setminus M`$ the added cells. The uppermost cell of each channel
(a cell that no flow line from another channel cell passes) is removed. $`M'`$ is closed downstream (the
receiver of a cell of $`M'`$ is also in $`M'`$), so re-mapping $`M'`$ again adds no cell and removes only the
uppermost cell of each channel of $`M'`$. The height of a removed cell is the elevation difference from its
receiver, $`\delta_c = z_c - z_{r(c)}`$; the program prints its median.

**Catchment area.** The number of flow lines through cell $`c`$ (the number of upstream cells including itself)
is summed in the reverse order of taking out (from upstream to downstream).

```math
A_c = 1 + \sum_{k \,:\, r(k) = c} A_k
```

Every flow line ends at an end point, so the sum of $`A`$ over the end points is the number of domain cells
$`N`$. With one end point,

```math
\max_c A_c = A_{\mathrm{end}} = N
```

| Symbol | Meaning | Unit |
|---|---|---|
| $`z_c`$ | Elevation (filled input) | m |
| $`\tilde z_c`$ | Spill height (the value when Priority-Flood takes the cell out) | m |
| $`p(c)`$ | The neighbour that entered $`c`$ into the Priority-Flood heap | — |
| $`N_8(c)`$ | Domain cells among the 8 neighbours of $`c`$ | — |
| $`\ell_k`$ | Distance to the neighbour, measured in grid indices (1 for a side neighbour, $`\sqrt{2}`$ for a diagonal) | cells |
| $`s_{c \to k}`$ | Slope | m / cell |
| $`r(c)`$ | Receiving cell | — |
| $`M`$, $`M'`$ | Original channel mask, re-mapped mask (sets of cells) | — |
| $`A_c`$ | Catchment area (upstream cells including itself) | cells |
| $`N`$ | Number of domain cells | cells |
| $`\delta_c`$ | Height of a removed cell above its receiving cell | m |

## Pass criteria

`Run.sh` judges 13 items and prints a PASS line for each. A run of the program that stops is a failure; if any
item fails, `Run.sh` ends with exit code 1. No comparison with a reference is made.

**1. The stored masks are reproduced** (the four text grids). `wrk_<grid>.txt` is byte-identical to the stored
`…_river_flowline.txt` (`cmp`).

**2. The flow lines gather every domain cell into one end point** (the same four grids). With the printed
`flowline end points` ($`n_{\mathrm{end}}`$), `domain … cells` ($`N`$) and the maximum of `wrk_acc_<grid>.txt`,

```math
n_{\mathrm{end}} = 1, \qquad \max_c A_c = N
```

**3. bil and GeoTIFF give the same result as text** (200 m; two items each for bil and GeoTIFF). The three lines
of the printed breakdown (`domain …`, `original channel mask …`, `  on the flowlines …`: domain, cells without a
lower neighbour, end points, cells before and after, on the flow lines, removed (median), added) are compared as
strings. (a) The breakdown of the first pass equals that of the first text pass (`wrk_200m.log`). (b) Reading
the written raster (`wrk_200m.bil`, `wrk_200m.tif`) back as the original channel mask and re-mapping again gives
the same breakdown as the same second pass on text (`wrk_200m_twice.log`, with `wrk_200m.txt` as the original
mask). Item (b) checks the content of the written raster indirectly.

**4. The bil output equals the stored one.** `wrk_200m.bil` is byte-identical to the stored
`tutorials/chichibu/data_chichibu/Chichibu_200m_river_flowline.bil`.

**Checks not in Run.sh (`Fig.py`).** Before drawing, `Fig.py` re-implements the procedure (Priority-Flood, D8,
re-mapping, catchment area) in Python and checks that it reproduces `wrk_<grid>.txt` and `wrk_acc_<grid>.txt` of
the four grids and `wrk_200m_twice.txt` of the 200 m second pass (if not, it stops without drawing). It also
prints whether the bil and GeoTIFF output pixels equal the text output, and whether the cells removed in the
200 m second pass are the uppermost cells of each channel of the first mask. None of these enter the pass or
fail of `Run.sh`.

## Results

![Results: breakdown per grid, map of the 100 m re-mapping classes, distribution of the height of removed cells, the 200 m second pass](figs/result.webp)

**Figure 2** Results. (a) Breakdown per grid. The number of cells of the original channel mask is 100 %; the
left bar is the original mask (cells on the flow lines + removed cells), the right bar the re-mapped mask (cells
on the flow lines + added cells); numbers are cell counts. (b) Map of the classes on the 100 m grid.
(c) Distribution of the height of removed cells above their receiving cell, $`\delta_c`$ (box 25–75 %,
whiskers 5–95 % of the distribution, line and number the median). (d) The 200 m re-mapped mask re-mapped
again. The 140 removed cells (orange) are the uppermost cells of each channel of the first mask.

| Grid | Before → after | On the flow lines | Removed (median δ) | Added | Without a lower neighbour | Item 1 | Item 2: end points, max A |
|---|---|---:|---:|---:|---:|---|---|
| 50 m | 19,714 → 14,361 | 12,691 (64 %) | 7,023 (11.9 m) | 1,670 | 3,859 (1.35 %) | byte-identical | 1, 285,843 = N |
| 100 m | 9,582 → 6,515 | 5,986 (62 %) | 3,596 (24.6 m) | 529 | 1,468 (2.05 %) | byte-identical | 1, 71,486 = N |
| 200 m | 2,327 → 1,473 | 1,424 (61 %) | 903 (28.6 m) | 49 | 525 (2.94 %) | byte-identical | 1, 17,885 = N |
| 500 m | 192 → 123 | 110 (57 %) | 82 (23.8 m) | 13 | 135 (4.70 %) | byte-identical | 1, 2,870 = N |

| 200 m run | Before → after | On the flow lines, removed (median δ), added | Judgement |
|---|---|---|---|
| First pass, text | 2,327 → 1,473 | 1,424, 903 (28.6 m), 49 | reference side of item 3(a) |
| First pass, bil and GeoTIFF | 2,327 → 1,473 | 1,424, 903 (28.6 m), 49 | item 3(a) passes; the bil is byte-identical in item 4 |
| Second pass, text (`wrk_200m.txt` as the original mask) | 1,473 → 1,333 | 1,333 (90 %), 140 (23.0 m), 0 | reference side of item 3(b) |
| Second pass, bil and GeoTIFF (the written raster as the original mask) | 1,473 → 1,333 | 1,333 (90 %), 140 (23.0 m), 0 | item 3(b) passes |

- The re-mapped mask has 63–73 % as many cells as the original (removed cells are 36–43 % of the original,
  added cells 2–8 %).
- Most removed cells lie a few metres to some tens of metres above their receiver (the 25–75 % range of the
  distribution spans 4.8–52.6 m), but some are at almost the same height (the 5 % point is 0.4 m at 50 m and
  0.0 m at 500 m). The 95 % point is 37.2 m (50 m) to 111.1 m (500 m).
- The 200 m second pass adds no cell, and its 140 removed cells are the uppermost cells of each channel of the
  first mask (checked by `Fig.py`; as the Theory section says).
- Checks not in `Run.sh` (`Fig.py`): the Python re-implementation reproduces the masks and catchment areas of the
  four grids and the second-pass mask, and the bil and GeoTIFF output pixels equal the text output in both
  passes.

## Limitations

- The check does not compare the procedure with other data (real valley lines, results of other GIS tools). It
  checks that the stored masks stay equal to the program output (the same input always gives the same mask).
  A Python re-implementation of the procedure gives byte-identical masks and catchment areas on 420 random
  terrains and masks (developer.md §109.10; a computation not in Run.sh).
- `Run.sh` does not compare the GeoTIFF output pixels directly (it uses the matching breakdown and the breakdown
  of the second pass read back). `Fig.py` only prints whether the pixels match. bil and GeoTIFF are checked
  on the 200 m grid only.
- Slopes are measured with distances in grid indices (1 for a side neighbour, √2 for a diagonal). On a grid with
  non-square cells, the receiver can differ from the steepest descent measured in metres. On the 200 m grid of
  tutorials/chichibu (geographic 8″ × 8″; 200.4 m east–west and 246.6 m north–south at the central latitude),
  distances in metres change the receiver of 11.9 % of the domain cells (2,127 cells) and the re-mapped mask
  in 40 cells (2.7 % of 1,473 cells) (a computation not in Run.sh).
- The receiver of a cell without a lower neighbour (such as a flat filled by pit removal) follows the
  Priority-Flood order and carries no terrain information. Of these cells, 92 % (100 m), 90 % (200 m) and
  51 % (500 m) are cells of the original channel mask (a computation not in Run.sh).
- Re-mapping a re-mapped mask again shortens each channel by one more cell at the top (Figure 2 (d)). Use the
  program once, on the original mask.
- The check uses the default double-precision build (`PREC=double`). Whether a single-precision build (which
  reads the elevation in single precision) gives the same masks is not checked.
- The effect of the re-mapping on flood computations (the discharge peaks at the test/chichibu transects) is not
  checked here. The values are in "Results for the Chichibu data" of the utils/river_flowline README.

## How to run

```
./Run.sh            # builds utils/river_flowline, runs it 9 times and judges (about 1 s once built)
python3 Fig.py      # draws Figures 1 and 2 into figs/ (English: python3 Fig.py en into en/figs/)
```

`Run.sh` judges pass or fail and returns it as the exit code (no comparison with a reference). `Run.sh` builds the
tool with `make -s -C ../../utils/river_flowline`, which also brings `libencflow.a` in src up to date (it
recompiles changed sources, and everything when src was built with a MODE or PREC different from `make.inc`;
nothing is installed into bin/). If src was rebuilt, run `make install` in src again before running cases that
use encflow. The per-push CI (`.github/workflows/ci.yml`) runs it in the serial job. There is no `Run_MPI.sh`.

| File | Content |
|---|---|
| `param_50m.txt`, `param_100m.txt`, `param_200m.txt`, `param_500m.txt` | Parameters of the four text grids (`f_input_mode = 1`, `nx`, `ny`) |
| `param_200m_bil.txt`, `param_200m_tif.txt` | Parameters of the 200 m bil and GeoTIFF runs (`f_input_mode = 2`, `4`) |
| `Run.sh` | Builds the tool, runs it 9 times and judges (items 1–4) |
| `Fig.py` | Figures 1 and 2, and the checks not in Run.sh |
| `wrk_<grid>.txt`, `wrk_acc_<grid>.txt` | Re-mapped mask and catchment area (text) |
| `wrk_200m.bil`, `.hdr`, `.tif` | Output of the first bil and GeoTIFF pass |
| `wrk_200m_twice.txt`, `.bil`, `.hdr`, `.tif` | Output of the second pass |
| `wrk_*.log` | Printout of each run (including the three breakdown lines) |

## Related documents

- [utils/river_flowline](../../../utils/river_flowline/en/README.md) — usage, procedure, results on Chichibu and limitations of the tool
- [Geographic information](../../../docs/en/users_guide/geoinfo.md) — the channel mask `fn_rw`
- developer.md §109 (decision and results of the re-mapping; §109.10 compares the Fortran tool with the Python version)
- [test/chichibu](../../chichibu/en/README.md) — regression case that uses the re-mapped masks
- [examples/source_area](../../../examples/source_area/en/README.md) — example that joins breaks in the channel with the same flow-line procedure (`make_catchment.py`)

## References

[^barnes14]: Barnes, R., Lehman, C. and Mulla, D. (2014): Priority-flood: An optimal depression-filling and
    watershed-labeling algorithm for digital elevation models. Computers & Geosciences, 62, 117–127.
[^ocallaghan84]: O'Callaghan, J. F. and Mark, D. M. (1984): The extraction of drainage networks from digital
    elevation data. Computer Vision, Graphics, and Image Processing, 28(3), 323–344.
