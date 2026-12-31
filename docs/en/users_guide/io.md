# Input and Output Formats

> English mirror of docs/users_guide/io.md. The Japanese file is the master copy.

[Back to the User's Guide index](../users_guide.md)

Input and output of distributed data (topography, roughness, results,
etc.) supports three formats. All of them are selected in
`&list_sysparam`. How to change where input data is read from, where
results are written and the file names is summarised in the first section.

**Contents**

- [Adjusting directories and file names](#adjusting-directories-and-file-names)
- [Common raster conventions](#common-raster-conventions)
- [Input format (f_input_mode)](#input-format-f_input_mode)
- [Output format (f_output_mode)](#output-format-f_output_mode)
- [Output file scheme](#output-file-scheme)
- [Ending a run early](#ending-a-run-early)
- [When a run is stopped part-way](#when-a-run-is-stopped-part-way)
- [How state variables are written](#how-state-variables-are-written)
- [Screen and log display columns (f_disp_\*)](#screen-and-log-display-columns-f_disp_)
- [Changes that altered results (for comparing with earlier versions)](#changes-that-altered-results-for-comparing-with-earlier-versions)

## Adjusting directories and file names

| Parameter | Default | Meaning |
|---|---|---|
| dir_data | "." | base directory of input data files |
| dir_result | "result" | result output directory |
| dir_save | "save" | directory for state files ([Suspend and Restart](restart.md)) |
| fn_log | "Log.txt" | log file name |
| outfn_suffix | "" | string inserted just before the extension of rasters and measurement CSVs |
| out_fill | 0.0 | value written in rasters outside the computational window (bounding box of the region mask) |

`out_fill` is the value written outside the computational window when a
small region mask is placed on a large grid. ENCflow keeps only the
bounding box of the region mask (plus halo) in memory and writes rasters
in the full shape of the input. Cells outside the window are not computed,
so they are filled with this value (default 0; use e.g. `-9999` to tell
them apart in a GIS). Masked-out cells inside the window keep their
internal values (zero depth, input elevation). X0000 (the region mask) is
always written with its actual full-domain values.

`outfn_suffix` also applies to Z0000 / X0000, bil `.hdr` files, CSVs in
probes/, fluxes/, dams/ and structures/, and summary.csv. It does not apply to
`FILENUMBER.csv`, logs or configuration copies. Use separate `dir_result`
directories to preserve results from separate runs.

## Common raster conventions

- The matrix order puts the **first row at the northern edge** (rows =
  y direction, north to south; columns = x direction, west to east).
  This is the same orientation as GIS rasters and paper maps.
- The y components of velocity and unit-width discharge (v, n) are
  **positive south**, in the same direction as the row order (the x
  components u, m are positive east). This is opposite to the real y
  coordinate (positive north; [Coordinate systems](coordinates.md)), so
  change the sign of v and n to make north positive. The flow direction Qd
  is the angle clockwise from east (+π/2 for flow toward the south).
- The mapping between cells and array entries is shared. Numerical
  storage precision and georeferencing differ between formats.

## Input format (f_input_mode)

| Value | Format |
|---|---|
| 1 (default) | matrix text ([rules](#rules-for-text-tables)) |
| 2 | bil (raw binary + ESRI hdr) |
| 4 | GeoTIFF |

- For bil, if a `.hdr` with the same base name exists, the pixel type
  (float32 / int8, int16, int32, signed or unsigned) is read from it
  (an integer bil can also be read into a real field with conversion).
  Without an hdr, real fields are read as float32 and integer fields
  as int32.
- Specifying the grid geometry: for txt and bil without hdr, `nx, ny`
  and `dx, dy` (or `lx, ly`) must be given in the namelist. For bil
  with hdr and GeoTIFF this is basically unnecessary (the values are
  filled in from the file), except that a geographic (lat/lon) grid
  requires `dx, dy` (m) — see
  [the coordinate systems chapter](coordinates.md).
- GeoTIFF supports uncompressed, LZW, Deflate (including with
  predictor) and PackBits, in both strip and tile layouts, and has been verified
  against real outputs from QGIS / ArcGIS / GDAL. No external library
  is used (in-house implementation).
- The input format is a single choice (unlike output, it is not a
  bit sum).
- **For a small domain mask placed in a large full-extent raster, use
  bil or GeoTIFF.** Real-valued rasters (elevation, coefficients, initial
  fields) are kept in memory only over the window derived from the domain
  mask (the rows and columns containing valid cells, plus two cells), and
  only that window is read from the file. bil reads just the window's
  rows by position and GeoTIFF decodes only the strips/tiles overlapping
  the window, so reading time also scales with the window. A text file is
  always read as a whole, because the size of the table is checked first,
  so a nation-scale text raster takes long just to read (with GDAL:
  `gdal_translate -of EHdr -ot Float32 in.txt out.bil` or
  `gdal_translate -of GTiff in.txt out.tif`). The masks (domain, sea,
  channel) are read in full because the window is derived from them
  (integers). With bil and GeoTIFF, the precipitation distributions
  (`prtype` = 2, 3) are also read by each rank only over its own part. The air temperature
  distributions (`fn_tempmap`), the interception distributions, the initial
  snow water equivalent (`fn_snow_swe0`) and the initial glacier ice
  thickness (`fn_glacier_hi0`) are read over the full domain by rank 0 and
  distributed, so the whole file is read.

### Rules for text tables

A table read with `f_input_mode = 1` (elevation, masks, precipitation distributions and so on) is a text file that holds
only numbers, in `nx` columns by `ny` rows. The left is west and the first row is the northern edge. A file written in a
text editor and a CSV file saved from a spreadsheet such as Excel can both be read as they are.

- Spaces, tabs or commas separate the numbers. Any number of spaces may follow one another.
- Titles, column headings, columns of coordinates and units cannot be written in the file. Neither can notes to the right
  of the table or below it, because the number of values would no longer match.
- Empty lines are skipped. Extra commas at the end of a line, and a last line without a line break, are fine.
- A repeated value can be written as `5*10.0` (five times 10.0). One row of the grid may be written over several lines
  of the file.

ENCflow counts the values before it reads them and **stops if they are not `nx` columns by `ny` rows**. The message shows
where the mistake is.

| What is wrong | Message (example with `nx = 40` and `ny = 20`) |
|---|---|
| The number of columns differs from `nx`. A line with a title, or a space inside a number (`10. 34`), also causes this | `fileio: line 1 of z.txt has 60 values, but nx = 40` |
| The number of rows differs from `ny`. A line of column headings left in the file also causes this, because it counts as one more row | `fileio: z.txt has 41 rows, but ny = 20` |
| There is an empty cell (two commas in a row) | `fileio: line 5 of z.txt has an empty cell at column 3` |
| There are characters that are not a number | `fileio: cannot read row 3 of z.txt (file truncated or malformed): Bad real number in item 4 of list input` |
| There is a `/` (a date or a fraction) | `fileio: line 2 of z.txt has a slash (/), which is not part of a number` |
| The file was saved from Excel as "CSV UTF-8" | `fileio: z.txt starts with a byte order mark (BOM); save it as plain text or CSV without the mark …` |

`line` counts the lines of the file (empty ones too), and `row` counts the rows of the grid.

- The table is not always what has to be corrected. The run also stops here when you replace the terrain and forget to
  change `nx` and `ny`.
- You cannot read only the north-western part of a large table by making `nx` and `ny` smaller. Cut the part out beforehand.
- Tables read during the run (such as the precipitation distribution of each time) are checked when their time comes.
- For displacement files with a window (`i1 j1 ni nj` in [Prescribed bed motion](bedmotion.md)), `nx` and `ny` in the
  message are the size of the window, `ni` and `nj`.
- GeoTIFF, and bil with an hdr, also stop when the size differs. bil without an hdr stops only when values are missing.

**Only the number of values is checked.** A table that is upside down, or in other units, is read and the run goes on. Make
a map of Z0000, the ground elevation written at the start of the run, and check its orientation and values.

## Output format (f_output_mode)

Multiple formats can be written at once as a **bit sum**.

| Value | Formats written |
|---|---|
| 1 (default) | text only |
| 2 | bil only |
| 3 | text + bil |
| 4 | GeoTIFF only |
| 5 | text + GeoTIFF |
| 6 | bil + GeoTIFF |
| 7 | text + bil + GeoTIFF |

Real fields are written as `f12.4` (four decimal places) in text and as
float32 in bil / GeoTIFF. Values in different formats, or the internal
real values, therefore need not agree bit for bit. Integer fields are
written as integers.

Real-valued text rasters put each value in a field of 12 characters with
no separating space. A value of 1×10⁶ or more (−1×10⁵ or less if
negative) uses up the field and runs into its neighbour, so the values
cannot be read apart. A value of 1×10⁷ or more (−1×10⁶ or less) does not
fit the field and is filled with `*`. For example, the time-of-maximum
maps (Ht9999, Qt9999, Dt9999, Swit9999) are minutes from the time origin
t = 0, so they reach this size once the time including `t0` exceeds about
1.9 years (1×10⁶ minutes). The cumulative discharge (Qc) also grows large
in long runs and where much water flows. For runs that write such values,
output bil (`f_output_mode` = 2) or GeoTIFF (4) (to write text as well,
use 3 or 5 and take the values from bil or GeoTIFF). GeoTIFF cannot be
written without a georeference (the run stops at start-up), so use bil for
runs without a georeference. bil and GeoTIFF are float32, so they do not
overflow, but they keep about 7 significant decimal digits (for example,
a time of 1×10⁸ minutes (about 190 years) is in steps of about 8 minutes).

With an active georeference, bil gets a `.hdr` describing location,
resolution and pixel type. GeoTIFF output requires an active georeference
and embeds location and the configured CRS information. Text contains no georeference
(see [Coordinate Systems](coordinates.md)).

> **GeoTIFF output is uncompressed** (4 bytes per cell; unlike
> reading, compressed writing is not supported). If you output many
> time steps for an animation and the data volume matters, compress
> in post-processing (requires [GDAL](https://gdal.org/) — bundled
> with QGIS, or installable via apt / conda):
>
> ```bash
> for f in result/*.tif; do
>   gdal_translate -q -co COMPRESS=DEFLATE -co PREDICTOR=3 "$f" "${f%.tif}_c.tif"
> done
> ```
>
> Even floating-point fields typically shrink to 1/2–1/4. The
> compressed GeoTIFFs open in GIS as usual, and are **also directly
> usable as ENCflow input (f_input_mode=4) and by utils/out2vtk**
> (reading Deflate with predictor 3 is supported, and agreement with
> real GDAL outputs is checked in a unit test — [test/gtif](../../../test/gtif/en/README.md)).
> Running out2vtk right after the compression is fine (it assembles
> exact file names, so the `_c` files are ignored and the originals
> are used). If you delete the originals to save space and keep only
> the `_c` files, set `outfn_suffix = "_c"` in the out2vtk namelist
> to convert directly from the compressed files.

## Output file scheme

Distributed outputs go to `dir_result` (default `result/`) with names of
the form **prefix + 4-digit number + outfn_suffix + extension**.
The suffix is empty by default. For example, `H0001.txt` is a regular
depth output; with `outfn_suffix="_A"`, it becomes `H0001_A.txt`.

![Raster order, storage formats and output file names](../../figs/io_files_en.svg)

(a) A 4-row by 5-column example is shown as matrix text and as
a grid in the same orientation. Example values are abbreviated to one
decimal place. The order is shared, but real-number precision differs
between text and binary output. (b) The 4-digit raster number distinguishes
starting state, regular output, final state and run statistics.
(c) Auxiliary files and measurement CSVs. Their 4-digit measurement IDs
identify points / transects, independently of raster output numbers.
File examples use an empty suffix.

**Meaning of the number**

| Number | Meaning |
|---|---|
| 0000 | state at the start of this run (in a restart run, the restored state) |
| 0001- | sequential outputs determined by `dt_file` and the raster output window (time mapping in `FILENUMBER.csv`) |
| 9998 | state at the final time step |
| 9999 | statistics such as maxima within this run |

`0000`, `9998` and the end-of-run `9999` are written independently of
the regular output window. See [Time and Output Intervals](time.md) for
intervals and windows. Restart mode 1 continues the saved regular output
number; mode 2 resets the counter to zero. Both write the restart run's
starting state as `0000`. Maximum statistics are not saved in restart
files: `9999` covers this run, including the restored starting state
([Suspend and Restart](restart.md)).

**Prefixes and output flags** (enabled with `f_out_XXX = 1`). Basic defaults
are H and H9999, plus the always-written starting ground Z0000 and mask
X0000. Active physical processes can add automatic outputs. The table
lists the main outputs.

| Flag | Default | File | Contents |
|---|---|---|---|
| f_out_h | 1 | H | depth (m) (with the fresh/salt layers enabled, the surface salt-layer thickness Hss is also written) |
| f_out_e | 0 | E | water level (relative to datum) (m) |
| f_out_z | 0 | Z | ground elevation (m) (even when off, Z0000 is always written; for the time evolution of landform-change runs) |
| f_out_u / f_out_v | 0 | u / v | velocity in the x direction (positive east) / y direction (positive south) (m/s) |
| f_out_vv | 0 | V | velocity magnitude (m/s) |
| f_out_m / f_out_n | 0 | m / n | unit-width discharge in the x direction (positive east) / y direction (positive south) (m2/s) |
| f_out_qq | 0 | Q | discharge magnitude (m2/s) |
| f_out_qc | 0 | Qc | cumulative discharge |
| f_out_qd | 0 | Qd | flow direction (needed by utils/rerecord) |
| f_out_ddd / f_out_dda | 0 | Ddd / Dda | dominant / all downstream directions (needed by utils/rmdepress_river) |
| f_out_pre | 0 | Pr | rainfall intensity (mm/h) |
| f_out_fr / f_out_cn | 0 | Fr / Cn | Froude number / Courant number |
| f_out_hg | 0 | Hg | subsurface storage depth (m) (when fn_gwflow is enabled; also Hg2 with the weathered bedrock layer, Hgc with the conduit continuum layer, Hgs with the fresh/salt layers, and the subsurface mass pool Cg (g/m²) of water quality with f_wq_infil=1) |
| f_out_hrs | 0 | Hrs | pond depth (m) (when fn_rscap is given in the geographic information) |
| f_out_hs | 0 | Hs | sediment column (m) (requires an active sediment process; for visualizing the concentration C = hs/(h+hs)) |
| f_out_hd | 0 | Hd | floating driftwood volume (m³/m²) (requires [Driftwood](driftwood.md)) |
| f_out_wd | 0 | Wd / Wd9999 | deposited driftwood (m³/m²) and the maximum arrival max(floating+deposited) over the run (the driftwood hazard map) |
| f_out_wj | 0 | Wj | driftwood jammed at structures (m³/m²) (when the capture cells `fn_dwtrap` of [Driftwood](driftwood.md) are given, or a culvert has `culv_jam = 1`) |
| f_out_vgs | 0 | Vs / Vm9999 | share of standing trees (0 to 1; −1 = trees not managed) and the run maximum of the ratio of the moment on a tree to its remaining root strength ([Trees washed out and overturned](vegloss.md) enabled; Vm9999 only when the root strength is given) |
| f_out_hbd | 0 | Bf | floating building-debris volume (m³/m²) (requires [Building destruction and debris](bldgdebris.md)) |
| f_out_wbd | 0 | Bd / Bd9999 | deposited debris (m³/m²) and the maximum arrival max(floating+deposited) over the run (the debris hazard map) |
| f_out_bds | 0 | Bs | destroyed fraction of buildings 1 − remaining/initial stock (0-1; the final frame is the damage-ratio map) |
| f_df_out (&list_drifters) | 1 | Pf1_ / Ps1_ / Pt1_9999 | drifting objects: the expected number per cell, the part of it at rest, and the expected time spent in the cell (number × s) ([Where drifting objects go](drifters.md) enabled; the number after Pf etc. is the group) |
| — (with f_bedslide) | — | Hb / Vb | moving basal-layer thickness (m) and diagnostic speed (m/s); automatic ([Sediment and landform change](geomorph.md)) |
| f_out_fs | 0 | Fs / Fs9999 | slope safety factor Fs distribution and its period minimum (requires f_slide = 1 or 2; -1 = not evaluated; see [Sediment and landform change](geomorph.md)) |
| — (with f_bedmix) | — | Dm | mean grain size of the exchange layer (m) (mixed grain sizes in [Sediment and landform change](geomorph.md); written automatically) |
| f_out_bmix | 0 | Fa1_ / Fa2_ ... | exchange-layer fraction of each size class (0 to 1; the number is the class; requires f_bedmix = 1; see [Sediment and landform change](geomorph.md)) |
| f_out_hmax | 1 | H9999 | maximum depth |
| f_out_hmaxt | 0 | Ht9999 | time of maximum depth |
| f_out_vvmax | 0 | V9999 | maximum velocity |
| f_out_qqmax / f_out_qqmaxt / f_out_qqmaxd | 0 | Q9999 / Qt9999 / Qd9999 | maximum discharge and its time / direction |
| f_out_dmax / f_out_dmaxt | 0 | D9999 / Dt9999 | maximum flow depth h+hs and its time (requires an active sediment process; for debris and volcanic flows the true "inundation depth" is the mixture depth) |
| f_out_fmax | 0 | F9999 | maximum fluid force (ρm/ρw)·(h+hs)·V² (m³/s²; normalized by the freshwater density, so for water-only runs it equals the conventional u²h; for mixtures the density ratio 1+sC is included; multiply by ρw (1000) for the force per unit width in N/m) (a standard indicator for building damage) |
| f_out_fdmax | 0 | Fd9999 | maximum fluid force including driftwood and debris (h+(1+s)hs+sg_log·hd+sg_deb·hbd)·V² (m³/s²; requires [Building destruction and debris](bldgdebris.md); F9999 keeps its definition) |
| — (with fn_wq) | — | C / B | concentration of the transported substance (mg/L) and, with the buildup pool enabled, the surface buildup pool (kg/ha) ([Water Quality](wq.md); automatic; the subsurface mass pool Cg rides on f_out_hg) |
| — (with fn_snow) | — | Sw | snow water equivalent SWE (mm) (automatic) |
| — (with fn_swi) | — | Swi / Swi9999 / Swit9999 | Soil Water Index (mm) distribution, period maximum, and its time ([Soil Water Index](swi.md); automatic) |
| — (with fn_paddy) | — | Hpn / Hpd | Ponding depth (m, above the field surface) of the paddy fields with normal outlets and of the paddy-field dams (only in runs with paddy fields of that class; [Paddy-field storage](paddy.md); automatic) |
| — (always) | — | X0000 | domain mask (0: outside, 1: land, 2: sea); for visualization and checking the active domain in GIS |
| — (when the void ratio fn_gv or a channel width is active; ENC only) | — | A0000 | effective area factor = void ratio gv × channel area fraction f_w (0–1); the factor that converts column quantities to cell averages, volumes and wet area (see "Reading cells with channel width or buildings" below). Not written with STG (f_gridsystem = 1) |

`FILENUMBER.csv` maps raster output numbers to calendar time, `t(s)`
and step `it`. Its `9999` row records the final time when statistics were
written, not the time of each cell's maximum. No separate row is added
for X0000.

The time in the second column of `FILENUMBER.csv` and at the start of each line of `Log.txt` (and the screen) is a string
12 characters wide. Below 1000 hours it is hours:minutes:seconds.hundredths (`hhh:mm:ss.ss`); from 1000 to below 1 million
hours it is hours:minutes:seconds in the same width (`hhhhhh:mm:ss`); from 1 million to below 1 billion hours it is
hours:minutes (`hhhhhhhhh:mm`); beyond that, hours only. It does not overflow in long runs and the column positions do not
change. Read times for calculations from the `t(s)` column.

The numeric time columns (`t(s)` of `FILENUMBER.csv`, `t(hour)` and `t(min)` of the probe, transect and dam CSV files and
of the discharge ledgers of structures, and `t(hour)` and `t(min)` of `summary.csv`) are written with a fixed width and
number of decimals (`t(s)` with width 15 and 3 decimals). When a very long time does not fit the width (`t(s)` from
1×10¹¹ s, about 3170 years; the `t(min)` of the records from 1×10⁸ minutes, about 190 years; the `t(hour)` of
`summary.csv` from 1×10⁵ hours, about 11.4 years), it is written wider with the same number of decimals. Only those rows
change the column width, so read these CSV files by splitting at the commas, not by character positions. The time column
of the other CSV files (water quality, evapotranspiration and others) is in seconds with 2 decimals in the minimal width.
The differences of the time strings and the numeric time columns from earlier versions are in
[the table at the end](#changes-that-altered-results-for-comparing-with-earlier-versions).

Points / transects configured in `fn_record` create time series such as
`probes/probe0001.csv` / `fluxes/flux0001.csv`. Their 4-digit numbers are
point / transect IDs. After recording the initial state, records are
appended at `dt_recrd` / measurement-window checks. If any points or
transects exist, `summary.csv` stores their measurement summary at the end
([Flux Transects and Probes](record.md)).
When pumps, culverts or diversions (internal hydraulic structures) exist,
a flow ledger per structure such as `structures/culvert0001.csv` is also
written at the same `dt_recrd` ([Internal Hydraulic Structures](structure.md#output-and-monitoring)).

The state log named by `fn_log` (default `Log.txt`) and copies of all
configuration files used are also saved. Input rasters are not copied
as part of this configuration record.

Georeferenced bil / GeoTIFF outputs can be opened in GIS (QGIS / ArcGIS), and
**utils/out2vtk** converts them to VTK files for ParaView — 3D terrain
views, time-animated water surfaces, and draping of satellite imagery
(see the [out2vtk guide and workflow diagram](../../../utils/out2vtk/README.en.md)).
If outputting many GeoTIFFs for an animation makes the data volume a
concern, see the post-processing compression note in
[the output format section](#output-format-f_output_mode).

## Ending a run early

To end a run before its end time and use the results up to that moment, send it a signal instead of stopping it with
`Ctrl+C`. The signal is an empty file called `stop.txt` in the result directory (`dir_result`). The run looks for this file
once a second. When it finds it, it stops computing at that step and does the same final work as when it has reached `tt`:
it writes the distributions of the final state (`H9998` etc.), the maxima up to that moment and their times (`H9999` etc.)
and `summary.csv`, and with `f_state_save = 1` also the state for a restart. The results are the same as those of a run whose
`tt` was set to that time from the beginning.

Open a terminal other than the one where the run is in progress, move to the directory where you started the run, and type

```bash
touch result/stop.txt
```

`touch` is a command that makes an empty file. The command to type also appears on the screen at the start of the run, right
above the table, with the place of the file taken from `dir_result`. When the run has found the signal, the screen shows the
following lines and the signal file is gone. In a large computation where one step takes several seconds, the run ends when
that step is finished.

```text
main: found result/stop.txt; ending the run at 0:31:06.00 (step 311 of 3600)
main: saving the state in save/; to continue later, set f_state_restore = 1 and another dir_result
main: program terminated normally
```

**If you have only one terminal**, start the run in the background (put `&` at the end of the line), and you can type `touch`
in the same terminal. With a serial run you can also do it after the start: suspend the run with `Ctrl+Z`, type
`touch result/stop.txt`, and return to the run with `fg`; it then ends at once. Do not use `Ctrl+Z` with a run under `mpirun`
(with Open MPI 4.1, where we tried it, the run stayed suspended and the terminal did not come back).

**To be able to continue the run**, start it with `f_state_save = 1`. A run started with 0 cannot be continued after it has
been ended early (the screen says so when it ends). How to continue it, and how to combine the maxima, is described in
[Suspend and Restart](restart.md#continuing-a-run-that-was-ended-early).

- **A signal is used up by one run**. If the run ends by itself before it sees the signal and `stop.txt` is left, the next
  run removes the file at its start and says so. A `stop.txt` that has something in it is not removed, because it may be a
  file of yours; the run then stops before it starts computing.
- **The name `stop.txt` cannot be used for a settings file or for the log (`fn_log`)**. The copies of the settings files and
  the log are placed in `dir_result`, where they could not be told apart from the signal. The run stops before it starts if
  the name is used.
- **With nested grids ([Nesting](nest.md)), put the file in the `dir_result` of the parent**. All grids end at the same time.
- **It does not help when the power fails or the run is killed**. If a run is stopped before it has found the signal, what
  remains is shown in the table of the next section. For sending the signal before the time limit of a shared computer, see
  [Ranks, threads and core binding](parallel_run.md#ending-a-run-before-the-time-limit).
- A run driven through BMI does not look for the signal, because the program that drives it decides when it ends.
- This has been checked on the disk of one computer with parallel runs of up to 8 ranks and with two nested grids
  ([test/stopfile](../../../test/stopfile/en/README.md)). It has not been tried with a parallel run over several computers or
  on a network disk.

## When a run is stopped part-way

A run in progress also stops when you press `Ctrl+C` (hold the `Ctrl` key and press `C`; on macOS it is the `control` key) in
the terminal where it runs. The same holds for a parallel run under `mpirun`. A run in the background (`&`, `nohup`) is
stopped by giving its process number to `kill`. In both cases the maxima up to that moment are lost and the run cannot be
continued. If you want to use the results, [end the run with the signal](#ending-a-run-early) instead of stopping it. The
following table shows what remains. It is the same when the terminal is closed or when the time limit of a shared computer
ends the run.

| What remains (up to the moment of the stop) | What does not (written only at the end of a run) |
|---|---|
| `Log.txt` | distributions of the final state (`H9998` etc.) |
| numbered distributions (`H0001` etc.) and the list of their numbers `FILENUMBER.csv` | summaries such as maxima and their times (`H9999` etc.) |
| the records every `dt_recrd` (CSV files of probes, transects, dams, discharges of structures, water quality and so on) | the measurement summary `summary.csv` |
| copies of the settings files, `X0000`, `Z0000` | the saved state for a restart (`f_state_save = 1`) |

Every row of `Log.txt`, `FILENUMBER.csv` and the record CSV files is sent to the disk as soon as it is written. A number is
entered in `FILENUMBER.csv` only after the distributions of that number have been written. The results of a stopped run, and
those of a run still in progress (seen from another terminal), can therefore be plotted in the usual way. Do not use
distributions whose number is not in `FILENUMBER.csv`; they may be incomplete.

- **Watch out for the `9998`, `9999` and `summary.csv` of an earlier run**. When an earlier run into the same `dir_result`
  went to its end, these files are still there and belong to that run. To avoid taking them for the maxima of the stopped
  run, look at the dates of the files, or use a separate `dir_result` for each run.
- **To keep the results of a stopped run, move them before you start again**. A run started with the same `dir_result`
  empties `Log.txt`, `FILENUMBER.csv` and the record CSV files and writes them anew. Rename the directory, or change the
  `dir_result` of the next run.
- **When you need the maxima, shorten `tt` and run again**. With `tt` set before the time of the stop, the `9999` files up to
  `tt` are written. Taking the maximum over the numbered distributions misses a maximum that fell between two outputs
  (`dt_file`).
- **A run cannot be continued from where it was stopped**. The state is saved only at the end of a run and when a run is ended
  early with the signal.

When a run stops by itself because the Courant number is exceeded (the screen shows `Courant number exceeds`), it goes
through the end of a run, so the `9998`, `9999` and `summary.csv` up to the time of the stop are written (and with
`f_state_save = 1` the state is saved too). When a run stops midway with an `ERROR:` message, what remains is the same as in
the table. After a power cut or a crash of the computer, the last part that the OS has not yet written to the disk may be
missing.

[test/prmap](../../../test/prmap/en/README.md) checks, for a serial run and for MPI, that a run stopped part-way leaves its
list and records up to the moment just before the stop.

## How state variables are written

Fields that can be written as rasters are of two kinds: **state variables
that the model integrates in time** (depth h, sediment column hs,
subsurface storage hg, substance column cq, ...) and **diagnostics derived
from them every step** (water level E, speed V, Froude number Fr,
concentration C, ...). The flags in the table above select which fields
are written and when, but the table mixes three ways of enabling a field,
so read it with the following grouping in mind.

1. **Basic fields are selected by flags** (H, E, u/v, Hg, Hs, ...). Only H
   and H9999 are on by default. Turning on just the fields you need keeps
   the number of files and the data volume down.
2. **Fields written automatically once a process is enabled** (C, B, Sw,
   Swi, Hi, Hl, Tl, Hb/Vb, Sd; Tl in the temperature mode of the lava flow
   model). As soon as the corresponding fn_* is given
   they are written at every `dt_file` without any flag. There is no
   "off" setting: running a process without looking at its state is not a
   supported workflow.
3. **Fields that ride on a basic flag**. State variables of the same
   family share one flag so that no new keys are added.
   - `f_out_h` → H plus the surface salt-layer thickness Hss of the
     fresh/salt layers
   - `f_out_hg` → Hg plus the weathered bedrock layer Hg2, the conduit
     continuum layer Hgc, the subsurface salt storage Hgs and the
     subsurface mass pool Cg of water quality
   - `f_out_wd` / `f_out_wbd` → deposits plus the run maxima Wd9999 / Bd9999

   In short: "everything about the subsurface comes out with
   `f_out_hg = 1`". When the process is disabled the field is simply not
   written (no error).

**Reading column quantities (area basis)**. Most state variables are held
as "amount per cell area" (column quantities). There are two area bases,
and the multiplication that recovers the total in a cell differs.

| Basis | Fields | Total in the cell |
|---|---|---|
| Pore area (the part of the cell water can occupy) | H, Hs, Hrs, Hss, Hd, Wd, Bf, Bd, cq (probe column) | value × gv × wfrac × A |
| Geometric area (the cell itself) | Sw, Hi, Hl, Hb, B, Cg, Hg (subsurface family) | value × A |

A is the geometric cell area, gv the effective area fraction of
[Geographic Information](geoinfo.md) and wfrac the
[channel width](channel.md) factor (1 without the width feature). Without
building occupancy or channel width the two bases coincide. To check a
basin-wide total quickly, the S columns of `Log.txt` and the budget CSV
of each process (`wq.csv`, ...) are more reliable than summing rasters.

**Reading cells with channel width or buildings**. On cells with a
subgrid channel width (f_w = min(W/Δ, 1) < 1) or a building void ratio
(gv < 1), column quantities such as H, Hs and cq are **the values of the
part of the cell that water can occupy** (inside the channel, outside the
buildings), and only part of the cell is wet. The following conversions
are then needed (gv and f_w are written together as A0000; the f_w in
A0000 is the area fraction the model actually uses,
min(W × L_ch / (Δx Δy), 1): W/Δ on straight-channel cells, and dependent
on the in-cell channel length L_ch on diagonal and end cells;
[Channel models](channel_models.md) §2).

| Quantity wanted | Conversion |
|---|---|
| cell-average depth (to smooth an inundation map) | H × A0000 |
| water volume of the cell | H × A0000 × A (on σ-section cells the rectangular-equivalent depth vh × gv × f_w × A, as in the S column of the log) |
| wet area / inundated area | Σ A0000 × A over the cells with H > threshold |
| eroded / deposited bed volume | (Z − Z0000) × f_w × A (bed changes by bedload and suspended sediment are concentrated on the channel bed f_w × A) |
| Z and Sd on channel cells | elevation and soil thickness of the channel bed (not cell averages) |

The run statistics (H9999, D9999, F9999) are likewise in-channel /
outside-building values painted over the whole cell. To exclude channel
cells narrower than the cell from an inundation hazard map, separate them
with the channel mask (fn_rw). Concentrations (C, Hs/(H+Hs)) are per
volume and need no conversion.

**Concentrations are derived**. The water-quality C (mg/L) and sediment
concentrations are column quantities divided by depth, meaningful only in
wet cells. The model does this conversion internally with the σ grid and
channel width taken into account, so use the written concentration as it
is rather than redoing the division from the written column and depth.
Dry cells are written as concentration 0, which does not mean zero
residual mass (check the column quantity or the budget CSV).

**State not written as rasters**. Some internal states (the mass pool of
retention ponds, the fully mixed pool of dams/lakes, the conduit ledger,
...) are not written per cell; they appear as domain totals in the budget
CSV of the process. Quantities needed as time series at a point (cq, ...)
have columns in the [probes](record.md). Raster outputs are for
visualization and analysis; a run cannot be restarted from them. Use the
save files of [Suspend and Restart](restart.md) for that.

**Relation to numbers 0000 / 9998 / 9999**. State fields are written in
three series, `0000` (start), `0001-` (regular) and `9998` (final state);
`9999` exists only for fields that have their own statistics flag such as
H9999. Automatic and riding fields have no run statistics except where
stated (Wd9999, Swi9999, ...). If you need the run maximum of such a
field, refine `dt_file` and compute it in post-processing.
Cells of the sea mask (fn_sw) are excluded from the period statistics,
and the sea area of the 9999 series is 0. In the state fields (H, E, Z)
the sea area holds the boundary representation of the tide (H = hsea0,
E = tide level, Z = tide level − hsea0), not the sea depth or the seabed
([Tide](tide.md)). Restrict aggregates such as the inundated area to the
land, X0000 = 1 (as in the inundated-area row of the quick reference).

### Quick reference: what you want to see and how to get it

A reverse lookup from "I want to see this quantity". Three ways:
**automatic** = written once the process is enabled, **flag** = set
`f_out_*` to 1, **computed** = derived in post-processing from the raster
files. Formulas operate cell by cell on rasters of the same time; times
come from `FILENUMBER.csv`.

| Quantity | How | File (flag) | Computation / notes |
|---|---|---|---|
| Inundation depth | flag (default on) | H (f_out_h) | depth on the pore-area basis (m); on channel-width and building cells the in-channel / outside-building value (cell average = H × A0000) |
| Maximum depth and its time | flag (H9999 default on) | H9999 (f_out_hmax), Ht9999 (f_out_hmaxt) | Ht9999 in minutes from the time origin t = 0 (including `t0`; from the start when `t0` = 0) |
| Water level (elevation) | flag or computed | E (f_out_e) | E = Z + H, with Z from Z0000 (or the Z of the same time under morphodynamics) |
| Flow speed | flag or computed | V (f_out_vv), components u / v (f_out_u / v) | V = √(u² + v²) |
| Unit-width discharge | flag or computed | Q (f_out_qq), components m / n (f_out_m / n) | Q = √(m² + n²); Q ≈ H × V (except on channel-width and section-shape cells; on width cells Q, m and n are the channel discharge spread over the cell width; [Channels](channel.md#output-and-monitoring)). In a river with sloping banks represented by a few cells, H × V is about 10 % larger than the actual discharge ([test/rivsect](../../../test/rivsect/en/README.md#limitations)) |
| Flow direction | flag or computed | Qd (f_out_qd) | direction of the discharge: angle from the x axis (east) (rad, −π to π); v is positive south, so on a north-up map the angle is clockwise (+π/2 for flow toward the south); atan2(n, m) from m, n gives the same. Where the depth varies across the flow (near banks), the direction of the velocity u, v is tilted from it by a few degrees toward the deep side ([ENC grid](encgrid.md#4-reconstruction-of-the-cell-velocity) §4) |
| Maximum speed / discharge with time and direction | flag | V9999 (f_out_vvmax), Q9999 / Qt9999 / Qd9999 (f_out_qqmax family) | — |
| Fluid force (building damage index) | flag or computed | F9999 (f_out_fmax), Fd9999 (f_out_fdmax) | run maximum is F9999; the instantaneous value is H × V² (clear water only; see the definitions of F9999 / Fd9999 for mixtures, driftwood and debris). × 1000 for force per unit width (N/m) |
| Inundation duration / arrival time | computed | — (the H series) | duration = number of frames above a threshold (e.g. 0.01 m) × dt_file; arrival = time of the first frame above it. Use a fine dt_file |
| Inundated area / extent | computed | — (H, X0000, A0000) | Σ A0000 × cell area over cells with X0000 = 1 and H > threshold (cell count × cell area without A0000). Maximum extent: the same test on H9999 |
| Froude / Courant number | flag | Fr (f_out_fr), Cn (f_out_cn) | sub/supercritical regime, time-step check |
| Rainfall intensity | flag | Pr (f_out_pre) | intensity of the liquid precipitation reaching the ground (mm/h): the given precipitation × runoff_rate after the elevation correction, interception and the rain/snow split (the same quantity as the precipitation entering the water budget; [Rainfall and meteorology](forcing.md#output-and-monitoring)) |
| Ground elevation / morphological change | flag (Z0000 always) | Z (f_out_z) | erosion/deposition thickness = Z(time) − Z0000 (negative = erosion); volume = × f_w × A (on channel-width cells the change of the channel bed), with [Sediment and Morphodynamics](geomorph.md) enabled |
| Subsurface storage / water table | flag | Hg (f_out_hg; also Hg2 / Hgc / Hgs / Cg) | Hg is a column-equivalent depth (m). Saturated thickness = Hg / sy0; water table ≈ ground − soil thickness + Hg / sy0 (lateral / Green-Ampt configurations; see the figure in [Groundwater](gwflow.md)) |
| Soil thickness | automatic | Sd | only when a model that uses sd is enabled |
| Fixation degree | automatic | Fx | 0 to 1; only with f_fixation ([Sediment and landform change](geomorph.md)) |
| Bed composition | automatic (Fa by flag) | Dm, Fa1_... (f_out_bmix) | mean grain size of the exchange layer (m) and the fraction of each size class; only with f_bedmix ([Sediment and landform change](geomorph.md)) |
| Cumulative bedrock incision | automatic | Ri | total plucked and abraded thickness by flowing water (m); only with f_rockinc. The bedrock surface is Z − Sd ([Sediment and landform change](geomorph.md)) |
| Snow water equivalent | automatic | Sw | mm of water ([Snow](forcing.md)) |
| Soil Water Index | automatic | Swi / Swi9999 / Swit9999 | mm ([Soil Water Index](swi.md)) |
| Ponding depth of paddy fields (paddy-field storage) | automatic | Hpn / Hpd | m above the field surface; the ledger of the paddy fields is paddy.csv ([Paddy-field storage](paddy.md)) |
| Sediment column / concentration / flow depth | flag or computed | Hs (f_out_hs), D9999 / Dt9999 (f_out_dmax family) | volume concentration = Hs / (H + Hs); instantaneous flow depth = H + Hs, run maximum D9999 |
| Slope safety factor | flag | Fs / Fs9999 (f_out_fs) | −1 = not evaluated |
| Driftwood / debris distribution and reach | flag | Hd / Wd / Wd9999 (f_out_hd, wd), Wj (f_out_wj), Bf / Bd / Bd9999 / Bs (f_out_hbd, wbd, bds) | reach = Wd9999 / Bd9999 (run maximum of moving + deposited); wood jammed at structures is Wj |
| Where ships and cars that are swept away go, as probabilities | automatic (f_df_out = 0 stops it) | Pf1_..., Ps1_..., Pt1_9999 | with [Where drifting objects go](drifters.md) enabled; one number per group. The shares by zone over time are in `drifters.csv` |
| Share of standing trees, how close they are to falling | flag | Vs / Vm9999 (f_out_vgs) | with [Trees washed out and overturned](vegloss.md). The trees of a cell with Vm9999 above 1 were overturned. The lost area over time is in `vegloss.csv` |
| Water-quality concentration / pools | automatic (Cg by flag) | C, B, Cg (f_out_hg) | run-maximum concentration from the C series in post-processing; total mass from `wq.csv`, point time series from probes ([Water Quality](wq.md)) |
| Surface / subsurface salt water | flag | Hss (f_out_h), Hgs (f_out_hg) | with [Salt Water](salt.md) enabled. The total volumes and the inflows and outflows are in `salt.csv` |
| Retention-pond depth | flag | Hrs (f_out_hrs) | — |
| Glacier / lava thickness | automatic | Hi, Hl | [Glacier](glacier.md), [Lava Flow](lavaflow.md) |
| Lava temperature | automatic (temperature mode f_lvtemp = 1) | Tl | [Lava Flow](lavaflow.md) |
| Totals (storage, mass) | ledger rather than computed | S columns of `Log.txt`, the CSV of each process | more reliable than summing rasters (the area-basis differences are already handled) |

## Screen and log display columns (f_disp_\*)

The time, the conserved quantity S, Runge, and ex_flux are always
displayed; the columns of field maxima are selectable: `f_disp_h`
(h_max, default on), `f_disp_vv` (V_max, default on), `f_disp_cn`
(Cn_max, default on), `f_disp_qq` (Q_max, default off).
`f_disp_debug = 1` displays the S column with all significant digits
(for balance debugging and regression tests). For how to read the
columns, see [Tutorial Step 1](../../../tutorials/wave/en/README.md#running).

## Changes that altered results (for comparing with earlier versions)

With the same input, versions before the following dates give different results. As a guide when comparing with
results run earlier, the main changes to the output formats are listed (newest first). The development record
(developer.md) is in Japanese. The changes to the time columns of the measurement and structure CSV files are in the
tables of [Measurement](record.md#changes-that-altered-results-for-comparing-with-earlier-versions) and
[Hydraulics of structures and boundaries](hydraulics.md#8-changes-that-altered-results-for-comparing-with-earlier-versions).

| Date | What changed | Effect on the results | Development record |
|---|---|---|---|
| 2026-12-31 | The run stops before the computation starts if the groups of a settings file have a mistake such as a misspelt name, a missing `/` or an unclosed quotation mark, a setting outside the groups, or a second group with the same name ([Messages about mistakes](../users_guide.md#messages-about-mistakes)) | Runs with a mistake in the settings file. Before, the settings of a group that may be left out (boundary conditions, internal hydraulic structures, levee breaches and others) were ignored without a message and the run went on, `dt = 1/10` was read as 1, and the second of two groups with the same name was ignored. Two correct ways of writing now stop as well: one string split over two lines, and a note in the form `name = value` outside the groups | §276 |
| 2026-12-31 | The run stops before reading the values if a text table is not `nx` columns by `ny` rows, or has an empty cell or a `/` ([Rules for text tables](#rules-for-text-tables)) | Runs that read only the north-western part of a larger table, runs that read a table with notes to the right of it or below it, and runs that read a table with an empty cell or a `/`. Before, they went on without a message: notes were skipped, and an empty cell and the cells after a `/` took the value one row to the north | §274.2 |
| 2026-12-31 | The last group is read even if a settings file does not end with a line break ([How to read a parameter file](../users_guide.md#how-to-read-a-parameter-file)) | Runs built with gfortran whose settings file has no line break after the last `/`. Before, if the last group was one that may be left out (boundary conditions, internal hydraulic structures, levee breaches), its settings were ignored without a message. With other groups the run stopped with an error | §274.1 |
| 2026-12-17 | The `t(s)` of `FILENUMBER.csv` is written wider with 3 decimals when it does not fit the width of 15 ([Output file scheme](#output-file-scheme)) | `FILENUMBER.csv` of times of 1×10¹¹ s (about 3170 years) or more. Before, `t(s)` was `***************`. The output of times that fit the width does not change | §160.5 |
| 2026-12-02 | The time string in `Log.txt`, on the screen and in the second column of `FILENUMBER.csv` is written in other formats of the same width of 12 characters from 1000 hours (`hhhhhh:mm:ss`, `hhhhhhhhh:mm`, hours only) ([Output file scheme](#output-file-scheme)) | `Log.txt`, the screen and `FILENUMBER.csv` of times of 1000 hours or more. Before, the hours field was `***` from 1000 hours (`***:00:00.00`), and from about 68 years the minutes and seconds fields were `**` too. The output below 1000 hours does not change | §160 |

The § numbers of the development record are sections of docs/developer.md.
