# test/prmap — Time units of rainfall maps, the runoff rate and the time column

> English mirror of test/prmap/README.md. The Japanese file is the master copy.

[日本語](../README.md)

Uniform rain falls on a flat closed domain of 4 × 8 cells, and the domain-mean depth S in Log.txt must agree with the
rainfall intensity summed over the steps within a relative 1e−9. This checks how the accumulation time of the values in
rainfall maps `dt_mapunit(_c)` and the interval of the map files `dt_maplist(_c)` are interpreted, how the runoff rate
`runoff_rate` is applied, and that rain increasing with time (prtype = 1, 2) is built again every `dt_prupdate` and held until
the next update, with the last value of the series continuing from its last time on. It also checks that other forms of
the same setting, `dt_prupdate`, and a save and restart in the middle of a frame and between precipitation updates give a
bit-identical Log.txt, that the output Pr is in mm/h including the runoff rate, that with the fixed interception rate of
rainfall interception the interception is applied only once, when the map is rebuilt (also after a save and restart),
that the rain from map files is placed only on land cells inside the domain and is 0 on sea cells and cells outside the
domain, that NaN on land cells of a map file becomes 0 and their number is shown, that a negative value on a land cell, a
file missing from the list and an empty line inside the list stop the run, that NaN on a land cell of the distributions read
together with the rain (fixed interception rate, maximum storage of the initial loss, air temperature) also stops the run,
that frames are read the same way from bil and GeoTIFF, that a list with more files than can be open at once is read, that
the adopted values are shown, that the time column of Log.txt and FILENUMBER.csv in long runs stays 12 characters wide without overflowing, that the numeric time columns of FILENUMBER.csv, the probe, transect, dam and culvert files and summary.csv
keep their decimals for times that do not fit the width, and that the regular outputs and the records continue to the end
of the run even when `tt / dt` exceeds the largest default integer, while a setting whose number of steps exceeds it stops
at start-up, and that FILENUMBER.csv and the CSV files of the records keep their rows up to the moment just before a run is
stopped by force (no reference is used). The settings are in the chapter [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md#precipitation-list_precip)
(interception in [Rainfall interception](../../../docs/en/users_guide/forcing.md#rainfall-interception-list_intercept) of the same chapter),
the time column and what remains [when a run is stopped part-way](../../../docs/en/users_guide/io.md#when-a-run-is-stopped-part-way)
in [Input and output formats](../../../docs/en/users_guide/io.md#output-file-scheme), and the output window in
[Time management](../../../docs/en/users_guide/time.md#display-and-output-intervals).

The largest relative difference of S over the 21 configurations is 4.0e−10 or less, in every case within the rounding of the
14 digits shown in Log.txt. That is 9 orders of magnitude away from the difference a mix-up of units would give (×24, ×60
or the inverse; a relative difference of 0.96 or more). All 121 items of the check pass.

**Contents**

- [Setup](#setup)
- [Theory](#theory)
- [Pass criteria](#pass-criteria)
- [Results](#results)
- [Limitations](#limitations)
- [How to run](#how-to-run)
- [Related documents](#related-documents)

## Setup

![Setup: rainfall intensity per configuration, plan, time axis, steps at a frame boundary](figs/setup.webp)

**Figure 1** Setup. (a) Rainfall intensity reaching the ground in each configuration (after the runoff rate and
interception; mm/h). The band height is proportional to the intensity and the numbers are the intensity; on the right are
the rain in 1.5 h (theory; for p3_mask the rain on land cells) and the configuration whose Log.txt must be bit-identical.
The 12 input-check configurations (the second table below) are not drawn. (b) Plan. On the left, the configurations other
than p3_mask; the dashed lines are the band boundaries at np = 4 (every band has 2 rows). On the right, p3_mask: the first
column is sea, and the fourth column of the third and fourth rows from the north is outside the domain. (c) Time axis: the
prtype = 3 frames, the rows of Log.txt (every 600 s), the output Pr of the runoff-rate configurations, p3_ic and p3_mask
(every 900 s), and the save and restart (◆ marks the rows compared). (d) Steps at a frame boundary. Step
$`i`$ (time $`(i-1)\Delta t \to i\Delta t`$) uses the frame that contains its end time $`i\Delta t`$, so f2.txt starts at
step 180 and only the first frame is 179 steps (1790 s) long.

| Item | Value |
|---|---|
| Domain | 40 m × 80 m (4 × 8 cells, Δx = Δy = 10 m; 2 rows per rank even with np = 4) |
| Topography | Flat (z = 0); roughness n = 0.03 |
| Boundaries | Closed walls on all four sides. In p3_mask the first column is sea (sea mask `sw.txt`; a fixed sea level of 0) and the fourth column of the third and fourth rows from the north is outside the domain (domain mask `mask.txt`; its edges are walls); there are 22 land cells |
| Initial state | Dry ground (h = 0) |
| Forcing | Uniform rain. prtype = 1: constant 4 mm/h (`prval`). prtype = 2: map `prmap.txt` (24 mm in all cells) × multiplier 1 (`prval`). prtype = 3: `f1.txt`–`f3.txt` of the list `maplist.txt` (6, 12 and 0 mm in all cells). `p3_ic*` use the fixed interception rate 0.25 of rainfall interception (`f_icmodel = 1`, `ic_alpha = 0.25`). `*_hold*` build rain increasing with time (prtype = 1: a series that is linear from 0 at 0 min to 18 mm/h at 180 min; prtype = 2: `prmap.txt` × a multiplier on the same line from 0 to 18) again every `dt_prupdate = 30` minutes. p3_mask: `m1.txt`–`m3.txt` of the list `maplist_mask.txt` (6, 12 and 3 mm on land; −9999, NaN and −9999 on sea and outside cells). The input-check configurations are in the second table below |
| Time step | Δt = 10 s |
| Duration | 5400 s (1.5 h); Log.txt every 600 s (S with 14 digits by `f_disp_debug = 1`) |
| Output | Log.txt; the runoff-rate configurations (`*_rr`), p3_ic and p3_mask write the intensity field Pr every 900 s (`f_out_pre = 1`, `dt_file = 900`) |

| Configuration | Setting (`&list_precip`) | Interpretation | Rain in 1.5 h | Log.txt identical to |
|---|---|---|---|---|
| `p2_def` | prtype = 2, nothing given | accumulated over 24 hours (mm/day) = 1 mm/h | 1.500 mm | — |
| `p2_min` | `dt_mapunit = 60` | accumulated over 60 minutes = 24 mm/h | 36.000 mm | — |
| `p2_c1h` | `dt_mapunit_c = "1h"` | a string with a unit | 36.000 mm | p2_min |
| `p2_c60` | `dt_mapunit_c = "60"` | a number without a unit is in minutes | 36.000 mm | p2_min |
| `p2_prio` | `dt_mapunit = 60` and `dt_mapunit_c = "1d"` | `_c` takes precedence: 1 day | 1.500 mm | p2_def |
| `p3_def` | prtype = 3, `dt_maplist = 30` | switched every 30 minutes, values accumulated over the file interval (30 minutes) | 17.967 mm | — |
| `p3_c30` | `dt_maplist_c = "30"` | a number without a unit is in minutes | 17.967 mm | p3_def |
| `p3_unit` | `dt_maplist_c = "0.5h"`, `dt_mapunit = 60` | switched every 30 minutes, values accumulated over 60 minutes (mm/h) | 8.983 mm | — |
| `p3_prupdate` | p3_def with `dt_prupdate = 7` | not used with prtype = 3 | 17.967 mm | p3_def |
| `p3_save` → `p3_restart` | p3_prupdate saved at 2700 s (45 minutes, in the middle of the second frame) and restarted | the current frame is read again right after the restart | 17.967 mm | rows after the restart: p3_prupdate |
| `p1_rr` | prtype = 1 (4 mm/h), `runoff_rate = 0.75` | both the water balance and Pr are 0.75 times (3 mm/h) | 4.500 mm | — |
| `p2_rr` | p2_def with `runoff_rate = 0.75` | likewise (0.75 mm/h) | 1.125 mm | — |
| `p3_rr` | p3_def with `runoff_rate = 0.75` | likewise (9, 18 and 0 mm/h) | 13.475 mm | — |
| `p3_ic` | p3_def with the fixed interception rate `ic_alpha = 0.25` of rainfall interception (`&list_intercept_fixed`) | the rain reaching the ground is 0.75 times (9, 18 and 0 mm/h); interception is applied only at the steps that rebuild the map | 13.475 mm | p3_rr |
| `p3_ic_save` → `p3_ic_restart` | p3_ic saved at 2700 s and restarted | interception is applied once also to the frame read again right after the restart | 13.475 mm | rows after the restart: p3_ic |
| `p3_mask` | the time units of p3_def, with a plan that has sea and outside cells (Figure 1 (b)) and the list `maplist_mask.txt` | rain on land cells only (12, 24 and 6 mm/h, 0 after the list); 0 on sea and outside cells | 20.967 mm on land (S not compared) | — |
| `p1_hold` | prtype = 1, `prval` from 0 at 0 min to 18 mm/h at 180 min, `dt_prupdate = 30` | built again every 30 minutes and held until the next update (0, 3, 6 mm/h; 9 mm/h in the last step at 90 minutes) | 4.525 mm | — |
| `p2_hold` | prtype = 2 (`prmap.txt`, default `dt_mapunit` of 1 day), multiplier `prval` from 0 at 0 min to 18 at 180 min, `dt_prupdate = 30` | 24 mm per day × multiplier gives the same rain as p1_hold | 4.525 mm | — |
| `p1_hold_save` → `p1_hold_restart` | p1_hold saved at 2700 s (45 minutes, between updates) and restarted | the rain at the start of the restart is built at the time of the last update (30 minutes) | 4.525 mm | rows after the restart: p1_hold |
| `p2_hold_save` → `p2_hold_restart` | p2_hold saved in the same way and restarted | the same | 4.525 mm | rows after the restart: p2_hold |
| `p1_end` | prtype = 1, `prval` from 0 at 0 min to 6 mm/h at 60 min (the series ends at 60 min), `dt_prupdate = 30` | 0 and 3 mm/h, then the update at 60 min, exactly at the last time of the series, builds the last value 6 mm/h, which continues after it | 4.517 mm | — |

Of the 12 input-check configurations, the 9 for rainfall maps use the plan and time units of p2_def and p3_def and change
only the map files, the list or the format. The other 3 (ica_nan, ics_nan, temp_nan) combine a uniform rain of 4 mm/h
(prtype = 1) with a distribution of the fixed interception rate, of the maximum storage of the initial loss or of the air
temperature that contains one NaN (temp_nan also has snow, which uses the temperature; the data are made by
`make_frames.py`; NaN of the rainfall maps is in columns 2 and 3 of the second row from the north and in columns 1 and 4 of
the sixth row, and the negative value and the NaN of the other 3 configurations are in column 3 of the fourth row). The 7
configurations that stop check that the run does not go on to the end.

| Configuration | Map files and list | Expected | Rain in 1.5 h | Log.txt identical to |
|---|---|---|---|---|
| `p2_nan` | `prmap_nan.txt` (24 mm; NaN on 4 land cells) | the rain on the NaN cells is 0; the screen shows the number 4 | domain mean 1.3125 mm | — |
| `p3_nan` | `maplist_nan.txt`: `n1.txt` (6 mm; NaN on 4 land cells), `f2.txt`, `f3.txt` | likewise (when the first frame is read) | domain mean 17.221 mm | — |
| `p3_bil` | `maplist_bil.txt`: `b1`–`b3.bil` (the same values as f1–f3.txt; 32-bit floating point with a `.hdr` header); `f_input_mode = 2` | the same rain as text | 17.967 mm | p3_def |
| `p3_gtif` | `maplist_gtif.txt`: `g1`–`g3.tif` (GeoTIFF with the same values; 32-bit floating point, uncompressed, no georeferencing); `f_input_mode = 4` | likewise | 17.967 mm | p3_def |
| `p3_many` | `maplist_many.txt`: 1100 lines of `f1.txt` (6 mm) and 2 empty lines at the end; `Run.sh` runs it with the number of open files limited to 64 | shows 1100 files (the trailing empty lines are not counted); a frame is opened only when it is read | 18.000 mm | — |
| `p2_neg` | `prmap_neg.txt` (24 mm; −1 on 1 land cell) | stops at start-up | — | — |
| `p3_neg` | `maplist_neg.txt`: `f1.txt`, `neg2.txt` (12 mm; −9999 on 1 land cell), `f3.txt` | stops at 30 minutes (step 180), when the second file is read | — | — |
| `p3_nofile` | `maplist_nofile.txt`: `f2_missing.txt` on line 2 does not exist | stops at start-up | — | — |
| `p3_blank` | `maplist_blank.txt`: line 2 is empty | stops at start-up | — | — |
| `ica_nan` | distribution of the fixed interception rate `icalpha_nan.txt` (0.3; NaN on 1 land cell) | stops at start-up | — | — |
| `ics_nan` | distribution of the maximum storage of the initial loss `icsmax_nan.txt` (1 mm; NaN on 1 land cell) | stops at start-up | — | — |
| `temp_nan` | `tempmap_nan.txt`: one air temperature map `temp_nan.txt` (5 °C; NaN on 1 land cell), with snow, which uses the temperature | stops at the first step, when the map is read | — | — |

The three configurations for the time column use the same closed domain of 4 × 8 cells without rain and check the time
string at the start of each row of Log.txt and in the second column of FILENUMBER.csv, and the `t(s)` column of
FILENUMBER.csv. long_rec sets the start time `t0` to 2 million hours and places a depth of 0.1 m with an initial eastward
flow of 0.05 m/s, and also checks the numeric time columns of the CSV files of one probe, one transect, one dam and one
culvert and of summary.csv (the flow turns back at the closed walls, so the discharge of the transect swings between
positive and negative; the dam and the culvert are there only to write their CSV files, and their discharges and water
balance are not checked). long_rec uses `dt` = 1 s, so `tt / dt` = 7.2×10⁹ exceeds the largest default integer
$`2^{31} - 1`$ (about 2.15 billion), and it also checks the conversion of the output window into steps (§160.6). long_steps
is a setting whose number of steps `(tt − t0) / dt` = 2.2×10⁹ exceeds the limit, and it checks that the run stops at
start-up (nothing is computed). stop_rec is long_rec with only the end time `tt` moved 100 million s later. `run_stop.sh`
stops it once the rows of Log.txt have reached 11 minutes (the serial run by force (SIGKILL), the MPI run by the
termination signal (SIGTERM) to mpirun), and the FILENUMBER.csv and the records left behind are compared with those of
long_rec, which runs to its end.

| Configuration | Time step and period | Output | Formats that appear |
|---|---|---|---|
| `long_h` | 1-hour steps over 1100 hours | Log.txt every 50 hours, rasters every 500 hours | `hhh:mm:ss.ss` (below 1000 hours), `hhhhhh:mm:ss` (from 1000 hours) |
| `long_y` | 1-million-hour steps over 1.2 billion hours | Log.txt every 1 million hours, rasters every 100 million hours | `hhh:mm:ss.ss` (0 hours), `hhhhhhhhh:mm` (from 1 million hours), `hhhhhhhhhhhh` (from 1 billion hours; hours only); `t(s)` in the minimal width from 1×10¹¹ s |
| `long_rec` | 1-s steps over 10 minutes from 2 million hours (`t0` = 7.2e9 s; `tt / dt` = 7.2e9) | Log.txt every minute, rasters every 10 minutes, records of the probe (cell (2, 4)), the transect (the 8 cells of column 2 from north to south; westward is positive), the dam (lake (1, 8), release (4, 1)) and the culvert ((1, 1) → (4, 8)) every 10 s | `hhhhhhhhh:mm`; the `t(min)` of the records and the `t(hour)` and `t(min)` of summary.csv in the minimal width |
| `long_steps` | 1-s steps over 2.2 billion s from 0 (2.2e9 steps; beyond the limit) | none (stops at start-up) | — |
| `stop_rec` | the same as long_rec; `tt` is 100 million s later, and the run is stopped part-way after the 11-minute row of Log.txt | the same as long_rec | (formats not compared) |

## Theory

The formulas compared are the input specification of ENCflow itself (developer.md §88 and §160), not formulas from the
literature.

**Rainfall intensity.** The intensity $`r_i`$ of step $`i`$ (it in the code; time $`(i-1)\Delta t \to t_i = i\Delta t`$) is
set by the end time $`t_i`$ (developer.md §88.1). prtype = 1 and 2 build the rain at the update steps of every `dt_prupdate`
and hold the same value until the next update, so the value of the series is the one at the time $`t_{m_i}`$ of the last
update step $`m_i`$. A map value $`M`$ is the rain (mm) accumulated over $`T_u`$, so the
intensity is $`M/T_u`$, and the runoff rate $`\rho`$ scales both the precipitation passed to the water balance and the
output Pr in every prtype (§88.5). The fixed interception rate $`\alpha`$ of rainfall interception also multiplies both of
them by $`1 - \alpha`$ once the precipitation is built ("Number of interception applications" below). When the frame
number $`k`$ of prtype = 3 exceeds the number of files in the list, $`M_k = 0`$.

```math
r_i = \frac{\rho\,(1 - \alpha)}{1000}\times
\begin{cases}
P_1(t_{m_i})/3600 & (\text{prtype} = 1)\\
M\,a(t_{m_i})/T_u & (\text{prtype} = 2)\\
M_k/T_u,\quad k = \lfloor i/n \rfloor + 1 & (\text{prtype} = 3)
\end{cases}
\qquad
m_i = n_u \left\lfloor i/n_u \right\rfloor,
\quad
n_u = \max\left(\mathrm{nint}(60\,\texttt{dt\_prupdate}/\Delta t),\ 1\right)
```

**Accumulation time and interval.** The numbers `dt_mapunit` and `dt_maplist` are in minutes, the strings `_c` carry a unit
(a number without a unit is in minutes), and `_c` takes precedence when both are given. Without either, prtype = 2 assumes
1 day and prtype = 3 the file interval $`T_l`$. $`T_l`$ follows the same rule from `dt_maplist(_c)`, and the frames switch
every $`n`$ steps ($`n`$ = 180 in this check).

```math
T_u =
\begin{cases}
\mathrm{str2sec}(\texttt{dt\_mapunit\_c}) & (\text{when}\ \texttt{\_c}\ \text{is given})\\
60\,\texttt{dt\_mapunit} & (\texttt{dt\_mapunit} \ne 0)\\
86400\ \mathrm{s} & (\text{nothing given; prtype} = 2)\\
T_l & (\text{nothing given; prtype} = 3)
\end{cases}
\qquad
n = \max\left(\mathrm{nint}(T_l/\Delta t),\ 1\right)
```

**Depth in the closed flat domain.** The ground is flat and the rain uniform, so the water surface stays flat, no flow
starts, and the domain-mean depth $`S`$ equals the accumulated rain. With prtype = 3 only the first frame has $`n - 1`$
steps, so the rain in 1.5 h falls slightly short of $`6 + 12`$ = 18 mm.

```math
S(t_N) = \sum_{i=1}^{N} r_i\,\Delta t,
\qquad
S_{\mathrm{p3}}(T) = \frac{\rho\,\Delta t\left[(n-1)M_1 + n M_2 + n M_3\right]}{1000\,T_u}
```

p3_def gives $`(179 \times 6 + 180 \times 12) \times 10 / 1800`$ = 17.967 mm, p3_unit with $`T_u`$ = 3600 s gives
8.983 mm, and p3_rr with $`\rho`$ = 0.75 and p3_ic with $`1 - \alpha`$ = 0.75 both give 13.475 mm. p2_def takes the 24 mm as accumulated over 1 day, giving 1 mm/h
(1.5 mm), and p2_min as accumulated over 60 minutes, giving 24 mm/h (36 mm).

**A mix-up of units.** Reading minutes as seconds gives a factor of 60, mixing up 1 day and 1 hour a factor of 24, and the
inverse gives 1/60 or 1/24, so the relative difference is at least $`1 - 1/24`$ = 0.96. The tolerance 1e−9 lies between
this and the rounding of the digits shown in Log.txt (below).

**Holding between updates and restart.** The series of p1_hold and p2_hold grows by 0.1 mm/h per minute (with prtype = 2,
24 mm per day × 0.1 = 0.1 mm/h), and $`n_u`$ = 180, so the rain becomes 3, 6 and 9 mm/h at steps 180, 360 and 540 (0 before
the first update). The rain in 1.5 h is $`10 \times (180 \times 3 + 180 \times 6 + 1 \times 9)/3600`$ = 4.525 mm. A restart
continues from the save at step $`i_0`$ = 270 (2700 s) and builds the rain at its start at the time of the last update step
$`m_{i_0}`$ = 180 (30 minutes) (developer.md §7.8), so the rows after the restart are the same as in the continuous run.
Building it at the restart time $`t_{i_0}`$ would give 4.5 mm/h instead of 3 mm/h in the 89 steps before the next update
(step 360), and S at 5400 s would be 4.896 mm (a relative difference of 8.2 %).

**End of the series.** The series of p1_end is the same line as in p1_hold and ends at 6 mm/h at 60 minutes. From its last
time on, the last value of the series continues (`prval` in [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md#precipitation-list_precip)),
so the update at step 360, exactly at the last time, and the later update at step 540 both build 6 mm/h. The rain in 1.5 h is
$`10 \times (180 \times 3 + 180 \times 6 + 1 \times 6)/3600`$ = 4.517 mm. Building 0 at the update exactly at the last time
would remove the rain of the 180 steps up to the next update, and S at 5400 s would be 1.517 mm (a relative difference of 0.66).

**Output Pr.** The output Pr is the intensity expressed in mm/h. Output number $`k`$ is at time $`k\Delta t_{\mathrm{file}}`$
and holds the intensity of that step ($`k = 0`$ is the computation at the start, the rule of step 0; with prtype = 3 the
first frame). p3_rr turns 6 and 12 mm per 30 minutes into 12 and 24 mm/h, and the runoff rate gives 9 and 18 mm/h, not the
file values themselves (6 and 12). p3_ic also gives 9 and 18 mm/h with the factor 0.75 of interception.

```math
\mathrm{Pr}_k = 3.6 \times 10^{6}\, r_{i_k}\ \ (\mathrm{mm/h}),
\qquad
i_k = k\,\frac{\Delta t_{\mathrm{file}}}{\Delta t}\quad (k = 0, 1, \dots, 6)
```

**Cells that get rain.** In every prtype the rain is placed only on land cells inside the domain ($`x > 0`$ and
$`sw \le 0`$), and the intensity on sea cells and cells outside the domain is 0 (developer.md §200.2). The values of a map
file on sea and outside cells are read but not used, so −9999 or NaN is fine there. The output Pr is 0 on sea and outside
cells ($`C_{\mathrm{land}}`$ is the set of cells with X0000 = 1).

```math
r_{i,c} =
\begin{cases}
r_i & (c \in C_{\mathrm{land}})\\
0 & (\text{sea or outside})
\end{cases}
```

The third frame of p3_mask is not 0 (3 mm on land), so the 0 after the list (step 540 = 5400 s) can be told apart from the
third frame. The rain on land flows out into the sea at level 0, so p3_mask does not compare S with the accumulated rain.

**Checks of map values and of the list.** NaN on a land cell gives rain 0, and the number of such cells is shown on the
screen. A negative value on a land cell stops the run (so that a no-data value such as −9999 brought onto a land cell is not
computed with). The values on sea and outside cells are not looked at, so no-data values can be put only there. The map of
prtype = 2 is checked at start-up and a frame of prtype = 3 when it is read, so a frame with a negative value stops the run
at that time. The list has one file per line; empty lines at the end are not counted, and an empty line inside the list
stops the run (it would shift the order of the later frames). At start-up every file in the list is checked to exist, and
a frame is opened and closed when it is read, so there is no limit on the number of files. The format is chosen by
`f_input_mode` (text, bil or GeoTIFF), and the same values give the same rain whatever the format (developer.md §200.2).
The rain on the $`N_{\mathrm{nan}}`$ NaN cells is 0, so S grows $`(N_c - N_{\mathrm{nan}})/N_c`$ times as fast during that
frame.

```math
S_{\mathrm{nan}}(T) = \frac{\rho\,\Delta t\left[(n-1)\,M_1\,\dfrac{N_c - N_{\mathrm{nan}}}{N_c} + n M_2 + n M_3\right]}{1000\,T_u}
```

p3_nan gives $`(179 \times 6 \times 28/32 + 180 \times 12) \times 10 / 1800`$ = 17.221 mm, p2_nan 28/32 of 1.5 mm, which is
1.3125 mm, and p3_many, whose frames are all 6 mm, $`540 \times 6 \times 10 / 1800`$ = 18.000 mm.

**Why Log.txt is bit-identical.** Configurations that give the same time in another form resolve $`T_u`$ and $`T_l`$ to
the same binary values and perform the same operations in the same order, so their Log.txt is byte-identical. With
prtype = 3 the precipitation is computed every step and the frame switch is judged only at the boundaries of $`n`$ steps, so
`dt_prupdate` has no effect (§88.4). A restart continues the same time axis $`t = t_0 + i\Delta t`$ from the saved step
number, reads again the frame that contains the current time right after the restart (§7), and with prtype = 1 and 2 builds
the rain at the time of the last update (§7.8), so the rows after the restart are the same as in the continuous run.
p3_bil and p3_gtif read the same values as f1–f3.txt (6, 12 and 0 mm are all exact in 32-bit floating point), so they give
the same rain as p3_def.

**Number of interception applications.** With prtype = 3 the precipitation is computed every step, but the map is rebuilt
only at the steps that switch the frame and at the step right after a restart that reads the current frame again, and
interception is applied only at those rebuilding steps (§88.4). The fixed-rate model overwrites the precipitation it is given
with $`1 - \alpha`$ times its value, so if it were also applied at steps that did not rebuild the map, the products would
pile up on the same rain and reduce it by $`1 - \alpha`$ at every application. When the frame read again right after a
restart also gets exactly one application, as when the continuous run read that frame, the rows after the restart are the
same as in the continuous run. p3_ic multiplies the precipitation built with a factor of 1 by 0.75, and p3_rr multiplies by
0.75 while building it, so the precipitation passed to the water balance is the same double-precision product and Log.txt
is byte-identical. The output Pr may differ in the last bits, since the conversion to mm/h and the product with 0.75 come in
a different order, but it is the same in the format of the map files (f12.4).

**Time column.** The time at the start of each row of Log.txt and the screen and in the second column of FILENUMBER.csv is
a string 12 characters wide, whose format changes with the size of the time (§160; `ctime` in Check_prmap.py builds the
expected string with the same rule; ␣ is a blank).

| Time | Format (12 characters) | Example (Log.txt of this check) |
|---|---|---|
| below 1000 hours | `hhh:mm:ss.ss` | `950:00:00.00` |
| 1000 hours to below 1 million hours | `hhhhhh:mm:ss` (fraction of seconds dropped) | `␣␣1000:00:00` |
| 1 million to below 1 billion hours | `hhhhhhhhh:mm` (seconds dropped) | `␣␣1000000:00` |
| 1 billion hours or more | `hhhhhhhhhhhh` (hours only) | `␣␣1000000000` |

The numeric time columns are written with a fixed width of F editing, and a time that does not fit that width is written in
the minimal width with the same number of decimals (`f0.d` of Fortran; §160.5). A time that fits keeps the fixed width
(right-justified), so the width of a column changes only on the rows that do not fit. $`F_{w.d}`$ below is the string
written by this rule, and Check_prmap.py builds it with Python formats such as `f"{x:15.3f}"` (the width of a Python format
is a minimum width, so a value that does not fit simply widens, which is the same rule).

| Column | Format | Times beyond the width | Configuration that checks the minimal width |
|---|---|---|---|
| `t(s)` of FILENUMBER.csv | `f15.3` | from 1×10¹¹ s (about 3170 years) | long_y (from 3.6e11 s) |
| `t(hour)`, `t(min)` of the probe CSV | `f14.5` | from 1×10⁸ hours and 1×10⁸ minutes (about 190 years) | `t(min)` of long_rec |
| `t(hour)`, `t(min)` of the transect CSV | `f13.4` | the same | `t(min)` of long_rec |
| `t(hour)`, `t(min)` of the dam CSV and the discharge ledgers of structures | `f13.4` | the same | `t(min)` of long_rec |
| `t(hour)` of summary.csv | `f11.5` | from 1×10⁵ hours (about 11.4 years) | long_rec |
| `t(min)` of summary.csv | `f14.5` | from 1×10⁸ minutes | long_rec |

The output intervals and windows are judged in steps, the seconds divided by $`\Delta t`$ and rounded to the nearest integer
([Time management](../../../docs/en/users_guide/time.md#display-and-output-intervals)). The step number is a default
integer (largest value $`2^{31} - 1`$), so a converted value at or beyond the limit is set to the limit (the number of
steps does not exceed the limit, so the end of the window then lies at or after the end of the run), and a setting whose
number of steps reaches the limit stops at start-up (§160.6).
The end of the window is `tt` by default, and in long_rec $`t_{\mathrm{end}}/\Delta t = 7.2 \times 10^9`$ exceeds the
limit.

Within one step the run writes the row of Log.txt, the rasters, the row of FILENUMBER.csv and the rows of the record CSV
files in this order, and it sends every row to the disk as soon as it is written (§277). Whenever the run is stopped, all
rasters and records before the time $`t_L`$ of the last row of Log.txt therefore remain. If the rows were not sent out at
once but left to the run-time library, which writes them in blocks (8 KB with gfortran), the part not yet sent out would be
lost when the run is stopped (up to about 49 rows of the probe CSV and 178 rows of FILENUMBER.csv).

| Symbol | Meaning | Unit |
|---|---|---|
| $`i`$, $`N`$ | step number, number of steps up to time $`t_N`$ | — |
| $`\Delta t`$, $`t_i`$, $`T`$ | time step (10 s; long_* in the table above), end time of step $`i`$, duration (5400 s) | s |
| $`r_i`$ | rainfall intensity of step $`i`$ (the value reaching the ground) | m/s |
| $`\rho`$ | runoff rate (`runoff_rate`; default 1, 0.75 in `*_rr`) | — |
| $`\alpha`$ | fixed interception rate of rainfall interception (`ic_alpha`; 0.25 in `p3_ic*`, 0 without interception elsewhere) | — |
| $`P_1(t)`$ | intensity series of prtype = 1 (`prval`; constant 4 mm/h in p1_rr, linear from 0 at 0 min by 0.1 mm/h per minute in p1_hold, the same line ending at 60 min and 6 mm/h after it in p1_end) | mm/h |
| $`M`$, $`a(t)`$ | map value of prtype = 2 (24 mm), multiplier series (constant 1; linear from 0 at 0 min by 0.1 per minute in p2_hold) | mm, — |
| $`n_u`$, $`m_i`$ | number of steps of `dt_prupdate` (6 with the default 1 minute, 180 in *_hold), last update step that built the rain of step $`i`$ | — |
| $`i_0`$ | step of the save (the restart continues from the next step; 270 in *_save) | — |
| $`M_k`$, $`k`$ | value of frame $`k`$ of prtype = 3 (6, 12, 0 mm), frame number | mm, — |
| $`T_u`$ | accumulation time of the map values (`dt_mapunit(_c)`) | s |
| $`T_l`$, $`n`$ | interval of the map files (`dt_maplist(_c)`), number of steps it spans (180) | s, — |
| $`S`$ | domain-mean depth (S in Log.txt) | m |
| $`N_c`$, $`N_{\mathrm{nan}}`$ | number of cells in the domain (32), number of land cells of the map with NaN (4) | — |
| $`r_{i,c}`$, $`C_{\mathrm{land}}`$ | rainfall intensity of cell $`c`$ in step $`i`$, set of land cells inside the domain (X0000 = 1) | m/s, — |
| $`\mathrm{Pr}_k`$, $`i_k`$ | value of output Pr number $`k`$, its step | mm/h, — |
| $`\Delta t_{\mathrm{file}}`$, $`\Delta t_{\mathrm{disp}}`$ | interval of raster output (900 s; 600 s in long_rec), interval of Log.txt rows | s |
| $`t_0`$, $`t_{\mathrm{end}}`$ | start time (`t0`; 7.2e9 s in long_rec, 0 in the others), end time of the run (`tt`) | s |
| $`\Delta t_{\mathrm{rec}}`$, $`t_k`$ | recording interval (`dt_recrd`; 10 s in long_rec), time $`t_0 + k\,\Delta t_{\mathrm{rec}}`$ of record row $`k`$ | s |
| $`F_{w.d}(x)`$ | $`x`$ written with width $`w`$ and $`d`$ decimals (in the minimal width with $`d`$ decimals when it does not fit) | — |
| $`t_L`$ | time of the last row of Log.txt of the run stopped part-way (stop_rec) | s |
| $`N_{\mathrm{file}}`$, $`N_{\mathrm{rec}}`$ | number of rows of FILENUMBER.csv, number of data rows of a record CSV left by stop_rec | — |

## Pass criteria

After the 42 runs (for long_steps and the 7 input-check configurations that stop, the exit code shows that they stop, and
stop_rec is stopped part-way), `Run.sh` passes the 34 configurations, `restart`, `restart_ic`, `restart_p1` and `restart_p2`
to `Check_prmap.py`, and the case passes when all of the following 121 items hold (any failure gives exit code 1). No
reference is used.

**1. End time** (22 configurations, including p3_mask). The time $`t_{\mathrm{last}}`$ of the last row of Log.txt is the end of the run.

```math
\lvert t_{\mathrm{last}} - 5400\ \mathrm{s} \rvert < 10^{-6}\ \mathrm{s}
```

**2. Accumulated S** (21 configurations, without p3_mask). The largest relative difference from the theoretical S (`expected` in
Check_prmap.py, the sum of $`r_i`$ above) over all rows of Log.txt with $`t > 0`$ (9 rows every 600 s). Where the theory is 0
(the rows at 600 and 1200 s of *_hold and p1_end, before the first update), S in Log.txt must also be 0 (the denominator is
$`10^{-30}`$ m, so anything else fails). The relative difference from rounding to the 14 digits shown in Log.txt is at most
$`0.5 \times 10^{-14}\ \mathrm{m} / S_{\min}`$ = 6.0e−10 even for the smallest positive S (*_hold and p1_end at 1800 s; 8.33e−6 m from
one step).

```math
\max_{t_j > 0}\ \frac{\lvert S_{\mathrm{Log}}(t_j) - S(t_j) \rvert}{S(t_j)} < 10^{-9}
```

**3. Output Pr** (p1_rr, p2_rr, p3_rr, p3_ic). Each `Pr000k.txt` with number $`k`$ = 0–6 has 32 values, and every value differs
from the expected one by no more than the rounding of the display (f12.4).

```math
\lvert \mathrm{Pr}_k - 3.6 \times 10^{6}\, r_{i_k} \rvert \le 10^{-4}\ \mathrm{mm/h}
\qquad (k = 0, \dots, 6;\ \text{all 32 cells})
```

**4. Display of the adopted values and the input checks** (22 configurations; 26 items). For each kind, the lines of the
adopted values in `Screen_<configuration>.log` (the lines beginning with `precip: dt_maplist`, `precip: dt_mapunit`,
`precip: runoff_rate` and `intercept: ic_alpha`) match the lines of the following table as whole lines (leading and
trailing spaces removed), and no other such line appears (22 items). This also confirms that the line of p2_prio has no
"(default)" and that the configurations without a runoff rate or interception show no runoff-rate or interception line.
Each line of the table that is not of these kinds (the end of the list, the number of NaN cells and the number of files;
the last 4 rows of the table) is contained in some line of the screen record (4 items).

| Configuration | Line that must appear on the screen |
|---|---|
| p2_def, p2_rr, p2_hold, p2_nan | `precip: dt_mapunit = 1440.00000 min (default)` |
| p2_min, p2_c1h, p2_c60 | `precip: dt_mapunit = 60.00000 min` |
| p2_prio | `precip: dt_mapunit = 1440.00000 min` |
| p3_def, p3_c30, p3_prupdate, p3_rr, p3_ic, p3_mask, p3_nan, p3_bil, p3_gtif, p3_many | `precip: dt_maplist = 30.00000 min (180 steps)` and `precip: dt_mapunit = 30.00000 min (default)` |
| p3_unit | `precip: dt_maplist = 30.00000 min (180 steps)` and `precip: dt_mapunit = 60.00000 min` |
| p1_rr, p2_rr, p3_rr | `precip: runoff_rate = .75000 (applied to the rainfall and Pr)` |
| p3_ic | `intercept: ic_alpha = 0.2500` |
| p1_hold, p1_end | (no line of any kind) |
| p3_mask | `precip: the precipitation map list (3 frames) has ended; rainfall is 0 from here` |
| p2_nan | `precip: data_prmap/prmap_nan.txt: NaN on 4 land cell(s), treated as 0` |
| p3_nan | `precip: data_prmap/n1.txt: NaN on 4 land cell(s), treated as 0` |
| p3_many | `precip: 1100 precipitation map files listed, all found` |

**5. Bit-identical Log.txt** (8 configurations). The Log.txt of p2_c1h and p2_c60 is byte-identical to that of p2_min, of
p2_prio to p2_def, of p3_c30, p3_prupdate, p3_bil and p3_gtif to p3_def, and of p3_ic to p3_rr ($`N_{\mathrm{diff}}`$ is the number of differing bytes).

```math
N_{\mathrm{diff}}\left(\texttt{result\_X/Log.txt},\ \texttt{result\_Y/Log.txt}\right) = 0
```

**6. Restart** (4 items). For each of p3_restart, p3_ic_restart, p1_hold_restart and p2_hold_restart, `Log.txt` has 5 or
more rows with $`t > 2700`$ s, and each row agrees in full (the whole string, including the progress column) with the row of
the continuous run (cont; p3_prupdate, p3_ic, p1_hold and p2_hold) at the same time.

```math
N_{\mathrm{row}}(t > 2700\ \mathrm{s}) \ge 5,
\qquad
\mathrm{Log}_{\mathrm{restart}}(t) = \mathrm{Log}_{\mathrm{cont}}(t)
```

**7. Time column** (long_h, long_y, long_rec; 4 items each). (a) The first 12 characters of data row $`j`$
($`j = 0, 1, \dots`$) of Log.txt (rows whose second column ends with %; the repeated header rows are skipped) equal
$`\mathrm{ctime}(t_0 + j\,\Delta t_{\mathrm{disp}})`$, the 13th character is a blank, and the number of rows
$`N_{\mathrm{row}}`$ matches the end of the run $`t_{\mathrm{end}}`$. (b) The first 12 characters contain no `*`
(overflow), and the set of formats that appear is exactly `h:mm:ss` and `h:mm:ss.ss` for long_h, hours only, `h:mm` and
`h:mm:ss.ss` for long_y, and `h:mm` for long_rec. (c) FILENUMBER.csv has 3 or more rows, and the second column of every row
equals $`\mathrm{ctime}(t_0 + i\,\Delta t)`$ ($`i`$ is the step in the fourth column). (d) The third column `t(s)` of every
row equals $`F_{15.3}(t_0 + i\,\Delta t)`$ (as a string).

```math
\mathrm{Log}_j[1..12] = \mathrm{ctime}(t_0 + j\,\Delta t_{\mathrm{disp}}),
\qquad
\lvert (N_{\mathrm{row}} - 1)\,\Delta t_{\mathrm{disp}} - (t_{\mathrm{end}} - t_0) \rvert < 10^{-6}\, (t_{\mathrm{end}} - t_0)
```

**8. Time columns of the records** (long_rec; 7 items). (a)–(d) The CSV files of the probe, the transect, the dam and the
culvert have 61 data rows (every 10 s from $`t_0`$ to 600 s later), the `t(hour)` and `t(min)` of row $`k`$
($`k = 0, 1, \dots`$) equal the strings below ($`(w, d)`$ is (14, 5) for the probe and (13, 4) for the others), and the
files contain no `*`. (e) summary.csv has one row each for the probe and the transect. (f)(g) The `t(hour)` and `t(min)` of
each such row equal the strings of the time $`t_{\max}`$ of the record row with the largest discharge (q for the probe, Q
for the transect; any of the rows when several show the same maximum in the digits written), `Qmax` agrees with that
maximum $`Q_{\max}`$ within the rounding of the digits written, and the file contains no `*`.

```math
\mathrm{CSV}_k = \left(F_{w.d}(t_k/3600),\ F_{w.d}(t_k/60)\right),
\qquad
\mathrm{summary} = \left(F_{11.5}(t_{\max}/3600),\ F_{14.5}(t_{\max}/60)\right),
\qquad
\lvert Q_{\mathrm{summary}} - Q_{\max} \rvert \le 0.5 \times 10^{-d} + 0.5 \times 10^{-5}
```

**9. Output window and number of steps** (long_rec, long_steps; 2 items). (a) In long_rec,
$`t_{\mathrm{end}}/\Delta t > 2^{31} - 1`$, and the numbers in FILENUMBER.csv before the summary (9998, 9999) are exactly
0 and 1 (the regular output 600 s after the start; the 61 record rows are checked by item 8). (b) long_steps stops at
start-up (`Run.sh` and `Run_MPI.sh` check that the exit code is not 0), and the screen record shows
`ERROR: list_sysparam: the number of steps (tt - t0) / dt exceeds the largest step number`.

```math
\frac{t_{\mathrm{end}}}{\Delta t} > 2^{31} - 1,
\qquad
\{k\} = \left\{0, 1, \dots, \frac{t_{\mathrm{end}} - t_0}{\Delta t_{\mathrm{file}}}\right\}
```

**10. Cells that get rain** (p3_mask; 2 items). (a) `result_p3_mask/X0000.txt` has 22 land (1), 8 sea (2) and 2 outside
(0) cells (the plan is as intended). (b) In each `Pr000k.txt` with number $`k`$ = 0–6, every value on land cells differs from
the expected one by no more than the rounding of the display, and every value on sea and outside cells is 0 (NaN fails).

```math
\lvert \mathrm{Pr}_{k,c} - 3.6 \times 10^{6}\, r_{i_k} \rvert \le 10^{-4}\ (c \in C_{\mathrm{land}}),
\qquad
\lvert \mathrm{Pr}_{k,c} \rvert \le 10^{-4}\ (c \notin C_{\mathrm{land}}),
\qquad (k = 0, \dots, 6)
```

**11. Configurations that stop at the checks of map files** (p2_neg, p3_neg, p3_nofile, p3_blank, ica_nan, ics_nan,
temp_nan; 7 items). The exit code is not 0 (checked by `Run.sh` and `Run_MPI.sh`), and the screen record contains the
following stop message (string match; the text after … in the table is not compared). p3_neg stops when it reads the second
frame, temp_nan at the first step, when it reads the temperature map, and the others at start-up.

| Configuration | Stop message that must appear on the screen |
|---|---|
| p2_neg | `ERROR: precip: data_prmap/prmap_neg.txt has negative values on 1 land cell(s)` |
| p3_neg | `ERROR: precip: data_prmap/neg2.txt has negative values on 1 land cell(s)` |
| p3_nofile | `ERROR: list_precip: precipitation map not found: data_prmap/f2_missing.txt (line 2 of fn_maplist)` |
| p3_blank | `ERROR: list_precip: line 2 of fn_maplist (data_prmap/maplist_blank.txt) is empty` |
| ica_nan | `list_intercept_fixed: fn_icalpha has a value outside [0,1) or NaN at cell      3      4         NaN` |
| ics_nan | `list_intercept_initloss: fn_icsmax has a negative or NaN value at cell      3      4         NaN` |
| temp_nan | `ERROR: list_meteo: data_prmap/temp_nan.txt has 1 land cells with NaN or values below absolute zero` … |

**12. A run stopped part-way** (stop_rec; 6 items). (a) The run was stopped part-way (Log.txt has 12 or more data rows, the
screen record has no message of a normal end, and summary.csv, which is written at the end of a run, does not exist).
(b) The numbers in FILENUMBER.csv run from 0 without a gap, the number of rows $`N_{\mathrm{file}}`$ is at least the number
of rasters before $`t_L`$, the rows of numbers 0 and 1 are byte-identical to those of long_rec, and the `H` file of every
number listed is complete (8 rows of 4 values). (c)–(f) The number of data rows $`N_{\mathrm{rec}}`$ in the CSV files of the
probe, the transect, the dam and the culvert is at least the number of records before $`t_L`$, and the header and the first
61 rows are byte-identical to the whole file of long_rec. A row that was being written at the moment of the stop (a last
row without a line end) is not counted.

```math
N_{\mathrm{file}} \ge \left\lceil \frac{t_L - t_0}{\Delta t_{\mathrm{file}}} \right\rceil,
\qquad
N_{\mathrm{rec}} \ge \frac{t_L - t_0}{\Delta t_{\mathrm{rec}}}
```

## Results

![Results: depth and theory, relative differences and tolerance, output Pr, save and restart](figs/result.webp)

**Figure 2** (a) Domain-mean depth S (Log.txt, every 600 s; log axis) and theory (summed intensity of each step). The 7
configurations with different interpretations are drawn; the configurations with another form have the same values as
their counterparts (item 5). The numbers on the right are S (mm) at 5400 s, and the arrow is the ratio of p2_def and
p2_min (24). (b) Largest relative difference of S (item 2; p3_mask, which does not compare S, is left out). The grey band
is the tolerance (relative < 1e−9), the vertical bars are the rounding bound of the 14 digits in Log.txt, and the dashed
line is the lower bound 0.96 of the relative difference a mix-up of units would give. (c) Output Pr of the configurations
with runoff rate 0.75 and of p3_ic (×; on top of p3_rr) (dots; the same value in all 32 cells) and the intensity of each
step × 3.6e6 (lines; item 3). For p3_mask, the value on the 22 land cells (●) and the largest absolute value on the 10 sea
and outside cells (×) (item 10). (d) S of the two
save-and-restart pairs with the theory (item 6): the upper pair is p3_prupdate (continuous), p3_save and p3_restart (◇), and
the lower pair is p3_ic (continuous), p3_ic_save and p3_ic_restart (◆) with interception. The list on the right is the pairs
of item 5. (e) Rain of p1_hold and p2_hold (the same values): the thin line is the value of the series, the thick line the
value used (the value at the last update; ● marks the updates), and the dashed line the rain if the restart at 45 minutes
built it at the restart time (theory). ■ is the last point of the series of p1_end (60 minutes, 6 mm/h); the value p1_end
uses is the same as in p1_hold except in the last step at 90 minutes (6 mm/h). The grey dashed line is the rain of p1_end if
the update exactly at the last time built 0 (theory). (f) S of the saves between updates and their restarts with the theory (item 6). The
dashed line is the theory for building the rain at the restart time, with S at 5400 s of 4.896 mm (4.525 mm in the
continuous run).

![Results: formats of the time column, the rows around each change, and the text of the numeric time columns](figs/result_time.webp)

**Figure 3** Time column (items 7 and 8). (a) Times of the rows of Log.txt and FILENUMBER.csv in long_h, long_y and
long_rec (log axis; the left end is t = 0) and the ranges of the formats. The dashed box marks the rows where the `t(s)`
column of FILENUMBER.csv of long_y is written in the minimal width (from 1×10¹¹ s). (b) The first 12 characters of the
Log.txt rows around each change of format (from the result files; ␣ is a blank). (c) Text of the numeric time columns
(from the result files). The box is the width of the format, and the colored characters are the widening for values that
do not fit.

| Configuration | S at 5400 s (Log.txt) | Theory | Largest relative difference | Items 3–5 |
|---|---|---|---|---|
| `p2_def` | 0.00150000000000 m | 1.500 mm | 2.0e−11 | display |
| `p2_min` | 0.03600000000000 m | 36.000 mm | 1.9e−16 | display |
| `p2_c1h` | 0.03600000000000 m | 36.000 mm | 1.9e−16 | display; byte-identical to p2_min |
| `p2_c60` | 0.03600000000000 m | 36.000 mm | 1.9e−16 | display; byte-identical to p2_min |
| `p2_prio` | 0.00150000000000 m | 1.500 mm | 2.0e−11 | display; byte-identical to p2_def |
| `p3_def` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | display (2 lines) |
| `p3_c30` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | display (2 lines); byte-identical to p3_def |
| `p3_unit` | 0.00898333333333 m | 8.983 mm | 1.1e−12 | display (2 lines) |
| `p3_prupdate` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | display (2 lines); byte-identical to p3_def |
| `p1_rr` | 0.00450000000000 m | 4.500 mm | 1.9e−16 | Pr = 3 mm/h (7 files); display |
| `p2_rr` | 0.00112500000000 m | 1.125 mm | 1.9e−16 | Pr = 0.75 mm/h (7 files); display (2 lines) |
| `p3_rr` | 0.01347500000000 m | 13.475 mm | 1.9e−16 | Pr = 9, 9, 18, 18, 0, 0, 0 mm/h; display (3 lines) |
| `p3_ic` | 0.01347500000000 m | 13.475 mm | 1.9e−16 | Pr = 9, 9, 18, 18, 0, 0, 0 mm/h; display (3 lines); byte-identical to p3_rr |
| `p3_mask` | (not compared) | 20.967 mm on land | — | Pr on the 22 land cells = 12, 12, 24, 24, 6, 6, 0 mm/h, 0 on the 10 sea and outside cells; display (3 lines) |
| `p1_hold` | 0.00452500000000 m | 4.525 mm | 4.0e−10 | no display |
| `p2_hold` | 0.00452500000000 m | 4.525 mm | 4.0e−10 | display |
| `p1_end` | 0.00451666666667 m | 4.517 mm | 4.0e−10 | no display |
| `p2_nan` | 0.00131250000000 m | 1.3125 mm | 2.3e−11 | display (2 lines) |
| `p3_nan` | 0.01722083333333 m | 17.221 mm | 1.9e−13 | display (3 lines) |
| `p3_bil` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | display (2 lines); byte-identical to p3_def |
| `p3_gtif` | 0.01796666666667 m | 17.967 mm | 5.5e−13 | display (2 lines); byte-identical to p3_def |
| `p3_many` | 0.01800000000000 m | 18.000 mm | 1.9e−16 | display (3 lines) |

- In all 21 configurations S agrees with the theory to the 14 digits of Log.txt. The largest relative difference is 4.0e−10
  for p1_hold, p2_hold and p1_end at 1800 s, inside the rounding bound of the display (6.0e−10 for this S; a margin of a
  factor of 2.5 to the tolerance 1e−9). Without *_hold and p1_end the largest is 2.3e−11 for p2_nan at 600 s (bound
  3.4e−11), with a margin of a factor of more than 40. The 1.9e−16 of the configurations whose S is written exactly with
  14 digits is double precision rounding (about 1 ulp) (Figure 2 (b)). Item 1 passes in all 22 configurations (Log.txt
  has 10 rows from 0 to 5400 s).
- Of the prtype = 3 configurations, in the 8 other than p3_nan and p3_many the largest relative difference is in the row at
  1800 s, the frame boundary. S of
  p3_def in this row is 6.0333 mm (5.9667 mm from the 179 steps of the first frame and 0.0667 mm from 1 step of the second).
  If the frame switch were judged by the start time of a step, it would be 6.0000 mm, a relative difference of 5.5e−3, so
  item 2 also catches this difference.
- The output Pr agrees with the expected value to the 4 digits shown in all 32 cells of all 7 files of the 4 configurations
  (difference 0). Pr0002 (1800 s) of p3_rr and p3_ic is 18 mm/h because that step uses the second frame (Figure 2 (c)).
- X0000 of p3_mask has 22 land, 8 sea and 2 outside cells. In all 7 files of the output Pr the land cells have the expected
  value (difference 0) and the sea and outside cells are 0. The values of the frames on sea and outside cells (−9999 and NaN)
  appear in no output. Pr0006 (5400 s = step 540) is 0, not the land value of the third frame (3 mm per 30 minutes =
  6 mm/h), as the rule of 0 after the list says (Figure 2 (c)). Putting the rain also on sea and outside cells would make
  the Pr on sea and outside cells −19998 mm/h (−9999 mm per 30 minutes) and NaN, and item 10 (b) would fail. The depth on
  land would not change (the flow computation does not use the rain on sea and outside cells; both are values from a run
  with code that puts it there; developer.md §200.2).
- Input checks: in p2_nan and p3_nan the rain on the 4 NaN cells is 0, S agrees with the theoretical 1.3125 mm and
  17.221 mm, and the screen shows the number 4 of NaN cells. The Log.txt of p3_bil and p3_gtif is byte-identical to that of
  p3_def. p3_many runs to the end even with the number of open files limited to 64, and shows 1100 files. The 7
  configurations that stop all stop with the messages in the table (exit code 1); p3_neg stops at 30 minutes (step 180),
  when it reads the second frame, so its Log.txt ends with the row at 20 minutes. If all map files were opened at start-up
  and the values on land cells were used without checking them, p3_many would stop when it reached the limit of open files
  (64) (even without the limit it would stop, trying to open the empty lines at the end as files), the S of p3_nan would
  become NaN, p2_neg and p3_neg would run to the end with negative rain (S of 1.4512 mm and 17.405 mm), and p3_gtif would
  stop because a GeoTIFF list is not accepted (values from a run with code that works that way; developer.md §200.2).
- In both prtype = 3 restart configurations, the 5 rows of `Log.txt` with $`t > 2700`$ s (50 to 90 minutes) agree in full
  with the continuous run. The restart row (2700 s; S = 12.0333 mm for p3_restart and 9.0250 mm for p3_ic_restart) is not compared
  because the continuous run has no row at that time (Figure 2 (d)). The Log.txt of p3_save and p3_ic_save ends with the
  row at 2400 s (2700 s is not a multiple of 600 s).
- How the check of the number of interception applications responds: if interception were also applied at steps that do
  not rebuild the map, the rain of p3_ic would drop by a factor of 0.75 at every step within a frame, S at 5400 s would be
  0.275 mm (13.475 mm is correct), and items 2 and 5 would fail. If the frame read again right after a restart got no
  interception, p3_ic would still equal p3_rr, all 5 rows after the restart of p3_ic_restart would differ (S at 5400 s:
  14.958 mm), and only item 6 would catch it (both values are from runs with the code changed; developer.md §7.7).
- Holding of the precipitation: the Log.txt of p1_hold and p2_hold has 0 in the rows at 600 and 1200 s (before the first
  update), 0.0083 mm from one step in the row at 1800 s, and S of 4.525 mm at 5400 s. In p1_hold_restart and p2_hold_restart
  the 5 rows of `Log.txt` with $`t > 2700`$ s agree in full with the continuous run (Figure 2 (e)(f)). Building the rain at the
  start of the restart at the restart time would make all 5 rows from 3000 s differ (S at 5400 s of 4.896 mm, a relative
  difference of 8.2 %), and item 6 would fail (a run with code that builds it that way gives the same value; developer.md
  §7.8).
- End of the series: the Log.txt of p1_end is the same as that of p1_hold up to the row at 60 minutes; from the update at
  60 minutes the rain stays at 6 mm/h (an increase of 1.0 mm between the rows every 600 s), and S at 5400 s is 4.517 mm
  (Figure 2 (e)). Building 0 at the update exactly at the last time would hold S at 1.500 mm in the rows at 60 to 80 minutes
  and give 1.517 mm at 5400 s (a relative difference of 0.66), and item 2 would fail (a run with code that builds it that way
  gives the same value; developer.md §88.6).
- Time column: the Log.txt of long_h has 23 rows (20 rows up to 950 hours in `hhh:mm:ss.ss` and 3 rows from 1000 hours in
  `hhhhhh:mm:ss`), and its FILENUMBER.csv 5 rows. The Log.txt of long_y has 1201 rows (1 row at 0 hours, 999 rows from 1
  million to 999 million hours, and 201 rows from 1 billion hours); the header row repeated every 36 rows (34 rows) is not
  counted. Its FILENUMBER.csv has 15 rows. The Log.txt of long_rec has 11 rows (from `␣␣2000000:00` to `␣␣2000000:10`), and
  its FILENUMBER.csv 4 rows (Figure 3 (a)(b)).
- Numeric time columns: the `t(s)` of the FILENUMBER.csv of long_y is `0.000` in the width of 15 on the row of number 0, and
  in the minimal width (16 to 17 characters, such as `360000000000.000`) on the 14 rows from number 1 (100 million hours =
  3.6e11 s). In all 61 rows of the CSV files of the probe, the transect, the dam and the culvert of long_rec, `t(hour)`
  keeps the fixed width (`␣2000000.00000` for the probe, `␣2000000.0000` for the others) and `t(min)` is in the minimal
  width (15 characters from `120000000.00000` to `120000010.00000` for the probe, 14 for the others), so the 10-s steps
  between the times (0.16667 minutes) remain on every row. The times of the maximum in summary.csv are 90 s after the
  start for the probe (`2000000.02500`, `120000001.50000`; largest q 0.00623 m²/s) and 40 s after the start for the
  transect (`2000000.01111`, `120000000.66667`; largest Q 0.61169 m³/s, the westward flow returned by the wall after
  −0.37 m³/s of the initial eastward flow); both are the times of the record rows with the maximum (Figure 3 (c)).
- Output window and number of steps: with `tt / dt` = 7.2×10⁹, the FILENUMBER.csv of long_rec still has the regular
  output of number 1 (step 600), and all 61 record rows are written. long_steps stops at start-up with
  `ERROR: list_sysparam: the number of steps (tt - t0) / dt exceeds the largest step number 2147483647; …` (exit
  code 1).
- A run stopped part-way: the time of the stop differs from run to run. In one serial example Log.txt ended with 20 rows (19
  minutes), FILENUMBER.csv kept 2 rows and each record 119 rows (the lower limits are 2 and 114). With code that does not
  send the rows out at once, FILENUMBER.csv is empty (0 bytes) and the last part of the records is missing as well, and item
  12 failed in all of 287 serial runs that were stopped. With the code that does, all of 288 runs passed (developer.md
  §277.4).
- Unfavourable point: a row that does not fit widens its column, so the `t(s)` column of the FILENUMBER.csv of long_y has a
  different width on the row of number 0 and on the rows from number 1. Splitting at the commas gives the values with all
  their digits, but cutting out the column at fixed character positions does not work.

## Limitations

- The values on land cells are uniform in every configuration, so values that differ by cell are not checked. The spatial
  order of a map (orientation of rows and columns) is checked only by p3_mask: if the values of its frames on sea and outside
  cells (−9999 and NaN) moved onto land cells, item 10 (b) would fail. The interpolation of the series and the holding
  between updates by `dt_prupdate` are checked with a linear series of two points (*_hold), and the last time of the series
  and the values after it (the rule that the last value continues) with p1_end (prtype = 1). The last time of a series of
  prtype = 2 is not checked (its evaluation is the same code as for prtype = 1).
- f3.txt is 0 in all cells, so the rule that a frame beyond the number of files in the list (step 540) gives 0 is checked
  only by the last file of the output Pr of p3_mask (5400 s). The accumulated S cannot tell it apart.
- The handling of sea and outside cells is checked only with prtype = 3 (prtype = 1 and 2 follow the same rule in the code,
  but their configurations here have land in all cells). For NaN on land cells only the number and S are compared; which
  cells became 0 is not checked. The no-data value (nodata) of GeoTIFF, compressed GeoTIFF and bil without a header are not
  included (the readers themselves are checked by [test/gtif](../../gtif/en/README.md)).
- The 1100 lines of p3_many are the same `f1.txt`, so a long list whose files have different values is not included. Only
  the serial `Run.sh` limits the number of open files; `Run_MPI.sh` runs without the limit (mpirun itself opens many
  files). A negative value on a land cell is found when that frame is read, so a long run stops partway (not all frames are
  read at start-up).
- The rounding (nint) when `dt_maplist` is not divisible by Δt, the stop for `dt_mapunit` or `dt_maplist` of 0 or less, the
  stop for a negative runoff rate, and the combination with cyclic forcing (`t_cycle`) are not included.
- Interception is checked only as a uniform fixed interception rate combined with prtype = 3. A map of the interception
  rate and the initial loss model (including a save and restart of its state midway) are checked by
  [test/sfzone](../../sfzone/en/README.md) with prtype = 1; the combination of the initial loss with prtype = 3 (including
  restarts just before and at a frame boundary) has only a record of runs by hand that agreed with the continuous run
  (developer.md §7.7) and is not in the check here. Pr combined with snow and the elevation correction of precipitation
  (`f_prec_lapse`), and a restart of rain with the elevation correction (it does not agree with the uninterrupted run when
  the elevation changes; [Suspend and restart](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run)),
  are not included either. Precipitation supplied from outside through BMI does not pass the runoff rate by
  contract (§88.5) and is not checked here.
- The time column does not include negative times or 1 trillion hours or more (`*`). The numeric time columns are checked
  only for how they are written, in the short run of long_rec (a large start time and 600 steps); a very long run with many
  steps itself is not included. The ledgers of diversions and pumps (written in the same way as the culvert) and the time
  columns of the other CSV files such as water quality and evapotranspiration (seconds in the minimal width `f0.2`) are
  not checked.
- The output window is checked only for the case where the conversion of its default end `tt` exceeds the limit. Explicit
  large `st_*`, `et_*` or output intervals beyond the limit (capped by the same conversion), and a run with a number of
  steps just below the limit, are not included.
- The check of a run stopped part-way stops only the program. A power cut or a crash of the computer (the part the OS has not
  yet written to the disk) is not checked. The other records such as water quality, evapotranspiration and driftwood (which
  are sent out row by row in the same way) are not in this configuration either. If only one kind of record stopped being
  sent out at once, a single run could miss it, depending on the moment of the stop (in the 287 stops with code that does
  not send the rows out at once, the item failed in 84 % of the runs for the probe, 88 % for the culvert, 93 % for the dam,
  95 % for the transect and 100 % for FILENUMBER.csv).
- The MPI job of the CI does not compare Log.txt with the serial run (How to run section). Running `Run_MPI.sh` after
  `Run.sh` locally makes the comparison.

## How to run

```
make
./Run.sh            # serial (42 runs + check; a few seconds of elapsed time)
./Run_MPI.sh 2      # MPI (N ranks, default 2; N ≤ 4 since there are 8 rows)
python3 Fig.py      # draws Figures 1–3 into figs/ (English version: python3 Fig.py en into en/figs/)
```

There is no comparison with a reference. `Run.sh` judges pass or fail with items 1–12 of `Check_prmap.py` and copies the
serial Log.txt files to `result_serial/`. `Run_MPI.sh N` runs the same 42 runs with N ranks and applies the same check, and
when `result_serial/` exists it compares the Log.txt of the 29 runs (the 25 configurations, p3_restart, p3_ic_restart,
p1_hold_restart and p2_hold_restart) byte for byte
with the serial copies (a difference is a failure). The CI on every push (ci.yml) runs the serial `Run.sh` and the MPI
`./Run_MPI.sh 2`. The MPI job does not run the serial case, so there is no comparison with the serial run there, only the
check of `Check_prmap.py`. `Run_MPI.sh` overwrites `result_<configuration>/`, `save/`, `save_ic/`, `save_hold1/`, `save_hold2/` and
`Screen_<configuration>.log`.
Fig.py reads the results of `Run.sh`.

| File | Contents |
|---|---|
| `param_p1_*.txt`, `param_p2_*.txt`, `param_p3_*.txt` | the 26 precipitation configurations (9 of them input checks) and the four save-and-restart pairs (p3_save and p3_restart, p3_ic_save and p3_ic_restart, p1_hold_save and p1_hold_restart, p2_hold_save and p2_hold_restart); `param_p3_ic*.txt` also hold the interception settings (`&list_intercept`, `&list_intercept_fixed`) in the same file (`fn_intercept = '-'`) |
| `param_ica_nan.txt`, `param_ics_nan.txt`, `param_temp_nan.txt` | the 3 configurations that stop at NaN in a distribution read together with the rain (fixed interception rate, maximum storage of the initial loss, air temperature) |
| `param_long_h.txt`, `param_long_y.txt`, `param_long_rec.txt` | the 3 configurations for the time column (no rain) |
| `param_long_steps.txt` | the configuration whose number of steps exceeds the limit and stops at start-up (item 9) |
| `param_stop_rec.txt` | the configuration that is stopped part-way (item 12; only `tt` and `dir_result` differ from long_rec) |
| `data_prmap/` | `prmap.txt` (24 mm in all cells), `maplist.txt` and `f1.txt`–`f3.txt` (6, 12 and 0 mm in all cells); for p3_mask `mask.txt` and `sw.txt` (domain mask and sea mask), `maplist_mask.txt` and `m1.txt`–`m3.txt` (6, 12 and 3 mm on land); for the input checks `prmap_nan.txt`, `prmap_neg.txt`, `n1.txt`, `neg2.txt`, `b1`–`b3.bil` (with `.hdr`), `g1`–`g3.tif`, `maplist_{nan,neg,nofile,blank,bil,gtif,many}.txt`, `icalpha_nan.txt`, `icsmax_nan.txt`, `temp_nan.txt` and `tempmap_nan.txt` |
| `make_frames.py` | makes the map files and lists of the input checks (they are committed, so normally there is no need to run it) |
| `Run.sh`, `Run_MPI.sh` | the 42 runs and the check, copies of the serial Log.txt and the comparison with MPI |
| `run_stop.sh` | starts stop_rec and stops it part-way (called by `Run.sh` and `Run_MPI.sh`) |
| `Check_prmap.py` | the check (items 1–12) |
| `Fig.py` | Figures 1–3 |
| `result_<configuration>/` | Log.txt and rasters such as H; `*_rr` and p3_ic also Pr0000–Pr0006, p3_mask also Pr0000–Pr0006 and X0000, long_h, long_y, long_rec and stop_rec also FILENUMBER.csv, long_rec and stop_rec also `probes/`, `fluxes/`, `dams/` and `structures/`, and long_rec also summary.csv for the check |
| `Screen_<configuration>.log` | screen records (item 4 looks for the lines of the adopted values and the input checks, items 9 and 11 for the stop messages, and item 12 checks that there is no message of a normal end) |
| `save/` | the state p3_save saved at 2700 s (read by p3_restart) |
| `save_ic/` | the state p3_ic_save saved at 2700 s (read by p3_ic_restart) |
| `save_hold1/`, `save_hold2/` | the states p1_hold_save and p2_hold_save saved at 2700 s (read by p1_hold_restart and p2_hold_restart) |
| `result_serial/` | copies of the 29 Log.txt files left by `Run.sh` (`Log_<configuration>.txt`; compared by `Run_MPI.sh`) |

## Related documents

- [Rainfall and meteorology](../../../docs/en/users_guide/forcing.md#precipitation-list_precip) — settings of prtype, `dt_mapunit`, `dt_maplist` and `runoff_rate`
- [Rainfall interception](../../../docs/en/users_guide/forcing.md#rainfall-interception-list_intercept) — choosing an interception model and the settings of `&list_intercept_fixed`;
  the formulas in [Rainfall and meteorology models explained](../../../docs/en/users_guide/forcing_models.md#1-rainfall-interception)
- [Geographic information](../../../docs/en/users_guide/geoinfo.md#domain-mask-restricting-the-computed-area) — domain mask, sea mask and the values of the output X0000
- [Time management](../../../docs/en/users_guide/time.md#specifying-times-as-strings-_c) — format of the strings with a unit (`_c`);
  the conversion of output intervals and windows into steps in [Display and output intervals](../../../docs/en/users_guide/time.md#display-and-output-intervals)
- [Input and output formats](../../../docs/en/users_guide/io.md#output-file-scheme) — output Pr, the time column of FILENUMBER.csv and Log.txt, and the numeric time columns;
  the formats of map files (text, bil, GeoTIFF) in [Input format](../../../docs/en/users_guide/io.md#input-format-f_input_mode)
- [When a run is stopped part-way](../../../docs/en/users_guide/io.md#when-a-run-is-stopped-part-way) — what remains and what does not
- [Measurement](../../../docs/en/users_guide/record.md) — columns of the probe and transect CSV files and summary.csv
- [Internal hydraulic structures](../../../docs/en/users_guide/structure.md#output-and-monitoring) — columns of the dam CSV and the discharge ledgers of structures
- [Suspend and restart](../../../docs/en/users_guide/restart.md#agreement-with-an-uninterrupted-run) — time axis of a restart and agreement with the uninterrupted run
- developer.md §88 (specification §88.1, relation to `dt_prupdate` §88.4, runoff rate and output Pr §88.5, the last time
  of a series §88.6), §7 (the current frame is read again on a restart; the check of a restart with interception and of the
  number of interception applications in §7.7; the rain at the start of a restart built at the time of the last update in
  §7.8), §160 (time column; the numeric time columns in §160.5, the conversion of the output window into steps in §160.6),
  §200.2 (cells that get rain, checks and reading of map files) and §277 (every row is sent to the disk as it is written)
- A check of the same unit convention: configurations 3, 3' and 3'' of [test/tide](../../tide/en/README.md) (interval
  `dt_timaplist_c` of the list of tide maps)
