> English mirror of tutorials/new_case/README.md. The Japanese file is the master copy.

[日本語](../README.md)

# Tutorial 3: new_case -- making your own case

In [wave](../../wave/en/README.md) and [chichibu](../../chichibu/en/README.md) you ran parameter files that were
prepared for you, in places that were prepared for you. Here **you make the place of your own computation yourself,
and change the settings and the terrain with your own hands**. You will repeat this procedure every time you use
ENCflow for your own research or work.

- **Step 1**: make your own place, copy the Chichibu computation, and check that the results are the same as the
  original
- **Step 2**: change a single setting, run, and compare with the original results
- **Step 3**: replace the terrain with one that you make yourself, and check the results against values worked out by
  hand
- **Step 4**: know what to prepare when you compute real land

We assume you have completed the [chichibu tutorial](../../chichibu/en/README.md) up to Step 5.

**You do not work inside `tutorials/`.** You work inside `~/ENCflow/work/`, which you are going to make yourself.
`tutorials/new_case`, where this page is, only holds the explanation and the files you copy.

**Contents**

- [The whole procedure](#the-whole-procedure)
- [Step 1: Copy, and run as it is](#step-1-copy-and-run-as-it-is)
- [Step 2: Change one setting, and compare](#step-2-change-one-setting-and-compare)
- [Step 3: Replace the terrain](#step-3-replace-the-terrain)
- [Step 4: When you compute real land](#step-4-when-you-compute-real-land)
- [When it does not work](#when-it-does-not-work)
- [Asking an AI agent](#asking-an-ai-agent)
- [Closing remarks](#closing-remarks)

## The whole procedure

The set of things used for one computation is called a **case**. A new case is always made in this order.

1. **Make a place** -- one for each case, inside `work/`
2. **Copy** -- copy the parameter file and the input data from the case closest to your purpose
3. **Run it as it is** -- compute without changing anything, and check that the results are the same as the original
4. **Change one thing, and compare** -- change, run, and compare with the previous results; repeat this
5. **Compare with a hand calculation** -- work out a value that must agree, and compare it with the results

You do not start writing a parameter file from a blank page. If you start from a case that is known to work and
change it one thing at a time, then, when something goes wrong, you know that the last change is the cause.

When you finish this tutorial, the inside of ENCflow looks like this.

```text
~/ENCflow/
├── bin/                        holds the executable encflow itself
├── tutorials/                  teaching material; you copy from here, so do not edit it
│   ├── chichibu/               the original of the first case
│   └── new_case/               this page, and the files you copy
└── work/                       where you keep your own cases (not there at first; you make it)
    ├── mycase/                 the first case (Steps 1 and 2)
    └── valley/                 the second case (Step 3)
```

Every case contains the following four things. In Step 1 you put them together one by one.

| What | Its name in Step 1 | How you prepare it |
|---|---|---|
| Executable | `encflow` | Make a **link** to the one in `bin/` |
| Parameter file | `param.txt` | Copy it from a similar case, and change it |
| Input data | `data_chichibu/` | Copy them from a similar case, or make them yourself |
| Results | `result/` | The computation makes them in the place where you are |

## Step 1: Copy, and run as it is

### Make your own place

```bash
mkdir -p ~/ENCflow/work/mycase   # make the place of your own case
cd ~/ENCflow/work/mycase         # move there
pwd                              # show where you are → .../ENCflow/work/mycase
ls                               # shows nothing (you have just made it, so it is empty)
```

`mkdir` is the command that makes a directory. With `-p` it also makes `work` on the way if it does not exist yet. If
`ls` shows something, there is a case you made before. Make a place with another name.

```text
~/ENCflow/
├── bin/
├── tutorials/
│   └── chichibu/               the original you copy from
└── work/                       you have just made it
    └── mycase/                 ← you are here; still empty
```

On Windows (WSL) type `explorer.exe .`, on macOS `open .`, and an empty folder opens. That is the place you have just
made. Leave this window open, and each time a file is added below, see that the same names as in `ls` appear in the
window too. On Windows, if a new name does not show up in the window, select the window and press the F5 key to refresh
it.

You can use any name instead of `mycase`. When you make your own cases, choose names that tell what is inside, such as
`river_a` or `rain_test`. Use only the letters a to z, digits and `_`: a name with a space or other characters easily
leads to mistakes when you type commands.

### Copy the parameter file

Copy the parameter file that you used in Step 5 of chichibu with `cp`. `cp FROM TO` is the command that copies the first
file and makes a file with the second name.

The first name is long: `~/ENCflow/tutorials/chichibu/en/param_step5.txt`. **But you do not have to type all of it.**
Type the beginning and press the `Tab` key, and the rest is filled in. Type in this order.

| You type | The screen shows |
|---|---|
| `cp ~/E`, then `Tab` | `cp ~/ENCflow/` |
| next `tu`, then `Tab` | `cp ~/ENCflow/tutorials/` |
| next `c`, then `Tab` | `cp ~/ENCflow/tutorials/chichibu/` |
| next `en/p`, then `Tab` | `cp ~/ENCflow/tutorials/chichibu/en/param_step` |
| next `5`, then `Tab` | `cp ~/ENCflow/tutorials/chichibu/en/param_step5.txt` (with a blank after it) |
| next `param.txt`, then `Enter` | The file is copied |

It stops partway in the fourth row because six files begin with `param_step`. If you press `Tab` once or twice more here,
the six are listed. When you see the list, type `5` and go on. **Only names that are really there are filled in.** If
nothing appears however often you press it, you have mistyped, or nothing with that name is there
([Do not type long names in full](../../../docs/en/windows.md#do-not-type-long-names-in-full)).

The finished line is the first one below. Check the result with `ls`.

```bash
cp ~/ENCflow/tutorials/chichibu/en/param_step5.txt param.txt   # copy the settings of Step 5 of chichibu
ls                                                             # param.txt has appeared
```

If you write only a name, such as `param.txt`, the file is made in the place where you are. The original stays where it
was. If you keep the original unchanged, you can compare with it whenever you are lost. (The first two lines of the copy
say that the file is a translation. They are comments, so leave them as they are.)

### Fail on purpose, and learn what is missing

The parameter file alone does not run yet. Run it and see what is missing.

```bash
./encflow param.txt
```

```text
bash: ./encflow: No such file or directory
```

You are told that there is no `./encflow` (macOS shows `zsh: no such file or directory: ./encflow`). `./encflow` means "the
`encflow` **in the place where I am**". There is none here yet. The real one is in `~/ENCflow/bin/`. Instead of copying it,
make a **link** that points to it, in the place where you are.

```bash
ln -s ~/ENCflow/bin/encflow .   # make the link; the final . means "in the place where I am"
ls -l                           # show more about each file, one per line (l is a small letter L)
```

```text
total 8
lrwxrwxrwx 1 taro taro   30 Dec 31 10:05 encflow -> /home/taro/ENCflow/bin/encflow
-rw-r--r-- 1 taro taro 7960 Dec 31 10:02 param.txt
```

With `-l`, `ls` shows more than the names: the size (`30` and `7960`, in bytes) and the date and time of the last change.
The `rwxrwxrwx` and `taro` on the left tell who may read and write the file, and who owns it. You do not need them here.
Your numbers and times may differ.

### A link is a signpost to the real file

The line of `encflow` differs from the line of `param.txt` in two ways.

- **The first letter is `l`**: the mark of a link. An ordinary file has `-`, and a directory has `d`
- **There is a `->` after the name**: what follows it is the place of the real file

All that a link (a symbolic link) holds is the place of the real file. The program is not in it. The size `30` is the
number of characters in `/home/taro/ENCflow/bin/encflow`. When you type `./encflow`, the link is followed to that place
and the real one runs. It is similar to a shortcut in Windows. In wave and chichibu, `make` made this link for you.

```text
~/ENCflow/
├── bin/
│   └── encflow                 the real file; there is only one
└── work/
    └── mycase/                 ← you are here
        ├── encflow             a link that points to the real one above
        └── param.txt           a copy, a separate file from the original
```

You copied `param.txt`, but made a link to `encflow`. The difference is whether you are going to change it.

- **What you change, you copy**: when you open a link and change it, the real file changes. If `param.txt` were a link,
  the file of the tutorial would change with it
- **What you use without changing it, you link**: there is only one real file, so when you update ENCflow and build it
  again, every case runs the new version (if you want to keep the version you used for a computation, you can also
  [copy it](../../../docs/en/install.md#34-run-your-computations-anywhere))

Deleting a link does not delete the real file. The other way round, if you delete the real file, or move `ENCflow`
somewhere else, the link leads nowhere. If `ls` shows `encflow` but running it gives `No such file or directory`, look at
what follows `->` with `ls -l`, and check that the real file is there.

### Run it again, and learn what is missing next

Now that `encflow` is there, run it again.

```bash
./encflow param.txt
```

You do not have to type this line again. Each time you press the `↑` key, one earlier command appears, so press it until
you see `./encflow param.txt` (three times here), and then press `Enter`. Pressing `P` while you hold the `Ctrl` key does
the same.

```text
main: working directory: /home/taro/ENCflow/work/mycase
reading list_sysparam in param.txt
reading list_geoinfo in param.txt
ERROR: geoinfo: failed to probe GeoTIFF: cannot open GeoTIFF: data_chichibu/Chichibu_200m_cond.tif
STOP 1
```

This time it started, and then stopped with a line that begins with `ERROR:`. **The `working directory` in the first line
is the place where you are** (instead of `taro` you see your own user name). ENCflow writes this line first every time you
run it.

The `ERROR:` line says that it cannot open `data_chichibu/Chichibu_200m_cond.tif`. `dir_data = "data_chichibu"` in
`param.txt` means "the `data_chichibu` **inside the place where I am**". Join it to the first line, and you see the place
where it looked: `/home/taro/ENCflow/work/mycase/data_chichibu`. When you copy a parameter file, the data do not come with
it. In your own computations you will replace the data as well, so copy them too.

```bash
cp -R ~/ENCflow/tutorials/chichibu/data_chichibu .   # -R copies a directory with everything in it
ls                                                   # data_chichibu has appeared
ls data_chichibu                                     # Chichibu_200m_cond.tif and others are there
```

Now you have everything you need.

```text
~/ENCflow/work/
└── mycase/                     ← you are here
    ├── encflow                 a link to the executable (the real one is ~/ENCflow/bin/encflow)
    ├── param.txt               the parameter file, a copy of param_step5.txt of chichibu
    ├── data_chichibu/          the input data: elevation, catchment and rivers
    └── result/                 made by the failed run, so there are no results in it yet
```

> **When the data are large**, you can point to their place instead of copying them. If you write
> `dir_data = "../../tutorials/chichibu/data_chichibu"` in `param.txt`, ENCflow goes out by two from the place where you
> are and reads the original data directly. But `~` only works in the terminal: you cannot use it in a parameter file.

### Run it as it is, and compare with the original

```bash
pwd                          # → .../ENCflow/work/mycase
ls                           # check that encflow, param.txt and data_chichibu are there
./encflow param.txt
```

It takes about a minute. Compare the last row on the screen with the last row of the table in
[Step 5](../../chichibu/en/README.md#step-5-boundary-condition-at-the-catchment-outlet) of chichibu.

```text
time, progress, S_surf(m), S_grnd(m), S_total(m), Runge, ex_flux, Cn_max, h_max(m), V_max(m/s)
  ...
  6:00:00.00 100.0%    0.0144     0.0104     0.0248    0.0%      0    0.2447    3.1213    3.2487
main: program terminated normally
```

**A copy in which nothing was changed must give exactly the same numbers as the original.** The results of ENCflow do
not change, to the last digit, even if the number of threads differs. If they differ, you copied another file or changed
something in it. Do not go on: start again from `cp`.

> On a computer that differs from the one used for the table in the tutorial (Linux), such as a Mac, only the last digit
> may differ slightly. In that case run Step 5 once more in `~/ENCflow/tutorials/chichibu`, and compare with that result.

When they are the same, you have your own case, and you know that it works. From here on you change it little by little.

## Step 2: Change one setting, and compare

### Predict the result

The rain in Chichibu was 100 mm in one hour (200 mm/h at its strongest). Halve it: 50 mm in one hour (100 mm/h at its
strongest). In the original computation the peak discharge at transect 4, near the catchment outlet, was 5,482 m³/s.

**What will the peak discharge be if the rain is halved?** Before you run it, write your prediction on a piece of paper.
You learn the most when the result differs from what you predicted.

### Copy, then change

Do not touch the original `param.txt`; change the copy. As long as the original is there, you can always compare with it
and always go back to it.

```bash
cd ~/ENCflow/work/mycase       # move to the place of your case (also when you have reopened the terminal)
pwd                            # → .../ENCflow/work/mycase
cp param.txt param_rain.txt    # make a copy
ls                             # param_rain.txt has appeared
explorer.exe .                 # open the place where you are (on macOS, open .)
```

In the window that opens, open `param_rain.txt` with Notepad or a similar program
([Viewing and editing files](../../../docs/en/windows.md#viewing-and-editing-files)), change the following three places
and save.

| Where | Original line | Changed line |
|---|---|---|
| The 5th line from the top | `! Step 5: Setting the boundary condition at the catchment outlet` | `! half the rain (peak 200 -> 100 mm/h)` |
| `&list_sysparam`, after `dir_data` | (none; add a line) | `dir_result = "result_rain"` |
| `&list_precip`, the second `prval` | `prval(:,2) =  30, 200` | `prval(:,2) =  30, 100` |

- **The line of the rain**: this is the only place that changes the computation itself.
- **`dir_result`**: the name of the directory where the results are written. Without it, the name is always `result`. If
  you run without changing it, **the previous results are overwritten** and you have nothing to compare with.
- **The comment at the top**: what follows `!` does not affect the computation, so write in your own words what this
  computation is. It is a message to yourself one month from now.

### Check that only what you changed has changed

`diff` is the command that compares two files and shows only the lines that differ.

```bash
diff param.txt param_rain.txt
```

```text
5c5
< ! Step 5: Setting the boundary condition at the catchment outlet
---
> ! half the rain (peak 200 -> 100 mm/h)
26a27
>   dir_result = "result_rain"
70c71
<   prval(:,2) =  30, 200
---
>   prval(:,2) =  30, 100
```

Lines that begin with `<` are from the first file, lines that begin with `>` are from the second. The numbers are line
numbers, and `c` means a changed line, `a` an added line and `d` a deleted line. **If only the three places you meant to
change are shown**, the edit is right. If other lines appear too, you have changed something without noticing.

### Run, and compare

```bash
./encflow param_rain.txt
ls                                                    # result_rain has appeared
cp ~/ENCflow/tutorials/new_case/Plot_compare.plt .    # copy the script that plots results on top of each other
gnuplot -c Plot_compare.plt 4 result result_rain      # plot the discharge at transect 4 for both
```

A window with the graph opens. When you have looked at it, press Enter in the terminal to close it. If you bring the same
line back with the `↑` key and add `compare.png` at the end, so that it reads
`gnuplot -c Plot_compare.plt 4 result result_rain compare.png`, you get an image file in the place where you are
instead of a window. Use it when you put the graph into a report.

![Step 2: discharge at transect 4 before and after halving the rain](figs/step2_compare.png)

The numbers written in the graph are the peak discharges. Against 5,482 m³/s in the original computation, half the rain
gives 1,571 m³/s. **The rain is half, but the peak discharge falls to a little under 30 percent.** The peak also comes
more than an hour later, at 222 minutes instead of 153. How does this compare with your prediction? There are two
reasons.

- **The amount that soaks into the ground hardly decreases.** The last S_grnd in the table on the screen is 0.0104 m in
  the original computation and 0.0099 m with half the rain. About the same amount is taken from both, so less than half
  of the water reaches the rivers.
- **The shallower the water, the more slowly it flows.** From the peak at transect 1 to the peak at transect 4 it takes
  103 minutes in the original computation and 163 minutes with half the rain. The water arrives little by little over a
  longer time, so the peak of the discharge is low and gentle.

The peak discharge at each transect and its time are listed in `result/summary.csv` and `result_rain/summary.csv`. In
the rows that begin with `flux`, the 4th column is the time (minutes) and the 5th column is the peak discharge (m³/s).

### Write down what you found

When you have compared them, add what you found to the comment at the top of `param_rain.txt` as well.

```
! half the rain (peak 200 -> 100 mm/h)
! result: peak at transect 4 is 1,571 m3/s (222 min); 5,482 m3/s (153 min) with the original settings
```

`mycase` now looks like this. There is one result directory for each parameter file.

```text
~/ENCflow/work/
└── mycase/                     ← you are here
    ├── encflow                 a link to the executable
    ├── data_chichibu/          the input data; both computations use the same data
    ├── param.txt               the original settings
    ├── result/                 the results of param.txt
    ├── param_rain.txt          the settings with half the rain
    ├── result_rain/            the results of param_rain.txt
    └── Plot_compare.plt        the script that plots results on top of each other
```

If you no longer know which settings gave a result, look inside the result directory. It holds a copy of the parameter
file as it was when the computation started, such as `result_rain/param_rain.txt`.

### Try other settings too

By repeating the same procedure you can find out the effect of any setting.

1. Copy `param.txt` to another name
2. Change only one place, and give `dir_result` another name too
3. Check with `diff` that only what you changed has changed
4. Run, and compare with the original results

**Change only one thing at a time.** If you change two at once and the results change, you cannot tell which of the two
did it.

As an exercise, change `rn0_rw` (the roughness of the channel), which expresses how hard it is for the river to flow,
from 0.04 to 0.03. Will the peak discharge at transect 4 increase or decrease?

<details>
<summary>Answer</summary>

It increases to 6,753 m³/s. The time of the peak is 130 minutes, 23 minutes earlier than in the original computation.
When the river flows more easily, the water from all over the catchment arrives together within a shorter time. The
amount of rain is the same, but the peak discharge changes with how the water gathers.

</details>

## Step 3: Replace the terrain

### Make a second place

You kept computations that differ only in the settings side by side in the same place. **For a computation with another
terrain, make a separate place.** The input data, the places you measure and the outlet of the water all change.

```bash
mkdir -p ~/ENCflow/work/valley                       # make the place of the second case
cd ~/ENCflow/work/valley                             # move there
pwd                                                  # → .../ENCflow/work/valley
ls                                                   # shows nothing (empty)
ln -s ~/ENCflow/bin/encflow .                        # the link to the executable
cp ~/ENCflow/work/mycase/param.txt .                 # the parameter file of the first case
```

`cp FROM .` means "copy it into the place where I am, with the same name".

Next, copy three scripts from `tutorials/new_case`. The three lines differ only in the last file name, so once you have
typed one, change it to get the next.

1. Type the first line below, using the `Tab` key
2. Bring the line back with the `↑` key
3. Delete from the end with the `Backspace` key (the `delete` key on macOS), back to `cp ~/ENCflow/tutorials/new_case/`
4. Type `Plot_c` and press `Tab`: it becomes `Plot_compare.plt`. Then type `.` and press `Enter`
5. In the same way as 2 to 4, get `Plot_grid.plt` from `Plot_g` and copy it too

```bash
cp ~/ENCflow/tutorials/new_case/make_valley.py .     # the script that makes the terrain
cp ~/ENCflow/tutorials/new_case/Plot_compare.plt .   # the script that plots the discharge
cp ~/ENCflow/tutorials/new_case/Plot_grid.plt .      # the script that draws a map
ls                                                   # five files are there
```

```text
~/ENCflow/work/
├── mycase/                     the first case; you do not touch it any more
└── valley/                     ← you are here
    ├── encflow                 a link to the executable
    ├── param.txt               a copy from the first case; you will change it to fit the valley
    ├── make_valley.py          the script that makes the terrain
    ├── Plot_compare.plt        the script that plots the discharge
    ├── Plot_grid.plt           the script that draws a map
    └── data_valley/            the input data; not there yet, you make them next
```

### Make the terrain data

You make a V-shaped valley that falls toward the east.

```bash
python3 make_valley.py       # makes data_valley/z_valley.txt
ls data_valley               # z_valley.txt is there
```

Open the new `data_valley/z_valley.txt` with Notepad or a similar program. Terrain data are nothing but a table of
numbers: the elevation of each cell.

```text
229.50 229.00 228.50  ...  200.50 200.00      row 1 (the northernmost)
224.50 224.00 223.50  ...  195.50 195.00      row 2
  ...
129.50 129.00 128.50  ...  100.50 100.00      row 21 (the valley floor)
  ...
229.50 229.00 228.50  ...  200.50 200.00      row 41 (the southernmost)
```

(The words on the right are explanations added here. The file contains only the numbers.)

- One number is the elevation (m) of one cell. There are 60 numbers across and 41 rows.
- **Row 1 is the northernmost, and the first number of a row is the westernmost.** It is a map turned into numbers as it
  is.
- One cell is meant to be 50 m square, so the land is 3,000 m from west to east and 2,050 m from north to south. The table
  does not say this. You write it in the parameter file later.

As long as it is a table of numbers, you can make it in any way you like. If you change the numbers at the top of
`make_valley.py`, you get a valley of another size or slope. A table made with a spreadsheet such as Excel and saved as
"CSV (Comma delimited)" or "Text (Tab delimited)" can be read too. The `.xlsx` file that you get when you simply save, and
a file saved as "CSV UTF-8 (Comma delimited)", whose name looks almost the same, cannot be read.

**Put nothing but numbers in the table.** If there is a line of headings, a cell left empty or a space inside a number,
ENCflow stops before the computation begins and shows what does not fit
([Rules for text tables](../../../docs/en/users_guide/io.md#rules-for-text-tables)).

### Replace every setting that belongs to the terrain

When you replace the terrain, change not only the name of the elevation file but **every setting that was chosen for the
previous terrain**. Open `param.txt` with Notepad or a similar program and change the following, from top to bottom.

| Group | Original setting | Changed to | Reason |
|---|---|---|---|
| `&list_sysparam` | `dir_data = "data_chichibu"` | `dir_data = "data_valley"` | The input data are in another place |
| same | `f_input_mode = 4` | `f_input_mode = 1` | The elevation is text, not GeoTIFF |
| same | `f_output_mode = 5` | `f_output_mode = 1` | The position on the map is unknown, so GeoTIFF cannot be written |
| `&list_geoinfo` | (none; add two lines) | `nx = 60`<br>`ny = 41` | A text file does not say how many cells there are |
| same | `dx = 200.0`<br>`dy = 200.0` | `dx = 50.0`<br>`dy = 50.0` | The side length of a cell (m) |
| same | `f_masktype = 1` | `f_masktype = 0` | No catchment mask; every cell is computed |
| same | `fn_z = "Chichibu_200m_cond.tif"` | `fn_z = "z_valley.txt"` | The elevation file |
| same | `fn_mask`, `fn_rw`, `rn0_rw` | delete all three lines | The catchment mask, the channel mask and the channel roughness belong to Chichibu |
| `&list_record` | the 4 lines of `pbxy` | `pbxy(:,1) = 30, 21` only | On another terrain, a cell with the same number is another place |
| same | the 4 lines of `flxy` | `flxy(:,1) = 30, 41, 30, 1`<br>`flxy(:,2) = 60, 41, 60, 1` | The same reason; measure halfway down the valley and at the east end |
| `&list_bound_stage` | the whole group | `&list_bound_edge` below | The outlet of the water is in another place and is set in another way |

For the last one, `&list_bound_stage`, replace everything from its first line to the closing `/` with these three lines.

```
&list_bound_edge
  f_bc_e = 1
/
```

In Chichibu the catchment outlet was inside the computed area, so you specified the cells of the outlet. This valley
continues to the east end of the area. `f_bc_e = 1` lets the water that reaches the east edge flow out as it is. Edges
that you do not write remain walls that let no water through.

> **Do not forget the closing `/`.** The `/` is the mark that says "this group ends here". Without the `/`, or if
> `&list_bound_edge` is misspelt, ENCflow stops before the computation starts and shows the number of the line.

Change the rain too, to one that is easy to check by hand. Make the three `prval` lines of `&list_precip` as follows. Rain
of 50 mm/h keeps falling at the same strength for 3 hours (180 minutes) and stops at 181 minutes.

```
  prval(:,1) =   0,  50
  prval(:,2) = 180,  50
  prval(:,3) = 181,   0
```

Change the comment at the top to describe this case, and save. When you have finished, compare with the original file.

```bash
diff ~/ENCflow/work/mycase/param.txt param.txt
```

If everything in the table shows up, it is all right.

### Run it

```bash
pwd                          # → .../ENCflow/work/valley
ls                           # check that encflow, param.txt and data_valley are there
./encflow param.txt
```

The valley is small, so it finishes in a few seconds.

```text
time, progress, S_surf(m), S_grnd(m), S_total(m), Runge, ex_flux, Cn_max, h_max(m), V_max(m/s)
  0:00:00.00   0.0%    0.0000     0.0000     0.0000    0.0%      0    0.0000    0.0000    0.0000
  0:30:00.00   8.3%    0.0168     0.0025     0.0193   96.9%      0    0.2767    0.2492    0.8633
  1:00:00.00  16.7%    0.0242     0.0050     0.0292    0.0%      0    0.5195    0.7366    1.7983
  ...
  3:00:00.00  50.0%    0.0243     0.0150     0.0393    0.0%      0    0.5257    0.7520    1.8226
  ...
  6:00:00.00 100.0%    0.0003     0.0194     0.0197    0.0%      0    0.1148    0.0523    0.2796
main: program terminated normally
```

If it stops, look for a similar message in the table of [When it does not work](#when-it-does-not-work). You can also
compare your file, with `diff`, with the answer in `~/ENCflow/tutorials/new_case/en/param_valley.txt`. Differences in
the comments do not affect the computation.

### Check three things

A computation that ran to the end is not necessarily right. **ENCflow only computes according to the settings you wrote;
it does not know whether they are what you had in mind.** For every new case, always check the following three things.

#### 1. Is the terrain what you had in mind?

`result/Z0000.txt` is the elevation that ENCflow **actually used in the computation**. Draw it as a map.

```bash
gnuplot -c Plot_grid.plt result/Z0000.txt    # elevation
gnuplot -c Plot_grid.plt result/H0004.txt    # depth after 2 hours (the 4th output, every 30 minutes)
```

The windows open one at a time. Close the first with Enter before you type the next line.

| Elevation used in the computation | Depth after 2 hours |
|---|---|
| ![Step 3: elevation of the valley, with the transects and the probe](figs/step3_terrain.png) | ![Step 3: depth after 2 hours](figs/step3_depth.png) |

- The axes show the column number counted from the west and the row number counted from the north. See that they go up to
  60 and 41, and that the valley floor runs along the middle and falls toward the east.
- See that the transects, the red arrows, cross the valley, and that the probe, the black dot, is on the valley floor.
  Draw a transect from the right bank to the left bank as you face downstream. If you draw it the other way round, the
  discharge becomes negative.
- The water gathers on the valley floor and is deeper downstream, as you would expect from the terrain.

If the number of values in the table does not agree with `nx` and `ny`, ENCflow stops before the computation begins. But it
cannot recognize **a table that has the right number of values and the wrong contents**. A table that is upside down, or
one with heights in centimetres, is computed as it is. The only ways to notice it are to look at the map like this and to
compare with the hand calculation below.

This map also helps you decide where to put the probes and transects of your own case. When you move the mouse over the
window, the column number and the row number of that place appear at the lower left of the window. They have decimals, so
round them to the nearest whole number.

#### 2. Does the amount of water agree with a hand calculation?

When rain keeps falling at the same strength, the time comes when exactly as much water leaves through the outlet as
falls. The discharge at that time can be worked out by hand.

| What | Calculation | Value |
|---|---|---|
| Area of the valley | 60 × 41 cells × 50 m × 50 m | 6,150,000 m² |
| Rain that flows | 50 mm/h × (1 − 0.2) − 5 mm/h | 35 mm/h = 0.035 m/h |
| Discharge at the outlet | 0.035 m/h × 6,150,000 m² ÷ 3,600 s | 59.8 m³/s |

The 0.2 and the 5 mm/h in the second row were put in at Step 4 of chichibu: the fraction of the rain held by the leaves,
`ic_alpha`, and the rate of soaking into the ground, `gw_infil_mmh`. **A case that you copied also contains settings that
you do not remember writing.** If you forget them and calculate with 50 mm/h, you get 85.4 m³/s, which does not agree
with the results.

Plot the value worked out by hand on the discharge at transect 2, at the east end.

```bash
gnuplot -c Plot_compare.plt 2 result ref=59.8    # after ref=, write the value worked out by hand
```

![Step 3: discharge at the outlet of the valley, and the value worked out by hand](figs/step3_hydro.png)

The discharge reaches the 59.8 m³/s worked out by hand in about an hour and a half, and does not change until the rain
stops at 3 hours. The peak discharge at transect 2 recorded in `result/summary.csv` is 59.79 m³/s. The area, the rain, the
amount that soaks in and the outlet are all computed the way you had in mind.

If they do not agree, do not go on until you know why. The settings may be wrong, or your hand calculation may have
overlooked something.

For example, if you forget to change `dx` and `dy` and leave them at 200, the computation still runs to the end. The peak
discharge at transect 2 becomes 829 m³/s. Nothing in that number tells you that it is wrong. You can only notice it if you
have worked out beforehand the value that it must agree with.

#### 3. Is the computation stable?

The `Cn_max` column on the screen is 0.53 at its largest and stays below 1. `ex_flux` also stays 0. `Cn_max` grows when you
make the cells smaller or when the water gets deeper, and the computation stops when it exceeds 1. As a rule of thumb,
when you halve the grid spacing, halve the time step `dt` too
([Courant number and how to choose the time step](../../../docs/en/users_guide/courant.md)).

## Step 4: When you compute real land

The procedure is the same as in Step 3; only the elevation file becomes a real one. The following table lists what to
prepare and the settings it goes with.

| What to prepare | Setting | What to be careful about |
|---|---|---|
| Elevation | `fn_z` | With GeoTIFF, set `f_input_mode = 4`; `nx` and `ny` are not needed. Fill the depressions first ([Step 1 of chichibu](../../chichibu/en/README.md#why-depression-filling-is-necessary)) |
| Area to compute | `f_masktype = 1`<br>`fn_mask` | 1 for the cells inside the catchment, 0 outside |
| Position of the rivers | `fn_rw`<br>`rn0_rw` | 1 for the channel cells. Condition the height of the river bed too ([Step 2 of chichibu](../../chichibu/en/README.md#conditioning-the-bed-elevation)) |
| Outlet of the water | `&list_bound_stage`<br>`&list_bound_edge` | The outlet cells if you cut the area out along the catchment (Chichibu); an edge if you compute a rectangle as it is (the valley) |
| Rain | `prval` | For observed rain, list the times and the intensities ([the rainfall and meteorology chapter](../../../docs/en/users_guide/forcing.md)) |
| Roughness of the ground | `rn0`, or `fn_rn` | There are guide values for each land use ([the geographic information chapter](../../../docs/en/users_guide/geoinfo.md#roughness-manning-coefficient)) |
| Places to measure | `pbxy`<br>`flxy` | Check with `Plot_grid.plt` that they are on the river |

- **Put the elevation, the area and the river data on the same grid**: the same area, with cells of the same size and in
  the same number. Use GIS software such as QGIS to cut out the area you need, to put the data on the same grid and to
  convert them to a format such as GeoTIFF. ENCflow has no function for this work.
- **Match the position of the rivers with the valleys of the elevation.** When a river line is turned into cells, some of
  them end up one cell away from the bottom of the valley, and the settings of the river are given to the side of the
  valley instead. The tool [river_flowline](../../../utils/river_flowline/en/README.md), which comes with ENCflow, moves
  them back onto the valleys of the elevation.
- **Elevation data**: for Japan you can use the digital elevation models of the
  [Fundamental Geospatial Data](https://www.gsi.go.jp/kiban/) of the Geospatial Information Authority of Japan (the page is
  in Japanese). They give the height of the ground without buildings and trees, and the ones with a spacing of 10 m cover
  the whole country. They are distributed as XML files, so you have to convert them to a format such as GeoTIFF. For the
  world there are data such as
  [Copernicus DEM GLO-30](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM),
  with a spacing of 30 m. Their heights include buildings and trees, so a bridge or a wood over a river can look as if it
  blocked the way of the water.
- **Put in the real data one at a time.** First replace only the elevation, then the area and the rivers, the rain and the
  roughness, in this order, and each time run it and check the three things of Step 3. If you replace everything at once
  and something goes wrong, you cannot trace the cause.
- **Start with a coarse grid.** If you halve the grid spacing, the number of cells becomes four times as large and the time
  step half as long, so the computation takes about eight times as long.
- **You need not wait for the end of a long run to check it.** While the run is in progress, open another terminal and move
  to the same place, and you can plot the results up to that moment. When you notice a mistake, hold the `Ctrl` key and
  press `C` to stop the run, correct the mistake and start again. If the results look right but you cannot wait for the
  end, type `touch result/stop.txt` in the other terminal. The run ends within about a second, after writing the
  distributions of the maxima up to that moment (`H9999.txt`). With `Ctrl` + `C` the distributions of the maxima are lost
  ([Ending a run early](../../../docs/en/users_guide/io.md#ending-a-run-early)).
- **Agreeing with a hand calculation and agreeing with the real river are two different things.** Until you compare with
  the observed discharge of a real flood or with the height of flood marks, even results that look plausible cannot be
  relied on. In the Chichibu catchment, changing only the way the height of the river bed is given changes the peak
  discharge at transect 4, near the outlet, by a factor of about two
  ([examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md#effect-of-the-conditioned-bed)).

### Starting from a case other than Chichibu

If your purpose is not rain and river flow, copy from a case that is closer to it. The
[use-case guide](../../../docs/en/users_guide/usecases.md) finds examples by the name of the phenomenon: tsunamis, river
floods, sediment, water quality and others. Copy an example as a whole directory. For `levee_breach`, for instance, an
example in which a levee breaks and the water floods a town, do the following.

```bash
cp -R ~/ENCflow/examples/levee_breach ~/ENCflow/work/my_levee   # copy it under your own name
cd ~/ENCflow/work/my_levee                                      # move to the copy
pwd                                                             # → .../ENCflow/work/my_levee
ls                                                              # README.md, param.txt and others
make                                                            # make the link and the input data
```

A case inside `work/` is at the same depth as an example inside `examples/`. So the places written with `../../` in the
files of an example still work in your copy. From here on, follow the section on running in the README of the example. As
always, first **run it as it is and compare with the results shown in its README**. (If you use
[only part of the repository](../../../docs/en/partial_checkout.md) and do not have the example, move to `~/ENCflow` before
you copy, and get it with `./get.sh add examples/levee_breach`.)

Many examples make their input data and figures with NumPy and Matplotlib of Python. If `make` stops with
`No module named 'numpy'`, install them on Ubuntu (WSL) with `sudo apt install python3-numpy python3-matplotlib`. For
other ways, see ["Python environment" in the bmi tutorial](../../bmi/en/README.md#python-environment).

## When it does not work

First look at the line at the very top, `main: working directory:`. **If you are not in the place you thought, the place is
all you have to correct.** Move there with `cd` and type the same line again (the `↑` key brings it back).

If the place is right, look for the line that begins with `ERROR:`, `ABORT:` or `Fortran runtime error:`. That one line
says why it stopped. The lines after it, `#0`, `#1` and so on, are for developers who trace the cause; you do not have to
read them.

| Part of the message | Meaning and what to do |
|---|---|
| `./encflow: No such file or directory`<br>`no such file or directory: ./encflow` | There is no `encflow` where you are. Check the place with `pwd`; if it is right, `ln -s ~/ENCflow/bin/encflow .`. If `ls` shows `encflow` and you still get this, the real file is not where the link points. Look at what follows `->` with `ls -l` |
| `ln: … File exists` | A link of the same name is already there. Look at what follows `->` with `ls -l`; if it is right, go on |
| `cannot open param.txt: no such file` | That parameter file is not where you are. Check with `pwd` and `ls` |
| `cannot open GeoTIFF: data_…`<br>`cannot open text file data_…` | The input data are not there. Look inside, for example with `ls data_valley`, and check the spelling of `dir_data` and of the file name |
| `not a TIFF (bad byte-order mark)` | It tried to read a text elevation file as GeoTIFF. Set `f_input_mode = 1` |
| `nx is missing or invalid` | The terrain is text, but `nx` and `ny` are not written |
| `there is no group named &list_…` | The name of the group is misspelt. A similar name follows `did you mean` |
| `… has no / at its end` | There is no `/` at the end of that group. If `full-width character` follows, the `/` is a full-width (Japanese) one |
| `the quotation mark is not closed` | The second `"` around a file name or another string is missing |
| `a / outside quotation marks ends the group …` | There is a `/` inside a value. Write `0.1` for `1/10`, and put file names between `"` |
| `… is outside the groups and is not read` | A setting stands behind the `/` that ends the group, or the `&` at the beginning of a group is missing or is a full-width one |
| `Cannot match namelist object name …`<br>`Equal sign must follow namelist object name …` | A mistake in the parameter file. Look near the characters shown at the end. Common causes are spelling mistakes, full-width (Japanese) characters (spaces, digits, `”` and `＝`), and a file name without `"` around it |
| `failed to read namelist: End of file` | The group named on the same line (such as `list_precip`) is not in the parameter file |
| `probe 2 is outside the domain`<br>`point R of flux 2 is outside the domain` | Cell numbers of probes or transects of the previous terrain are still there, and they are outside the present grid |
| `group 1 cell (239,19) is outside the domain` | The outlet of the previous terrain (`&list_bound_stage`) is still there |
| `line 1 of … has 60 values, but nx = 80`<br>`… has 41 rows, but ny = 50` | The number of values in the table does not agree with `nx` and `ny`. See whether `nx` and `ny` of the previous terrain are still there. If they are right, correct the table. The number after `line` is the row: a number is missing in it, or there is a space inside a number. In line 1, a title of the table may still be there |
| `… has 42 rows, but ny = 41` | There is one row too many. Often a line of headings is still above the numbers |
| `line 21 of … has an empty cell at column 1` | A table made with a spreadsheet has a cell left empty. The number after `column` is the position from the left |
| `cannot read row 21 of …: Bad real number in item 5 …` | The table contains something other than a number. After `row` comes the row number, after `item` the position from the left |
| `… starts with a byte order mark (BOM)` | The file was saved as "CSV UTF-8 (Comma delimited)". Save it again as "CSV (Comma delimited)" |
| `f_output_mode requests GeoTIFF output but …` | GeoTIFF cannot be written for a terrain without position information. Set `f_output_mode = 1` |
| `Courant number exceeds 1.0` | Water is collecting somewhere and getting deep, or the time step `dt` is too large. If `h_max` keeps growing, check the outlet of the water |
| `cannot find result/… from …` | The file to plot is not there. What follows `from` is the place where you are. If the place is right, check that the computation did not stop on the way |
| `python3: command not found`<br>`Command 'python3' not found` | Python is not installed yet. Install it with `sudo apt install python3` on Windows (WSL), or `brew install python3` on macOS |

Even if it does not stop, the settings are not read the way you meant in the following cases.

| What you see | What to check |
|---|---|
| `WARNING: … is not read, because fn_… is not written …` near the top of the screen | The run does not use the settings of that group. To use them, add the line `fn_… = "-"` to `&list_sysparam` |
| The discharge at the outlet stays 0 and `h_max` keeps growing | Does the `WARNING:` above name `fn_boundary`? Is `&list_bound_edge` there? Is `f_bc_e` the edge where the water should leave? |
| There are no `probes` and `fluxes` in `result/` | Does the `WARNING:` above name `fn_record`? Is `&list_record` there? |
| North and south are exchanged on the map | Is the first row of the table the northernmost? |
| The previous results are gone | Did you run without changing `dir_result`? |
| `diff` shows every line as different | The program you edited with changed the form of the line breaks. It does not affect the computation |

## Asking an AI agent

The procedure is the same when you leave the work to an AI agent. **Give the place** in your request, and ask for the
checks on the way too. For example, write as follows.

> Copy `~/ENCflow/work/mycase` to `~/ENCflow/work/mycase2`. First run it without changing anything and check that the
> results are the same as the original. Then make only the rain 1.5 times as strong, run it, show me the changed lines
> with `diff`, and compare the peak discharge at transect 4 with the previous result. Finally, tell me the full path of
> the place you made.

Once you have done this procedure yourself, you notice when an agent skips a check. When it is done, move with `cd` to the
place it told you, and check with your own eyes with `pwd` and `ls`
([Using ENCflow with AI agents](../../../docs/en/ai_guide.md)).

## Closing remarks

You have gone once through the procedure for making your own case. Here it is again.

1. Make a place inside `work/`
2. Copy from the closest case
3. Run it as it is, and check that the results are the same as the original
4. Change one thing, check with `diff`, run and compare
5. Check that the results agree with a value worked out by hand

`work/` is not under the control of git, so what you delete there cannot be brought back. For important cases, keep a copy
of the parameter files and the input data in another place too
([Exchanging files with the Windows side](../../../docs/en/windows.md#exchanging-files-with-the-windows-side)). With these
two and the same version of ENCflow you can compute the same results again.

From here, the following will help.

- Finding the features and the examples to use from the phenomenon --
  [use-case guide](../../../docs/en/users_guide/usecases.md)
- Running computations from Python and coupling ENCflow with other models (only if you need it) --
  [tutorial 4: bmi](../../bmi/en/README.md)
- Looking up the meaning of a setting and the basis of its default -- [users guide](../../../docs/en/users_guide.md)
- Reading how the results differ with the settings in the Chichibu catchment --
  [examples/chichibu_flood](../../../examples/chichibu_flood/en/README.md)

The figures of this document can be redrawn in one go with `./Fig_new_case.sh` run from the case directory. It needs
gnuplot and Python 3, and draws both the Japanese and the English figures.
