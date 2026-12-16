> English mirror of docs/install.md. The Japanese file is the master copy.

# Installation Guide

Installing ENCflow amounts to "get a Fortran compiler and run
`make install`". No external libraries are required, and no
administrator privileges (sudo) are needed. The products are simply
placed in `bin/` inside the repository, so if you ever want them
gone, deleting the whole directory restores your system exactly.

- On Windows / new to Unix -> [Using ENCflow on Windows](windows.md)
- Just want it running -> [1. Up and running in 5 minutes](#1-up-and-running-in-5-minutes)
- Adding examples and test cases, or working with an AI agent -> [1.1 Adding examples and test cases later](#11-adding-examples-and-test-cases-later)
- Plotting in the tutorials -> [2. Installing the visualization tools](#2-installing-the-visualization-tools-gnuplot-paraview)
- Faster on multiple cores -> it is parallel with no action needed ([3.3](#33-openmp-parallelism-is-on-from-the-start))
- On a cluster or supercomputer -> [4. Building the MPI hybrid version](#4-building-the-mpi-hybrid-version)
- With a compiler other than gfortran -> [5. Switching compilers](#5-switching-compilers)
- Got an error -> [7. Troubleshooting](#7-troubleshooting)
- Checking for a newer version, or updating -> [8. Checking for and installing updates](#8-checking-for-and-installing-updates)

## 1. Up and running in 5 minutes

> **New to Unix / Linux, or on Windows? Start with
> [Using ENCflow on Windows](windows.md).** It walks you, in order,
> from setting up WSL (the standard Linux environment on Windows)
> through terminal basics and file exchange. This section assumes a
> working terminal (including Ubuntu under WSL).

All you need are git and gfortran.

**Ubuntu / Debian / WSL**:

```bash
sudo apt install -y git gfortran make
```

**macOS** (Homebrew):

```bash
brew install gcc    # gfortran ships with gcc
```

Note that `make` here means **GNU make**. The standard `make` on
Linux, WSL, and macOS is GNU make, so normally you need not think
about it. On BSD-family systems such as FreeBSD, install GNU make
(e.g. `pkg install gmake`) and read `make` as `gmake` throughout.

Then, on any platform. `git clone` copies (clones) a repository
published on GitHub — the whole project, with source code, examples,
and documentation — onto your own PC. The steps below take the whole
project at once, with the examples, the test cases and their result
figures (a download of about 360 MB, taking about 850 MB of disk right
after the clone; on a slow connection or to save disk space, you can
instead take only the program and the documents, as in
[1.1](#11-adding-examples-and-test-cases-later)):

```bash
git clone --filter=blob:none https://github.com/ENCflow/ENCflow.git
cd ENCflow         # move into the cloned directory
cd src             # move into the source directory
make install       # build -> ../bin/encflow is created
```

`--filter=blob:none` means "fetch the contents of the files of past
versions only when they are used" (without it, the figures of past
versions are downloaded too, about 0.9 GB). If your Git is old and
reports `unknown option`, use `--depth 1` (take only the latest
version) instead.

Verify the installation (this runs the first example and
automatically compares it against the verified results):

```bash
cd ../test/wave    # move into the first example's directory
./Run.sh           # run and auto-compare against the verified results
```

If the last line reads `=== regression test PASS ===`, your build of
ENCflow produces the same answers as the development environment, in
every printed digit. Installation is complete. With a compiler, OS or
CPU different from the development environment (Linux, x86-64,
gfortran), differences such as the implementation of the math
functions can change the last digits, and the test may print `FAIL`.
In that case see "The regression test does not PASS" in
[Sec. 7](#7-troubleshooting). Next stop: the
[tutorial](../../tutorials/wave/en/README.md) (the tutorials use
gnuplot to plot the results, so it is smoothest to install it first —
[Sec. 2](#2-installing-the-visualization-tools-gnuplot-paraview)).

### 1.1 Adding examples and test cases later

On a slow connection or to save disk space, clone as below instead of the `git clone` of chapter 1. This checks
out only the program and the documents at first (a download of a dozen MB or so), and you add examples and test
cases when you need them. If you cloned everything as in chapter 1, everything is already here and you do not
need this section.

```bash
git clone --filter=blob:none --depth 1 --sparse https://github.com/ENCflow/ENCflow.git
cd ENCflow         # move into the cloned directory
./get.sh core      # check out the program and the documents (src, utils, tutorials, the docs text, test/wave, ...)
cd src             # move into the source directory
make install       # build -> ../bin/encflow is created
```

`--filter=blob:none --depth 1 --sparse` means "fetch the contents of a file only when it is checked out, take only
the latest version, and start with just the files at the top". Then verify the installation as in chapter 1
(`cd ../test/wave` and `./Run.sh`).

`./get.sh core` checks out the program and the documents; from `examples/` (the examples) and `test/` (the
verification cases) it takes only `examples/List_samples`, the annotated parameter samples, and `test/wave`, the
first test case. Add the others from the top of the repository with `get.sh`. The four commands below are
separate uses; run only those you need.

```bash
./get.sh list                    # the tutorials, examples and test cases, and whether each is here
```

```bash
./get.sh add examples/meander    # add one example with its figures (list as many as you like)
```

```bash
./get.sh text                    # everything but the figures (the text, parameters and data of every example and test case; a few tens of MB)
```

```bash
./get.sh all                     # everything (with the figures; the same as cloning everything as in chapter 1)
```

- With a partial checkout and an AI agent, `./get.sh text` is recommended. The agent builds a case on the READMEs
  and parameter files of the examples and test cases, so it can find and read them when they are here
  ([Using ENCflow with AI agents](ai_guide.md)). The figures are not here, but you can see them on the GitHub
  pages, and `./get.sh add <directory>` adds the figures of a case.
- Files that are not checked out can still be listed with `git ls-tree -r --name-only HEAD` and read with
  `git show HEAD:<path>` (which fetches only that file).
- The checked-out set can only grow; there is no command to shrink it (by the way git works, the results in a
  directory that is taken out may be deleted with it). To shrink it, move your own work elsewhere and clone again.
- To update to a new version, run `./get.sh update` ([chapter 8](#8-checking-for-and-installing-updates)). An
  update keeps the checked-out set as it is.
- `make install` and `make clean` at the top of the repository skip the directories that are not checked out
  (each is reported on one line, such as "skip test/chichibu: not checked out"; this is not an error).
- A ZIP download has everything (it is not a git clone, so `get.sh` does not work there).
- A partial checkout needs Git 2.26 or later (check with `git --version`). With an older Git, clone everything as
  in chapter 1.

## 2. Installing the visualization tools (gnuplot, ParaView)

ENCflow itself does not depend on any visualization tool (results are
plain matrix text or GeoTIFF, readable by GIS, Python, Excel, and so
on). The tutorials and the bundled plot scripts (`Plot_*.plt`),
however, use **gnuplot** (5.2 or later), so install it if you plan to
follow the tutorials.

**Pick the single command that matches your environment** (pasting
several of these lines at once will produce errors).

Ubuntu / Debian (including WSL):

```bash
sudo apt install -y gnuplot
```

macOS (Homebrew):

```bash
brew install gnuplot
```

Fedora / RHEL family:

```bash
sudo dnf install -y gnuplot
```

`gnuplot --version` confirms the installation and version.

For 3D visualization and animation (Step 6 of the chichibu tutorial),
we use **ParaView**. You can install it with your package manager
(again, pick the one line for your environment):

Ubuntu / Debian (including WSL):

```bash
sudo apt install -y paraview
```

macOS (Homebrew):

```bash
brew install --cask paraview
```

This works in WSL too: on recent Windows (or older Windows kept up to
date with Windows Update) WSLg is enabled, so the window of the
apt-installed ParaView appears as-is.

If you prefer, you can instead install the binaries from the
[official site](https://www.paraview.org/download/) (Windows / macOS /
Linux). When you compute inside WSL, installing ParaView **on the
Windows side** is convenient: you can open the result files through
the Explorer path `\\wsl$\...` (or place results under `/mnt/c/...`).
On Japanese-language Windows the backslash `\` is displayed and typed
as the yen sign `¥` (it is the same character;
[Using ENCflow on Windows](windows.md)).

**Once you have made it this far, you are all set — head to the
[tutorial](../../tutorials/wave/en/README.md).** The sections from
Sec. 3 on are for when you want to know how the installation works,
or when you need MPI or a different compiler (feel free to skip them).

## 3. How the installation works

### 3.1 What gets created where

- Running `make install` in `src/` builds the executable
  **`encflow`** and copies it to **`bin/`** at the repository root.
  Nothing is written to system directories.
- Running `make` in an example directory (`test/wave` etc.) creates a
  symbolic link to the executable in `bin/` (the test Run scripts
  create it automatically when needed). Execution is always of the
  form `./encflow parameterfile`.
- Running `make install` at the repository root builds, in addition
  to the main program, the pre/post-processing utilities in `utils/`
  (you do not need them at first).

### 3.2 Build configuration in a single make.inc

All build settings -- compiler, optimization, parallel mode -- are
collected in **`make.inc`** at the repository root (switched by
commenting lines in and out). The default is "gfortran, optimized,
serial (OpenMP) version", which you can use as-is. When you edit
`make.inc`, the next make automatically rebuilds everything, so a
manual `make clean` is normally unnecessary (for the exception, see
[Sec. 7](#7-troubleshooting)).

### 3.3 OpenMP parallelism is on from the start

`encflow` has OpenMP thread parallelism enabled by default and uses
all cores of the machine with no configuration. Set an environment
variable only when you want to control the thread count:

```bash
export OMP_NUM_THREADS=4    # example: limit to 4 threads
```

### 3.4 Run your computations anywhere

There is no additional installation step before starting your own
computations. **Just place a symbolic link to `encflow` in `bin/`
(`encflow_mpi` for the MPI version) -- or a copy of it -- in the
directory where you want to run.** That directory may be outside the
repository.

```bash
mkdir ~/mycase && cd ~/mycase
ln -s ~/ENCflow/bin/encflow .     # create a link (recommended)
./encflow param.txt
```

- All input and output are relative to the directory you run in
  (results appear in `result/`). There is no need to modify PATH or
  install anything system-wide. The `make` in the example directories
  merely automates this link creation.
- **Link (recommended)**: after a rebuild (`make install`), the new
  executable is used automatically.
- **Copy**: a copy is better when you want to freeze the executable
  used for a computation at a specific version (freezing
  reproducibility in long-term projects). To keep the whole version,
  with its source and documents, use the way in
  [8.3](#83-keeping-the-current-version-and-cloning-the-new-one).
- For large grids, remove the shell's stack limit first
  (`ulimit -s unlimited`; with the default limit the run may die with
  a silent Segmentation fault —
  [Sec. 7](#7-troubleshooting)).

For how to write parameter files, see the
[tutorial](../../tutorials/wave/en/README.md) and the
[user's guide](users_guide.md).

## 4. Building the MPI hybrid version

To compute across nodes on a workstation or supercomputer, build the
MPI version **`encflow_mpi`**. An MPI library (OpenMPI or MPICH) is
required:

```bash
sudo apt install -y openmpi-bin libopenmpi-dev    # Ubuntu example
```

Build and run:

```bash
cd ENCflow/src
make MODE=mpi install       # -> ../bin/encflow_mpi
cd ../test/wave
./Run_MPI.sh 2              # run with 2 ranks and auto-compare against the verified results
```

To run manually, use `mpirun -np <ranks> ./encflow_mpi param.txt`.
This is **hybrid parallelism** -- OpenMP threads within a node, MPI
across nodes -- so the basic rule is ranks x threads = total cores.

**Open MPI pitfall -- threads squeezed onto one core**:
Open MPI's mpirun pins (binds) each rank to specific cores by
default. If you run as-is, **all the OpenMP threads of each rank land
on a single core**, and although no error appears, the parallelism
has no effect (symptom: CPU usage per rank stays pinned around 100%,
and adding threads does not speed things up). Release the binding
with `--bind-to none`:

```bash
export OMP_NUM_THREADS=6
mpirun -np 4 --bind-to none ./encflow_mpi param.txt
```

The test script (Run_MPI.sh) already has this configured. When tuning
for performance, an explicit placement such as
`--map-by l3cache:pe=$OMP_NUM_THREADS --bind-to core` is also
effective instead of unbinding (advantageous on NUMA systems).
Note that MPICH's mpiexec does not bind by default, so this problem
does not occur there. For job scripts, follow the documentation of
your system.

Notes:

- `encflow` and `encflow_mpi` **can coexist** in `bin/`. When you
  switch back and forth between the serial and MPI versions, only the
  side you switched to is rebuilt (the build system automatically
  detects mixed intermediate files and rebuilds).
- ENCflow is designed so that **the results match bit-for-bit
  regardless of the number of ranks**. `./Run_MPI.sh 4` gives the
  same PASS.
- If you want the MPI version to be the permanent default, you may
  change `MODE = serial` to `MODE = mpi` in `make.inc`.
- The apt-packaged MPICH of Ubuntu 24.04 has a known defect in which
  all processes become rank 0 even with the bundled mpiexec
  (Debian Bug #1066735). On Ubuntu, OpenMPI is the safe choice. An
  incorrect launch is also detected and stopped on the ENCflow side
  ([Sec. 7](#7-troubleshooting)).

## 5. Switching compilers

Just switch the comments in the compiler block of `make.inc`. The
following have been verified (compilers other than gfortran with the
`OPT = fast` flags only; for the default `OPT = strict`, see below the
table):

| Compiler | FC in make.inc | Notes |
|---|---|---|
| GNU gfortran | `gfortran` | Default. Free of charge |
| Intel oneAPI | `ifx` | Free distribution available |
| NVIDIA HPC SDK | `nvfortran` | Free distribution available |
| AMD AOCC | `flang` | Free distribution available |
| LLVM Flang | `flang-22` | Free of charge |
| NEC SDK | `nfort` | For SX-Aurora TSUBASA (vector machine) |

Each block comes with recommended optimization flags and debug flags.
The flag sets of the default `OPT = strict` (optimization that does not
change floating-point values;
[Sec. 6](#6-configuration-reference-makeinc)) have not been checked on
real machines for compilers other than gfortran (each block of
`make.inc` says "未検証", not verified). If the compilation fails,
switch to `OPT = fast`. The references of the regression tests hold
gfortran results, so with other compilers the tests can FAIL on
last-digit differences ([Sec. 7](#7-troubleshooting)).
**Only when you switch the compiler itself while staying in serial
mode**, run `make clean` in `src/` after the switch (all other
switches -- optimization flags, MODE, precision -- are detected
automatically).

## 6. Configuration reference (make.inc)

| Setting | Default | Description |
|---|---|---|
| `MODE` | `serial` | `serial` (OpenMP version encflow) / `mpi` (hybrid version encflow_mpi). Can also be overridden on the command line as `make MODE=mpi` |
| `PREC` | `double` | Real precision. `single` halves the memory (results will not match double) |
| `OPT` | `strict` | Optimization switch. `strict` uses no optimization that changes floating-point values, so the results do not depend on the compiler version or the optimization level (the references of the regression tests hold the results of this build). `fast` (`-Ofast` with gfortran) favours speed, and the last digits of the results change with the compiler version and the CPU (they are not compared with the reference). Can also be overridden on the command line as `make OPT=fast` |
| `FC` / `FC_MPI` | gfortran / mpifort | Compiler proper and MPI wrapper |
| `FFLAGS` | optimized | Switch comments for a debug build (with runtime checks) |

For details of the build system relevant to contributors (the safety
interlocks of mode switching, the correspondence between LTO and the
archiver, etc.), see [developer.md](../developer.md) (in Japanese),
Sec. 1-3.

## 7. Troubleshooting

**`gfortran: command not found`**
The compiler is not installed. Install it with the commands in
[Sec. 1](#1-up-and-running-in-5-minutes).

**`ERROR: ../../bin/encflow not found; run 'make MODE=serial install' in src first`**
The executable has not been built. Run the command shown in the
message in `src/` (for the MPI version, `make MODE=mpi install`).

**`ERROR: the src build does not match the current environment` / `may not have been installed`**
The build state of `src/` disagrees with the mode or environment you
are trying to run. Running the remedy command shown in the message
(`make MODE=... install`) as-is resolves it. This can also appear
after switching modules on a supercomputer (align the module
environment with the one used at build time).

**A large computation stops with nothing but `Segmentation fault`**
The shell's stack size limit is the most likely cause. Fortran
compilers may place work arrays and expression temporaries on the
stack, and with the default limit (8192 KB on WSL and many Linux
systems) a large grid exceeds it during input reading or computation
and the run dies without any message. Running

```bash
ulimit -s unlimited
```

before the computation resolves it. Instead of typing it every time,
**we recommend putting it in `~/.bashrc`** (takes effect in every new
shell from then on):

```bash
echo 'ulimit -s unlimited' >> ~/.bashrc
```

- macOS does not accept unlimited; use `ulimit -s hard` (raise to the
  hard limit) instead.
- If the symptom persists in OpenMP thread-parallel runs, also set
  the per-thread stack limit: `export OMP_STACKSIZE=512m`.
- On supercomputers, batch jobs may not read `~/.bashrc`; put the
  line in the job script.

**The MPI version does not get faster with more threads (CPU usage
stays pinned around 100% per rank)**
Open MPI's default binding is squeezing all threads onto one core.
Add `mpirun --bind-to none`
([Sec. 4](#4-building-the-mpi-hybrid-version)).

**An MPI run stops immediately with a rank-count mismatch**
The combination of mpirun and the MPI library is inconsistent, and
all processes started independently (when launched via the test
scripts, ENCflow detects this automatically and stops). Use the
mpirun of the same implementation as the MPI used for the build. If
the cause is the defect in Ubuntu 24.04's apt-packaged MPICH itself,
switch to OpenMPI ([Sec. 4](#4-building-the-mpi-hybrid-version)).

**Masses of errors after switching compilers**
Switching the compiler itself in serial mode is the one change that
is not detected automatically. Run `make clean` in `src/`, then
`make install`.

**The regression test does not PASS**
The regression test compares the results with the reference (the
verified results) in every printed digit. The reference holds the
results of the default build (`OPT = strict` in `make.inc`) run with
gfortran on x86-64 Linux. Under these conditions the test PASSes
whatever the number of threads or MPI ranks.

With a different compiler (other than gfortran), OS (the math
library) or type of CPU, the last digits can change and the test can
FAIL. If the difference printed before the FAIL is small, such as
`diff 1 quanta` (one unit in the last printed digit), it is a
difference of this kind. For example, on Ubuntu 26.04 (glibc 2.43)
the last bit of the math function `erfc` differs from the environment
in which the reference was made (Ubuntu 24.04, glibc 2.39), so
test/vzcol and test/vzzone FAIL (`diff 1 quanta` in `Log.txt`; in the
CSV files written with 16 digits, differences of relative 1e-13 or less
amount to many quanta; test/wave PASSes). Check with a tolerance in
test/wave of [Sec. 1](#1-up-and-running-in-5-minutes), as follows
(this allows a difference of up to one last digit and leaves out the
Runge column, whose counts move with last-digit differences):

```bash
ULP=1 SKIPCOLS=4 ./Run.sh
```

If this PASSes, the installation is fine. If it still FAILs, check
the build configuration (in particular whether `PREC=single` is set,
and any changes to `make.inc`). If that does not resolve it, please
file an Issue with your environment details (OS, compiler and
version, changes to `make.inc`).

In a build with `OPT = fast` in `make.inc`, the last digits of the
results change with the compiler version and the CPU, so the results
are not compared with the reference (the test prints `SKIP`; the
Check_*.py verifications still run).

## 8. Checking for and installing updates

ENCflow is updated continually on the main branch on GitHub, and at milestones it gets a release with a version
number (such as v3.0.0). The procedure in [chapter 1](#1-up-and-running-in-5-minutes) gives you the version of main
at the time you cloned. Run every command of this chapter at the top of the repository (the `ENCflow/` directory
that the clone created; `pwd` shows where you are).

A ZIP download cannot be updated with git: download the new version and move your own files over (or clone again as
in chapter 1; from then on you can update as in this chapter). The
[Colab notebook](https://colab.research.google.com/github/ENCflow/ENCflow/blob/main/docs/en/colab_quickstart.ipynb)
checks out the latest version each time it is opened.

### 8.1 Checking your version and whether a newer one exists

To show the version you have:

```bash
git log -1 --format='%h %cd' --date=short    # your version (the commit ID and its date, such as ab930b0 2026-12-14)
```

To check whether there is a newer version (your files do not change):

```bash
git fetch                                    # fetch the information on the latest version from GitHub (your files stay as they are)
git status                                   # show how your version differs from the latest one
```

If it says `Your branch is up to date with 'origin/main'.`, you have the latest version. If it says the following,
there are 3 new changes:

```text
Your branch is behind 'origin/main' by 3 commits, and can be fast-forwarded.
```

To see the titles of the new changes:

```bash
git log --oneline -20 HEAD..origin/main      # the titles of the new changes (newest first, up to 20)
```

- The changes of each version are on the [Releases](https://github.com/ENCflow/ENCflow/releases) page on GitHub. The
  release notes keep the changes that alter results (changed defaults and bug fixes) apart from compatibility (the
  names of the parameters and the format of the saved state for restarts). The changes between releases are in the
  list above or in the [list of commits](https://github.com/ENCflow/ENCflow/commits/main) on GitHub (their titles are
  in Japanese).
- To be told about new releases, choose Watch → Custom → Releases on the repository page on GitHub (you need a
  GitHub account).
- When you use ENCflow for research, record the version you computed with (the commit ID and date above). The
  procedure in chapter 1 gives you a version of main, which has no release number. The source of a specific release
  can be downloaded from the Releases page or from [Zenodo](https://doi.org/10.5281/zenodo.22042847) (for how to cite
  it, see the [License section of the README](../../README.md#license) and [CITATION.cff](../../CITATION.cff)).

### 8.2 Before you update

- **Results may change**. Changed defaults and bug fixes can change the results of the same parameter file (the
  release notes list such changes under "Incompatible changes" and "Fixes that change numerical results"). If you
  want to reproduce your current results later, or to continue an analysis in progress with the current version,
  keep the current version as it is before you update
  ([8.3](#83-keeping-the-current-version-and-cloning-the-new-one)).
- **A saved state for restarts may become unreadable**. A version that changes the format of the saved state does
  not read a state saved by an earlier version; it stops and reports that the format versions differ
  ([Suspend and Restart](users_guide/restart.md)). Finish a computation that continues from a saved state before you
  update, or keep the current version and continue it there
  ([8.3](#83-keeping-the-current-version-and-cloning-the-new-one)).
- **Parameter names may change**. If a parameter file still has a name that the new version does not know, the run
  stops while reading it and shows the name, as in `Cannot match namelist object name f_xxx`. The release notes of
  that version list renamed and removed parameters under "Incompatible changes".

### 8.3 Keeping the current version and cloning the new one

If you want to reproduce your current results later, keep the current version before you update: rename its whole
directory, and get the new version again with the procedure in chapter 1. The kept directory holds the source,
executables and documents of that version, and the results you computed inside it, as they are. You can compute with
the old version again without learning the git operations that go back to an old version.

At the top of the repository, the following moves up one directory and renames the current version with its date and
commit ID:

```bash
cd ..                                                                       # move up one directory (where ENCflow/ is)
mv ENCflow ENCflow-$(git -C ENCflow log -1 --format=%cd-%h --date=short)    # rename it with its date and commit ID
ls                                                                          # ENCflow-2026-12-14-ab930b0, for example, is there now
```

Then, in the same place, follow [chapter 1](#1-up-and-running-in-5-minutes) (from `git clone` to the check), which
creates the new version in `ENCflow/`.

The `encflow` links in the examples and test cases of the kept directory still point to the executable inside it,
so running there computes with the old version. A case outside the repository whose `encflow` is a link to
`~/ENCflow/bin/encflow` ([3.4](#34-run-your-computations-anywhere)), on the other hand, now points to the executable
of the new version. For a case that should keep computing with the old version, link it again, in its directory, to
the executable of the kept directory:

```bash
ln -sf ~/ENCflow-2026-12-14-ab930b0/bin/encflow .    # link to the executable of the old version again (use the name you kept)
```

- Do not run `./get.sh update` in the kept directory (it would move to the new version). When you no longer need it,
  just delete the directory.
- The date and commit ID in the name of the kept directory identify its version (the version to record when you use
  it for research; [8.1](#81-checking-your-version-and-whether-a-newer-one-exists)).

### 8.4 Updating

First, move to the new version:

```bash
./get.sh update        # move to the new version (with the program and documents only, also add the directories the new version added)
```

If it prints something like `updated: ab930b0 (2026-12-14) -> 5c1d2e3 (2026-12-20) (12 new changes)`, you are
updated (`You already have the latest version.` means that you already had it). `./get.sh update` runs
`git pull --ff-only` (an update that only moves your version forward to the new one), and if your partial checkout
has only the program and the documents (`./get.sh core`), it also checks out the directories of the program and the
documents that the new version added (it only adds: what you added with `./get.sh add` stays). If it stops with
`get.sh: the update stopped`, nothing has changed: you have edited files yourself, so go to
[8.5](#85-when-you-have-edited-files).

From an old version without `./get.sh update` (there is no `get.sh`, or it prints its list of uses, `usage:`), run
`git pull --ff-only` once, then `./get.sh update`.

Finally, rebuild and check that it works:

```bash
make -C src clean      # delete the intermediate files of the old version in src/ (bin/ and your results are not touched)
make -C src install    # rebuild from the new version -> bin/encflow
cd test/wave           # move to the directory of the first example
./Run.sh               # run it and compare with the verified results (done when it prints === regression test PASS ===)
```

- The intermediate files are deleted first so that everything is built from the new version (the dependencies
  between the files are written into the Makefile by hand, so this keeps parts of the old version out even if one is
  missing there).
- If you also use the MPI version, run `make -C src MODE=mpi install` at the top of the repository too (check it with
  `./Run_MPI.sh 2` in `test/wave`; [chapter 4](#4-building-the-mpi-hybrid-version)).
- If you also use the utilities in `utils/`, run `make install` at the top of the repository
  ([3.1](#31-what-gets-created-where)).
- If the `encflow` in the directory where you compute is a link (as recommended in
  [3.4](#34-run-your-computations-anywhere)), the rebuilt executable is used from then on. A copied executable stays
  at the old version.

### 8.5 When you have edited files

If you have edited files that you checked out (`make.inc`, the parameter files of the tutorials and so on) and the
new version changes the same files, `./get.sh update` prints the following (and then `get.sh: the update
stopped`) and stops without changing anything:

```text
error: Your local changes to the following files would be overwritten by merge:
        make.inc
```

The `modified:` lines of `git status` show the files you have edited. Put your edits aside, update, and bring them
back:

```bash
git stash              # put your edits aside
./get.sh update        # move to the new version
git stash pop          # bring your edits back
```

If `git stash pop` does not print `CONFLICT`, you are updated. Go on to the rebuild in [8.4](#84-updating).

If it prints something like `CONFLICT (content): Merge conflict in make.inc`, the same lines changed on both sides.
That part of the file now holds both, between markers:

```text
<<<<<<< Updated upstream
(the lines of the new version)
=======
(the lines you had edited)
>>>>>>> Stashed changes
```

Open the file, edit it to what you want to keep and delete the marker lines (`<<<<<<<`, `=======`, `>>>>>>>`), then
run the following. After that, go on to the rebuild in 8.4 as above:

```bash
git reset              # clear the conflict state (the contents of the files stay as they are)
git stash drop         # delete what you put aside (your edits are back in the files, so it is not needed)
```

Your own cases do not get in the way of updates when you make them outside the repository or in `work/` (a
directory that git does not track; [3.4](#34-run-your-computations-anywhere)). Git does not track the results in
`result/` either, so they normally do not get in the way.

## Uninstalling

Just delete the repository directory. ENCflow installs nothing on
your system.
