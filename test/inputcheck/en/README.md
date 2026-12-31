# test/inputcheck — Mistakes in settings files and tables are found, and the message shows where they are

> English mirror of test/inputcheck/README.md. The Japanese file is the master copy.

[日本語](../README.md)

This test checks how ENCflow deals with mistakes that easily happen in settings files written by hand and in tables
exported from a spreadsheet. With 61 short runs it looks at four things.

- A settings file that does not end with a line break is read up to its last group.
- A misspelt group name, a missing `/` at the end of a group and similar mistakes in a settings file stop the run, and the
  message shows the line of the mistake. Correct settings give the same results in whatever way they are written.
- When a text table is not `nx` columns by `ny` rows, or has an empty cell, the run stops and the message shows where the
  mistake is. A correct table gives the same results in whatever way it is written.
- The place where the program was started (the current directory) appears on the first line of the screen.

All 61 runs behave as expected. The results of the correct ways of writing (8 for the settings files and 12 for the tables)
do not differ by a single byte, and all mistakes (15 in the settings files and 16 in the tables) stop the run with a message
that shows where they are. There is one exception in the wording: a table that still has a line of column headings is reported
as having the wrong number of rows, not as having headings.

The rules for tables are in [Input and output formats](../../../docs/en/users_guide/io.md#rules-for-text-tables), and those
for settings files in the [User's Guide](../../../docs/en/users_guide.md#how-to-read-a-parameter-file).

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Criteria](#criteria)
- [Results](#results)
- [Limits](#limits)
- [Running](#running)
- [Related documents](#related-documents)

## Setup

![Setup: the grid and the elevation table, and line 3 of the table written correctly and with mistakes](figs/setup.svg)

**Figure 1** Setup. (a) The grid of 10 columns × 8 rows and the values of the elevation table. Every cell has a different
value, so the values read show which part of the table was read. The blue frame is the source and the orange frame is the
pump (only in the runs of the settings files). In the grey cells the domain mask is 0 in the runs of the tables. (b) Line 3
of the elevation table written in correct ways and with mistakes. ⏎ marks the place where a new line starts.

| Item | Value |
|---|---|
| Grid | 10 columns × 8 rows, Δx = Δy = 10 m. The edges of the domain are walls |
| Elevation | 10 + 0.01 i + 0.1 j (m) in cell (i, j) (i counts columns from the west and j rows from the north, both from 1) |
| Initial water level | 12 m (a pond at rest, 1.10–1.89 m deep) |
| Computation | Δt = 0.5 s, 120 s |
| Runs of the settings files | Source 8 m³/s, pump 2 m³/s (out of the domain), rain 360 mm/h. The 7 groups are written in separate files |
| Runs of the tables | Elevation (real numbers), domain mask (integers) and 2 rainfall maps (read one at a time during the run) |

The 61 runs form seven sets. `make_input.py` writes the input into `data_inputcheck/`.

| Set | Runs | What they are |
|---|---|---|
| The last line break | 3 | The original settings `set`, a copy `set_nonl` with only the last line break of the 7 files removed, and a copy `set_ignored` without the groups of the source and the pump |
| Correct settings files | 8 | CRLF line ends, a BOM at the start, names in capital letters, `&end` in place of `/`, each group in one line, notes outside the groups with an empty group and a spare group (`&list_precip_2`), the marks `'` `"` `&` `/` `=` inside comments, and all 7 groups in one file |
| Settings files with a mistake | 15 | Mistakes in names, `&`, `/`, quotation marks and the place of a setting (table in the results section) |
| Settings files without `fn_boundary` | 2 | `set_nofn`, where it was forgotten, and `set_off`, which switches it off with `fn_boundary = ''` |
| Correct tables | 12 | Single blanks, aligned columns, tabs, CSV, CSV with CRLF line ends, an extra comma at the end of each line, rows wrapped after every 4 values, exponents, repeated values written as `5*10.0`, empty lines, no line break after the last row, lines of exactly 65,536 characters (long lines are read in pieces of this length) without a line break after the last row |
| Tables with a mistake | 16 | 5 wrong sizes, 6 mistakes in line 3 of the elevation table, a title, headings, a BOM, one column too many in the domain mask, and one row missing in the second rainfall map (table in the results section) |
| The line with the place | 5 | A directory name with a blank, the target of a symbolic link, a start without a shell, and a mistyped settings file name (on the command line and in `fn_initial` inside `param.txt`) |

## Theory

**Do the settings take effect?** In a pond with walls around it, a source $`Q_s`$ and rain $`r`$ come in and a pump $`Q_p`$
takes water out. From the water balance, the mean water depth $`S`$ rises along a straight line ($`A`$ is the area of the
pond and $`S_0`$ the initial mean depth).

```math
S(t) = S_0 + \left(\frac{Q_s - Q_p}{A} + r\right) t
```

With $`S_0`$ = 1.495 m, $`A`$ = 8,000 m², $`Q_s`$ = 8 m³/s, $`Q_p`$ = 2 m³/s and $`r`$ = 10⁻⁴ m/s, the depth is 1.597 m
after 120 s. The source and the pump are groups that may be left out, so there is no error if they are overlooked. The depth
then rises by the rain alone and is 1.507 m after 120 s. The difference of 0.090 m tells the two apart. When only the source
is lost (the settings without `fn_boundary`), the pump and the rain are left. The depth then follows the line with
$`Q_s`$ = 0 and falls to 1.477 m after 120 s.

**Why check the settings files before reading them?** Fortran's namelist read skips everything up to the group it is looking
for (`&` and the name) without a word. A group whose name has one wrong letter, or a setting written behind the `/`, is simply
not read, and there is no error. A `/` outside quotation marks ends the group wherever it stands, so `dt = 1/2` is read as 1
and the settings after it are not read. Nothing shows this after the read, so ENCflow looks through the whole file first.

**Why count the values of a table before reading it?** Fortran's list-directed read (`read(un,*)`) reports no error for a wrong table as long as it
finds the number of values it asks for. Figure 2 shows the elevations that it takes when nobody counts.

![Elevations read without counting: only the north-western part, the value one row north, a shift to the right](figs/silent.svg)

**Figure 2** Elevations read without counting the values. (a) When `nx` and `ny` are smaller than the table, only its
north-western part becomes the terrain. (b) An empty cell is skipped without a value, so the value one row north stays.
(c) A `/` ends the reading of the row there, so the remaining cells keep the values one row north. (d) A blank inside a
number adds one value, and the rest moves one cell to the right. None of these is an error, and the run goes on with a
different terrain.

The results are compared with ENCflow's own rules for input and with the water balance above. There is no literature behind
them.

## Criteria

`Check_inputcheck.py` makes the 61 runs, checks 67 items and stops if any of them fails (exit code 1).

**1. The last line break of settings files**

- 1a. All 12 result files of `set` and `set_nonl` are identical byte for byte (leaving out the copies of the settings files).
- 1b. The mean water depth of `set_nonl` agrees with the straight line of the theory at all seven times, 20 s apart.
- 1c. The mean water depth of `set_ignored` agrees in the same way with the line for the rain alone (this confirms that
  overlooked groups can be told apart).

The tolerance of 1b and 1c is 10⁻⁴ m, because the log gives the depth to 4 decimals.

```math
\left\lvert S - S(t) \right\rvert \le 10^{-4}\ \mathrm{m}
```

**2. Text tables**

- 2a. For the 12 correct ways, the exit code is 0 and all result files are identical byte for byte with those of `space`
  (separated by single blanks). The elevations and the mask that `space` read (Z0000 and X0000) are the values written.
- 2b. For the 16 mistakes, the exit code is 1, the message that shows the place of the mistake appears (table in the results
  section), and the first output (H0001) is not written.

**3. The line with the current directory**

- 3a. In all 61 runs the line `main: working directory: …` appears exactly once. In serial runs it is the first line.
- 3b. For a directory name with a blank, the target of a symbolic link and a start without a shell (the environment variable
  PWD still names another place), the place shown is the place where the program was started. For the link it is the same
  path as the shell's `pwd` (or the real path, if `mpirun` changed to it before starting the program).
- 3c. For a mistyped settings file name, on the command line or inside `param.txt`, the exit code is 1 and the error
  message is a single line (no list of calls follows).

**4. Mistakes in settings files**

- 4a. For the 8 correct ways, the exit code is 0 and all result files are identical byte for byte with those of `set`. There
  is no notice about a group that is not read.
- 4b. For the 15 mistakes, the exit code is 1, a single line shows the place of the mistake (table in the results section),
  and the first output (H0000) is not written.
- 4c. `set_nofn` gives a one-line notice that the group of the source is not read, and the run goes on to the end. `set_off`
  gives no notice. In both, the mean water depth agrees with the line without the source (the tolerance is that of 1b).

`Run_MPI.sh N` checks all of 1 to 3 and four runs of 4 with N ranks (default 2), which makes 40 runs and 46 items. Each rank
reads its own rows of the rainfall maps. Every rank reads the settings files in the same way, so the rest of 4 is checked only
in serial runs. The grid has 8 rows, so N ≤ 4.

## Results

![Results: the mean water depth over time and the straight lines of the theory](figs/storage.svg)

**Figure 3** Mean water depth. The settings without the last line break (●) lie on the line for the source, the pump and the
rain, and the settings without the two groups (■) on the line for the rain alone.

| Criterion | Result |
|---|---|
| 1a with and without the line break | all 12 files identical |
| 1b `set_nonl` | 1.5970 m after 120 s (theory 1.5970 m); no difference at the seven times (4 decimals printed) |
| 1c `set_ignored` | 1.5070 m after 120 s (theory 1.5070 m); likewise no difference |
| 2a 12 correct ways | all the same results; elevations and mask as written |
| 2b 16 mistakes | all stop and show the place of the mistake (table below) |
| 3 the line with the place | correct in all 61 runs; the mistyped name stops with a one-line error |
| 4a 8 correct settings files | all the same results as `set`; no notice |
| 4b 15 settings files with a mistake | all stop and show the place of the mistake (first table below) |
| 4c settings without `fn_boundary` | a notice only when it was forgotten; both 1.4770 m after 120 s (theory 1.4770 m), no difference |

These are the messages for the 15 mistakes in the settings files (the part after `ERROR: list_…:`, without the directory
names).

| Mistake | Message |
|---|---|
| Group name misspelt | `line 2 of boundary.txt: there is no group named &list_bound_sorce (did you mean &list_bound_source?)` |
| Name of a group that does not exist | `line 2 of precip.txt: there is no group named &list_rainfall (see examples/List_samples for the names)` |
| No `/` at the end | `&list_struct_pump (line 2 of structure.txt) has no / at its end` |
| A full-width `/` at the end | `&list_bound_source (line 2 of boundary.txt) has no / at its end; the / in line 5 is a full-width character` |
| Quotation mark not closed | `line 18 of param.txt: the quotation mark is not closed` |
| A fraction (`dt = 1/2`) | `line 10 of param.txt: a / outside quotation marks ends the group, so the rest is not read: dt = 1/2 (write 0.1 for 1/10, …)` |
| A unit without `!` (`8.0 m3/s`) | `line 4 of boundary.txt: a / outside quotation marks ends the group, so the rest is not read: src_val(:,1,1) = 0, 8.0 m3/s (…)` |
| A setting behind the `/` | `line 5 of record.txt is outside the groups and is not read: pbxy(:,1) = 3, 3 (write it before the end of &list_record in line 4, or begin it with ! if it is a comment)` |
| No `&`, or a full-width `＆` | `line 2 of boundary.txt is outside the groups and is not read: list_bound_source (a group begins with a half-width & and its name, with no space between them)` |
| Two `&` | `line 2 of boundary.txt: put only one & in front of the group name` |
| A full-width space right after the name | `line 2 of boundary.txt: put a half-width space or a line break right after &list_bound_source` |
| The same group written twice | `&list_bound_source is written twice in boundary.txt (lines 2 and 6), and only the first one is read` |
| A note without `!` in the last group | `namelist read failed: Cannot match namelist object name closed` |
| Variable name misspelt | `namelist read failed: Cannot match namelist object name src_vall` |

- The last two are found by the namelist read, not by ENCflow's own check. The words after `namelist read failed:` are those
  of gfortran and differ between compilers.
- When `fn_boundary` is forgotten, the notice is the following line on the screen (with MPI only rank 0 prints it, and it
  begins with `WARNING (rank 0):`). The run goes on, so you miss it unless you look at the screen.

```text
WARNING: list_sysparam: &list_bound_source (line 48 of param.txt) is not read, because fn_boundary is not written in &list_sysparam
```

These are the messages for the 16 mistakes in the tables (the part after `fileio:`, without the directory names).

| Mistake | Message |
|---|---|
| `nx` smaller or larger than the number of columns | `line 1 of mask.txt has 10 values, but nx = 8` (`nx = 12` when larger) |
| `ny` smaller or larger than the number of rows | `mask.txt has 8 rows, but ny = 6` (`ny = 9` when larger) |
| `nx` and `ny` swapped | `line 1 of mask.txt has 10 values, but nx = 8` |
| One value missing in line 3 | `line 3 of z.txt has 9 values, but nx = 10` |
| One value too many in line 3 | `line 3 of z.txt has 11 values, but nx = 10` |
| A blank inside a number (`10. 34`) | `line 3 of z.txt has 11 values, but nx = 10` |
| An empty cell | `line 3 of z.txt has an empty cell at column 4` |
| A `/` in place of a value | `line 3 of z.txt has a slash (/), which is not part of a number` |
| A word in place of a value (`nodata`) | `cannot read row 3 of z.txt (file truncated or malformed): Bad real number in item 4 of list input` |
| A title in line 1 | `line 1 of z.txt has 1 values, but nx = 10` |
| Column headings in line 1 | `z.txt has 9 rows, but ny = 8` |
| "CSV UTF-8" of Excel (a BOM at the start) | `z.txt starts with a byte order mark (BOM); save it as plain text or CSV without the mark …` |
| One column too many in the domain mask | `line 1 of mask.txt has 11 values, but nx = 10` |
| One row missing in the second rainfall map | `rain2.txt has 7 rows, but ny = 8` |

- Wrong sizes are reported for `mask.txt` because the domain mask is read before the elevation.
- **The message does not say that headings are headings.** There are as many headings as columns, so the line counts as one
  row and the message says that there is one row too many. The run stops at the right file, but you have to look at line 1 of
  the table to find what to correct.
- Mistakes in tables that are read at the start stop the run before the computation begins. The second rainfall map is read
  during the run (just before 60 s), so the computation goes that far.
- With 1, 2 and 4 ranks, `Run_MPI.sh` also passes all 46 items, and the result files of the runs that reach the end are
  identical byte for byte with those of the serial runs.

## Limits

- **Only mistakes in the way of writing are found.** In a table, only the number of values is checked, and in a settings file,
  only the form of the groups and the names of the variables. A table that is upside down, a table in other units, a table with
  rows and columns exchanged when `nx` = `ny`, and settings with a wrong order of magnitude or a wrong place are not found. Make
  a map of Z0000 and compare the amount of water with a hand calculation to check them.
- A group that is not read is reported only when its `fn_*` is not written. A group left in `param.txt` while `fn_*` names
  another file, and a group that the chosen model does not use, are not reported.
- Some ways of writing stop the run although they are correct as a namelist: one character string split over two lines, and a
  note outside the groups in the form `name = value` or beginning with `list_`.
- A file name without quotation marks and a unit right behind a number (`2.5m`) are stopped by the namelist read. gfortran
  stops there, but LLVM flang accepts them as values. This test does not look at them.
- Only text tables are covered. Wrong sizes of GeoTIFF and bil files are not tested.
- Only small tables are used. The time that the check takes for a large table is not measured.
- Overlooking the last group when the last line break is missing is a problem of gfortran. All items of the serial runs were
  confirmed to pass with gfortran 9, 13 and 14 and with LLVM flang 20. Other compilers were not tried.

## Running

```bash
cd test/inputcheck
./Run.sh             # serial (a few seconds)
./Run_MPI.sh 2       # MPI with 2 ranks (up to 4; about 30 seconds)
python3 Fig.py en    # redraw the figures (uses numpy and matplotlib)
```

The screen output of each run is kept in `logs/`.

## Related documents

- [Input and output formats — Rules for text tables](../../../docs/en/users_guide/io.md#rules-for-text-tables)
- [User's Guide — How to read a parameter file](../../../docs/en/users_guide.md#how-to-read-a-parameter-file) and
  [Running a computation](../../../docs/en/users_guide.md#running-a-computation)
- [Tutorial 3: make your own case](../../../tutorials/new_case/en/README.md) (making a table by hand and correcting mistakes)
- [test/prmap](../../prmap/en/README.md) (rainfall maps are used at the right times)
- The records of the design are in [developer.md §274](../../../docs/developer/274.md) (the last line break, the tables and the
  line with the place) and [§276](../../../docs/developer/276.md) (mistakes in the settings files), both in Japanese
