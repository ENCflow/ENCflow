# Measurement (&list_record)

> English mirror of docs/users_guide/record.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Sets up **probes** (point time series) and **flux transects** (time
series of discharge crossing a line) for comparison with gauging
stations and for obtaining discharge hydrographs. Enable it with
`fn_record`; the output interval is controlled by `dt_recrd` in
`&list_sysparam` (and the time window st_recrd/et_recrd;
[the time chapter](time.md)).

**Contents**

- [Probes (point time series)](#probes-point-time-series)
- [Flux transects (time series of crossing discharge)](#flux-transects-time-series-of-crossing-discharge)
- [Summary output](#summary-output)
- [Worked examples of the format](#worked-examples-of-the-format)
- [Tests and examples](#tests-and-examples)
- [Post-hoc measurement from distributed output (utils/rerecord)](#post-hoc-measurement-from-distributed-output-utilsrerecord)
- [What it cannot do, and the limits of accuracy](#what-it-cannot-do-and-the-limits-of-accuracy)
- [Changes that altered results (for comparing with earlier versions)](#changes-that-altered-results-for-comparing-with-earlier-versions)

```
&list_record
  ! probes (by cell number)
  pbxy(:,1) = 150, 150           ! probe 1: (ix, iy)
  pbxy(:,2) = 200, 120           ! probe 2
  ! flux transect (by cell number): from right bank to left bank
  flxy(:,1) = 100, 50, 100, 60   ! transect 1: (right-bank ix, iy, left-bank ix, iy)
/
```

**Cell numbers are 1-based** (the westernmost column and the
northernmost row are 1). Rasters in GIS such as QGIS count from 0, so
add +1 to both row and column numbers picked in a GIS
([the coordinate systems chapter](coordinates.md)).

The minimal input is one probe (`pbxy(:,1) = ix, iy`). To compare with a
real gauging station give real coordinates with pbxytype=1, and for
discharge draw a transect crossing the channel from the right bank to
the left bank 2-3 cells longer than the channel width (so that flow
outside the channel during inundation is captured too).

## Probes (point time series)

| Parameter | Default | Meaning |
|---|---|---|
| pbxytype | 0 | 0: cell indices (ix, iy), 1: real coordinates, x east and y north. Use absolute coordinates in the georeferenced system if available; otherwise use metres from the southwest corner. See [coordinate systems](coordinates.md) |
| pbxy | - | Specify probe n as `pbxy(:,n) = x, y`. The number n is an array index, not a third input value |

Even with real coordinates, a probe records **the value of the cell containing
the point**. It does not interpolate a point value from surrounding cells.

Output is one file per point, e.g. `result/probes/probe0001.csv`. Columns are
time (hour/min), ground elevation z, depth h, velocities u, v, |V| (u positive
east, v positive south; [Input and output](io.md#common-raster-conventions)),
**discharge per unit width q (m²/s)**, subsurface storage hg, suspended
sediment hs, and soil depth sd. Water quality adds concentration C (mg/L)
and surface load cq (g/m²). A mixed-size bed (f_bedmix) adds the mean grain
size of the exchange layer Dm (mm) as the last column (after the water-quality
columns, if any; [Sediment and landform change](geomorph.md#mixed-grain-sizes-f_bedmix)).
The cell value q differs from the total discharge
Q (m³/s) crossing a transect.
A probe may also be placed on a sea cell of the sea mask (fn_sw), but there
z is tide − hsea0 (changing with the tide), h is hsea0 (constant) and u, v
and q are 0; they are not the terrain or the sea depth (z + h is the tide
level; see [Tide](tide.md)).

The lines starting with `#` at the top of the file are the header: the probe
number, the real coordinates x and y of the location, the ground elevation z,
the cell indices ix and iy, and the column names. The real coordinates are in
the same system as for real-coordinate input (pbxytype=1; x positive east, y
positive north; absolute coordinates with a georeference, otherwise local
coordinates with the origin at the south-west corner). They are the center of
the cell for cell-index input and the given coordinates for real-coordinate
input. In projected and local coordinates they are labelled `x(m)`, `y(m)` and
written in m with 3 decimals; on a latitude–longitude grid they are labelled
`x(deg)`, `y(deg)` and written in degrees with 6 decimals (about 0.1 m; see
[earlier versions](#changes-that-altered-results-for-comparing-with-earlier-versions)).
Real coordinates are read and held in double precision whatever the real
precision (`PREC`), so a build with single-precision reals (`PREC=single`) also
writes the header coordinates to the same digits.

## Flux transects (time series of crossing discharge)

| Parameter | Default | Meaning |
|---|---|---|
| flxytype | 0 | 0: specify end cells and select a cell sequence by DDA, 1: split the specified real-coordinate segment into its portions within crossed cells and integrate. Coordinates are interpreted as for probes |
| flxyfile | 0 | 0: specify directly with flxy, 1: read from the transect file fn_flxy |
| flxy | - | Specify transect n as `flxy(:,n) = xR, yR, xL, yL`. The number n is an array index, not a fifth input value |
| fn_flxy | - | One transect per line, with four comma- or space-separated values: "xR yR xL yL" |

Both modes count discharge as **positive for flow passing to the right of
the direction from start R to end L**. In a river, label the banks while
looking downstream: taking the right bank as R and the left bank as L
makes downstream flow positive.

### Cell indices (flxytype=0)

Follow the line between the end-cell centres one cell at a time along the
axis with the larger index difference (columns if tied), rounding the
other index to the nearest cell (DDA). Both end cells are included, so the
integration spans their outer edges along the major axis. **The two end
cells must differ.**

- **ENC:** Sum signed flows on the 8-neighbor edges crossing the positive
  short-axis boundary of the selected cell sequence. In panel (a), columns
  are the major axis and the short axis is row index j, so the integration
  follows the south cell faces. For a row-major sequence it follows the
  east faces. Only edges within the sequence's major-axis range are counted;
  edges leading outside that range are excluded.
- **STG:** Integrate cell values: the short-axis flux component times the
  grid spacing for each tread, plus the average long-axis flux of the two
  cells straddling each riser times its width, with the normal sign. This
  integration passes through cell centres, unlike the blue ENC cell
  boundary in panel (a).
- For a one-cell-wide diagonal channel, a diagonal STG transect normal to
  the flow can count the same cell's flow in both the tread and riser terms,
  yielding twice the discharge. Use a horizontal or vertical transect for
  this configuration. ENC cell-index integration avoids this duplication
  by counting each crossing edge once.
- **With ENC cell indices, put the ends of a transect in cells without
  water.** When an end lies in flowing water, the end part is read short.
  In uniform flow, a transect that advances by rows reads about 0.6 cell
  widths less (the diagonal edges through the end corners are not counted).
  A transect that advances by columns is extended by half a cell along its
  long direction (columns) only, so even drawn from wall to wall it misses
  the half cells of the end rows (one row along the wall in total). The
  real-coordinate method does not have this property
  ([test/fluxline](../../../test/fluxline/en/README.md)).

### Real coordinates (flxytype=1)

Split the specified segment at cell interfaces and sum the **normal flux
component times the in-cell segment length**, with its sign, using the
flux vector of each cell. Both ENC and STG use this method. It does not
directly sum intercell edge flows, so even in ENC its result need not
always equal the cell-index measurement.

Only the specified segment is measured; endpoints are not extended to cell
edges. **A short transect entirely inside one cell is valid**, but identical
start and end points cause an error. For a uniform flux vector, this gives
the exact integral across the segment at any position, angle, and length.

### Outputs and excluded transfers

Output is one file per transect, e.g. `result/fluxes/flux0001.csv`. Columns
are time (hour/min), Q (m³/s), Hmax (m) and Vmax (m/s) over the sampled
cells, and B (m). B is `abs(Q / Hmax / Vmax)`, or zero if the product of
Hmax and Vmax is zero; it is not a direct measurement of channel width.
Water quality adds load flux L (g/s) and cumulative load Lcum (kg).
The lines starting with `#` (the header) are the transect number, the real
coordinates of both ends xR, yR, xL, yL, the cell indices of both ends, the
length of the transect (m) and the column names. The real coordinates are in
the same system, with the same unit label and digits, as in the probe header
(`xR, yR, xL, yL(deg)` on a latitude–longitude grid): the centers of the end
cells for cell-index input and the given end points for real-coordinate input.
The length is for reporting (it is not used in the measurement): for
cell-index input it is the straight line through the centers of the end cells,
extended along the long direction (the one with the larger difference in cell
counts) to the outer edges of the end cells; for real-coordinate input it is
the length of the given segment.

Discharge transferred through structures such as culverts does not register
on transects ([structures](structure.md)). For a transect crossing the
coastline, **place the end points on land cells and do not include sea
cells of the sea mask (fn_sw)**. Q correctly integrates the edge flows
between land and sea (inundation and drainage), but if a sea cell enters
the sampled cells, its hsea0 contaminates Hmax, which drags B and the Hmax
of summary.csv with it (the velocity of sea cells is 0, so Vmax is not
affected). These filenames assume the
default result directory and no filename suffix.

![Probes, ENC cell-index transects, and real-coordinate transects](../../figs/record_transect_en.svg)

(a) An illustrative 10-column, 8-row grid. P=(3,2) records that cell's time
series. The dashed orange line from R=(3,6) to L=(8,5) selects the six pale
orange cells. The solid blue line is the south boundary used for ENC
integration, distinct from the path through cell centres used by STG.
The channel occupies i=5,6 and flows south. (b) An illustrative 5-column,
4-row grid with a southwest origin and 1 m cells. The segment from
R=(0.6,0.7) to L=(3.6,2.6) m is split by crossed cell, with white circles
marking intersections. The small diagram below shows a one-cell transect
from (3.3,1.3) to (3.9,1.75) m. Cells have the same displayed size in both
panels; green arrows indicate the positive side. These are placement
examples, separate from the input example and from simulation results.

## Summary output

With measurement enabled, aggregate statistics (maxima etc.) of all
probes and all transects are written together to `result/summary.csv`.

The time columns (`t(hour)`, `t(min)`) of the probe and transect CSV files and of `summary.csv` are written wider with the
same number of decimals when a very long time does not fit the fixed width ([Input and output formats](io.md#output-file-scheme);
differences from earlier versions in [the table at the end](#changes-that-altered-results-for-comparing-with-earlier-versions)).

## Worked examples of the format

Annotated list of all parameters:
[examples/List_samples/list_record.txt](../../../examples/List_samples/en/list_record.txt).

## Tests and examples

- [test/chichibu](../../../test/chichibu/en/README.md): discharge and depth records from multiple main-channel transects and probes; `record_reach.txt` provides a 12-transect longitudinal setup.
- [test/bendloss](../../../test/bendloss/en/README.md): transect records in straight, zigzag and diagonal channels, including flood-wave attenuation comparisons.
- [test/fluxline](../../../test/fluxline/en/README.md): transects at angles from 0 to 85° (cell indices and real coordinates) in a uniform channel, compared with the theoretical discharge.
- [test/recordxy](../../../test/recordxy/en/README.md): the header coordinates and unit labels of probes and transects on local, projected and latitude–longitude grids, for both cell indices and real coordinates, compared with the formula for the cell centre.

## Post-hoc measurement from distributed output (utils/rerecord)

`utils/rerecord` takes three arguments: the simulation parameter file,
a flow-direction distribution `QdXXXX.bil`, and the discharge distribution
`QXXXX.bil` to measure. It writes probe and transect measurements for that
one pair of distributions to CSV files with the suffix `_re`. Enable
flow-direction output `f_out_qd` and discharge output `f_out_qq` beforehand
([input/output](io.md)).

It reconstructs cell flux vectors from discharge and direction, not the ENC
edge flows used during a run. Cell-index transects therefore also use
cell-value integration, including its limitation for narrow diagonal
channels. The current utility records time as zero and does not reconstruct
depth, velocity, or other state variables, so it does not reproduce the
complete in-run measurement CSV. For a time series, measure each
distribution separately and associate the results with the original output
times.

## What it cannot do, and the limits of accuracy

- **Records are instantaneous values at the recording times.** Probe and transect values are those of the time step
  at every `dt_recrd`; nothing is averaged or accumulated in between. The maxima in `summary.csv` are also the
  maxima of these recorded values, so a short peak between two records is missed (use a `dt_recrd` well below the
  duration of the peak). The per-cell maximum maps (`9999`; [output file scheme](io.md#output-file-scheme)) are
  taken from the values of every step.
- **The cumulative load Lcum is an approximation that adds the load flux L at each recording time multiplied by
  `dt_recrd`** (a rectangle rule). The error grows as L changes more between records, and the record at the start
  time is added too, so a load flowing at the start adds one interval too much.
- **A restored run counts its measurements again from the restart time.** The probe and transect CSV files and
  `summary.csv` are recreated (with the same `dir_result`, the files of the earlier segment are replaced), and Lcum
  and the maxima in `summary.csv` cover only the restored run. For a series over the whole period, give each segment
  its own result folder and join them (the first row of the restored run is the state at the save time;
  [the restart chapter](restart.md#statistics-and-restrictions-shared-by-both-modes)).
- **A probe writes the value of a cell.** It is the value of the cell that contains the point; nothing is
  interpolated from the surrounding cells. On the ENC grid, the velocities u, v, |V| and the unit-width discharge q
  are cell-centre values made as a weighted sum of the velocities and discharges of the cell's 8 edges, not the
  unknowns of the computation (the edge discharges) themselves.
- **A transect measures only the discharge of surface water and the water-quality load.** Transfers by structures
  and groundwater flow (including the conduit continuum layer) do not cross transects
  ([outputs and excluded transfers](#outputs-and-excluded-transfers)), and sediment passing a transect is not
  measured. With cell indices on the ENC grid, a transect whose ends lie in the flow reads too little at the ends
  ([cell indices](#cell-indices-flxytype0)). Real coordinates integrate the cell discharge vectors along the line;
  [test/fluxline](../../../test/fluxline/en/README.md) confirms that this matches the theory in uniform flow at any
  angle, but the error in curved or narrow flows has not been checked. B is not the actual channel width.
- **Post-hoc measurement (utils/rerecord) does not reproduce the in-run measurement**
  ([post-hoc measurement from distributed output](#post-hoc-measurement-from-distributed-output-utilsrerecord)).

## Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the measurements are listed (newest first). The development record
(developer.md) is in Japanese.

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2026-12-20 | In a build with single-precision reals (`PREC=single`), the real coordinates of probes and transects are read and held in double precision ([Probes](#probes-point-time-series)) | Runs of a single-precision build that use real coordinates: the header coordinates of the probe and transect CSV files, and the length and the measured segment of transects given in real coordinates (and, for coordinates near a cell boundary, the cell they resolve to). Before, the real coordinates were read in single precision and rounded to about 7 significant digits, so the header degrees on a latitude–longitude grid differed in the 5th–6th decimals (up to about 1 m at 140° E) and the ends of a transect given in degrees moved by the rounding (the 550 m transect of test/recordxy had a length of 550.164 m). Results of a double-precision build (the default) do not change | §36.6 |
| 2026-12-20 | On a latitude–longitude grid, the header coordinates of the probe and transect CSV files are labelled `(deg)` and written in degrees with 6 decimals ([Probes](#probes-point-time-series)) | The header coordinate lines (`# x(deg) =`, `# y(deg) =`, `# xR, yR, xL, yL(deg) =`) of the probe and transect CSV files of runs on a latitude–longitude grid. Before, the unit label stayed `(m)` and the degrees were written with 3 decimals (0.001 degree is about 100 m). The outputs on projected and local grids and the value columns of the records do not change | §163.8 |
| 2026-12-17 | The `t(hour)` and `t(min)` of the probe and transect CSV files and of `summary.csv` are written wider with the same number of decimals when they do not fit the fixed width ([Input and output formats](io.md#output-file-scheme)) | Measurement outputs of runs with very long times. Before, the `t(min)` of the records was filled with `*` from 1×10⁸ minutes (about 190 years), and the `t(hour)` of `summary.csv` from 1×10⁵ hours (about 11.4 years). The output of times that fit the width and the value columns do not change | §160.5 |
| 2026-10-04 | The discharge of a transect given by cell indices (`flxytype = 0`) on the ENC grid is the signed sum of the flows on the eight-direction edges that cross the boundary on the positive short-axis side of the selected cells ([Cell indices](#cell-indices-flxytype0)) | Transect outputs (discharge and load flux) of ENC runs with transects given by cell indices (the flow itself does not change). Before, they were integrated on a face through the cell centres, as STG still does, and a transect crossing a one-cell-wide diagonal channel as an oblique staircase read twice the discharge (in the diagonal channel of test/bendloss with a discharge of 28.28, the perpendicular staircase transect read 56.56; now 28.280). On the transects of test/chichibu, the peaks differ by −0.06 to +0.15 % and the instantaneous values on the rise by up to 1.3 %. Transects with real coordinates (`flxytype = 1`), STG, and the maximum depth and velocity of the transects do not change | §24.2 |

The § numbers of the development record are sections of docs/developer.md.

## References

Probes record the cell values as they are, and a flux line on the ENC grid sums the edge flows
along the line (the edge-flow method; developer.md §24.2). The way the measurements are defined,
including the choice of the cells of a line (the cells a straight line passes through, by DDA) and
the division into segments with real coordinates, is original to ENCflow; no publication was drawn
on.
