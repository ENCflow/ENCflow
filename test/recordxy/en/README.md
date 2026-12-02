# test/recordxy — coordinates in the headers of the measurement CSVs (cell indices and real coordinates)

English mirror of [test/recordxy/README.md](../README.md)

This check verifies that the coordinates written in the header at the top of the probe and transect CSVs of the
measurement (`fn_record`) are the same real coordinates (x positive east, y positive north) whether the location is
given by cell indices or by real coordinates, and that the same cell is recorded (developer.md §163). Cell rows are
counted from the north and the real y is positive north, so the header converts the cell center into real coordinates
with the north–south direction reversed. The conversion is checked on a grid with local coordinates without a
georeference (origin at the south-west corner) and on a grid with absolute coordinates of a projected coordinate
system. There is no reference; `Check_recordxy.py` decides pass or fail.

## Setup

| Item | Value |
|---|---|
| Grid | 8 columns × 12 rows, Δx = 100 m, Δy = 50 m (different sizes in x and y, so that a swap of x and y is also found). Flat ground (10 m) |
| Initial depth | 1.0 + 0.01 i + 0.1 j (m) in cell (i, j) (i from the west column, j from the north row, starting at 1). The depth of the first record tells which cell was recorded |
| Georeference | Local coordinates (no georeference; origin at the south-west corner) and absolute coordinates of a projected coordinate system (bil + hdr; the outer edge of the north-west corner at (500000, 4000600)) |
| Probes | Cells (1, 1), (8, 12), (3, 2) and (6, 9) |
| Transects | Cells (2, 1) → (2, 12), (1, 5) → (8, 5) and (2, 3) → (7, 11) |
| Time | dt = 1 s, 4 s (recorded every 1 s) |
| Runs | `param_local_cell.txt`, `param_local_xy.txt`, `param_geo_cell.txt`, `param_geo_xy.txt` (2 grids × 2 ways of giving the location; the real coordinates are those of the centers of the same cells) |

## Checks (Check_recordxy.py)

For each grid, the run with cell indices is compared with the run with real coordinates.

1. The cell indices in the header (ix, iy; for transects ixR, iyR, ixL, iyL) equal the given cell indices (with real
   coordinates, the cell found from the coordinates is the same cell)
2. The coordinates in the header (x, y; for transects xR, yR, xL, yL) equal the real coordinates of the center of that
   cell in both runs (difference 0.0015 or less; the header is written with 3 decimals)
   - Local coordinates: ((i − 0.5) Δx, (ny − j + 0.5) Δy)
   - Georeference: (xul + (i − 0.5) Δx, yul − (j − 0.5) Δy) ((xul, yul) is the outer edge of the north-west corner)
3. The depth of the first probe record (t = 0) equals the initial depth 1.0 + 0.01 i + 0.1 j of that cell (the
   recorded cell is the one in column i from the west and row j from the north)
4. All the probe records (the lines not starting with `#`) are identical between the two ways of giving the location

| File | Contents |
|---|---|
| `make_input.py` | Writes the initial depth (text and bil) and the georeferenced ground elevation (bil + hdr) to `data_recordxy/`. Called at the start of Run.sh and Run_MPI.sh |
| `Run.sh` | Runs the 4 cases serially and checks them (less than a second each) |
| `Run_MPI.sh N` | Runs the same 4 cases with N ranks, applies the same checks and compares the probe and transect CSVs byte by byte with np = 1 (12 rows, so N ≤ 6) |
| `Check_recordxy.py` | The checks above |

## Not checked

- **Latitude–longitude grids**: the header on a grid georeferenced in latitude and longitude (degrees) is not checked.
  The header is written with 3 decimals (0.001 degree is about 100 m), so on such grids check the location with the
  cell indices ix and iy ([Measurement](../../../docs/en/users_guide/record.md)).
- **Discharge of transects**: the discharge values of transects are checked in [fluxline](../../fluxline/en/README.md).

## Related documents

- [docs/en/users_guide/record.md](../../../docs/en/users_guide/record.md) — measurement (meaning of the header lines)
- [docs/en/users_guide/coordinates.md](../../../docs/en/users_guide/coordinates.md) — coordinate systems (cell indices and real coordinates)
- developer.md §163 (record of this check, in Japanese), §36 (real coordinates in the measurement)
