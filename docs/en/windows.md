# Using ENCflow on Windows (for Unix beginners)

> English mirror of docs/windows.md. The Japanese file is the master copy.

ENCflow runs in Unix-like environments. If you have only ever used
Windows, that is fine — we recommend the following route. When you
meet an unfamiliar word, check the
[mini glossary](#appendix-mini-glossary) at the end of this document.

What trips beginners up is not so much the computation itself as **the
"place" where a file is**, and **the "place" where you are right now**.
While you get ENCflow ready to run, this document teaches you, step by
step, how to see and check places (sections 2 to 4).

**Contents**

1. [Try it first with zero installation (5 minutes)](#1-try-it-first-with-zero-installation-5-minutes)
2. [Every file has a place](#2-every-file-has-a-place)
3. [To continue, use WSL (the standard Linux environment on Windows)](#3-to-continue-use-wsl-the-standard-linux-environment-on-windows)
4. [Move around, checking where you are](#4-move-around-checking-where-you-are)
- [These are all the commands you need (cheat sheet)](#these-are-all-the-commands-you-need-cheat-sheet)
- [Exchanging files with the Windows side](#exchanging-files-with-the-windows-side)
- [Viewing and editing files](#viewing-and-editing-files)
5. [Where WSL is not available](#5-where-wsl-is-not-available)
- [Appendix: mini glossary](#appendix-mini-glossary)

## 1. Try it first with zero installation (5 minutes)

A Colab notebook lets you build, run, and visualize ENCflow entirely
in your browser. No administrator rights, no setup. Running it does
require a (free) **Google account** — if you do not have one and do
not wish to create one, skip section 1 and **start with section 2
just below** (skipping section 1 causes no problem for what follows).

**[→ Run ENCflow on Colab](https://colab.research.google.com/github/ENCflow/ENCflow/blob/main/docs/en/colab_quickstart.ipynb)**

The `git clone` and `make` written in the notebook cells are the very
same Unix commands you will use in WSL in section 3. Running them once
here makes everything that follows look familiar.

## 2. Every file has a place

Before you put ENCflow on your own PC, use the Windows screens you know
to see that **every file has a "place"**. If you already make folders
yourself and sort your files into them, you can go on to section 3.

### Files live in folders, not inside apps

On a smartphone, photos seem to be inside the photo app and notes inside
the notes app. A PC is different. The report you wrote with Word is not
inside Word. It is kept as one **file** inside a container called a
**folder**. Word is a tool that opens that file, shows it to you and
changes it. When you close Word, the file stays in the same place.

"Documents", "Downloads" and "Desktop" are folders too.

ENCflow works the same way. It reads its input files from **some place**
and writes its result files to **some place**. If you do not know that
place, you can neither start a computation nor look at its results.

### Look at the place of one of your files

You only look and change nothing, so feel free to try.

1. Press `Windows key + E` to open **Explorer**, the standard Windows
   screen for looking inside folders (the yellow folder icon on the
   taskbar opens it too).
2. Choose "Documents" or "Downloads" in the list on the left, and the
   files in it appear.
3. Choose one file, **right-click → "Properties"**, and read the line
   "**Location**".

"Location" shows something like this (your name on that PC appears
where `taro` is written).

```text
C:\Users\taro\Documents\Hydraulics
```

This writes the folders from the outermost one inwards, separated by
`\`. Read it as: in `C:\` (the device that stores the files), in
`Users`, in `taro`, in `Documents`, the folder `Hydraulics`. A folder
can hold other folders, so the whole has the shape of a branching tree.

```text
C:\                        the device that stores the files (the C drive)
└── Users\                 one folder for each person who uses this PC
    └── taro\              your folder
        ├── Downloads\     "Downloads"
        └── Documents\     "Documents"
            ├── Hydraulics\
            │   └── report.docx
            └── Statistics\
                └── report.docx
```

This tree has two files named `report.docx`. The name is the same, but
**the place is different, so they are different files**. If someone only
says "please fix report.docx", you cannot tell which one. Write it with
its place, `C:\Users\taro\Documents\Hydraulics\report.docx`, and there is
only one. This way of writing is called a **path**. It is the **address**
of a file.

- What Windows calls a **folder** is called a **directory** in Unix,
  which you will use from the next section on. They are the same thing.
  A path is separated by `\` in Windows and by `/` in Unix.
- On a PC that backs up its files with OneDrive, the place of
  "Documents" is something like `C:\Users\taro\OneDrive\Documents`.
  "Location" tells you where a file really is.

> **`\` may appear as `¥`**: on Japanese keyboards and Japanese-language
> Windows, the backslash `\` is displayed and typed as the yen sign `¥`
> (the same character, only drawn differently). If `C:\Users` in this
> guide looks like `C:¥Users` on your screen, it is the same thing, and
> typing it with the `¥` key is fine.

## 3. To continue, use WSL (the standard Linux environment on Windows)

### Install WSL

WSL is an official Microsoft feature that puts Ubuntu (Linux) inside
Windows. Installation is a single command in PowerShell opened **as
administrator**: search for "PowerShell" in the Start menu (or the
taskbar search box), then **right-click "Windows PowerShell" →
"Run as administrator"** (answer "Yes" when asked "Do you want to
allow this app to make changes to your device?"). In the blue window
that opens, type the following and press Enter:

```powershell
wsl --install    # install WSL and Ubuntu
```

After a reboot, open Ubuntu from the Start menu and a black window
appears. This is the **terminal** — instead of clicking with the
mouse, you operate the computer by typing **commands** (instructions)
into this window. First you choose a user name and a password (new ones,
separate from those of Windows). Below, the user name is written as
`taro`.

If you get stuck, see Microsoft's
[WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install).

> **On a school or workplace network**: behind a proxy or content
> filter, `wsl --install` and `sudo apt update` may fail to download
> (timeouts or certificate errors). This is a restriction on the
> network side, not a mistake on your part — ask your network
> administrator. Even if it cannot be resolved right away, you can
> keep going with Colab alone, as described in
> "5. Where WSL is not available" at the end of this document.

### The first command — where am I?

When the terminal has opened, first type this and press Enter.

```bash
pwd
```

It shows something like this.

```text
/home/taro
```

`pwd` is the command that shows **the place where you are**. While the
terminal is open, you are always inside one directory, just as you have
one folder open in Explorer and look inside it. This place is called the
**current directory** (or working directory).

Commands act at the place where you are. A file you fetch arrives there.
A file name you write is looked for there. **The same command gives a
different result, or fails, when you are in a different place.** So,
before you type a command, check where you are.

The `/home/taro` you have just seen is your own directory inside Ubuntu.
It is called your **home directory**, and it is also written `~` (a
tilde) for short. If another place (`/mnt/c/…` or the like) is shown,
type just `cd` and you move to your home directory.

### Install ENCflow — one step at a time, checking the place

These are the same steps as in the [installation guide](install.md).
Whenever you move to another place, always type these three as one set.

| Order | Command | What you do |
|---|---|---|
| 1 | `cd place` | Move |
| 2 | `pwd` | Check **the place**: did you arrive where you wanted? |
| 3 | `ls` | Check **the contents**: what is there? |

From `#` on, the rest of a command line is an explanation. You do not have
to type it. On the lines with `pwd`, `# → …` is the place that should be
shown.

**(1) Install the software you need.** For this one, it does not matter
where you are.

```bash
sudo apt update && sudo apt install -y gfortran make git gnuplot   # install the compiler etc. and the plotting tool
```

When asked for a password, type the one you chose at the start (nothing
appears on the screen while you type, but the input is being received).

**(2) Fetch ENCflow.** `git clone` makes a directory named `ENCflow`
**inside the place where you are** and puts everything in it. So first
check that you are in your home directory.

```bash
cd        # move to your home directory
pwd       # → /home/taro
git clone --filter=blob:none https://github.com/ENCflow/ENCflow.git   # fetch ENCflow
ls        # → ENCflow has appeared
```

As a tree, things now look like this. "← you are here" marks the place
where you are (the tree shows only what you need now).

```text
/home/taro/              ← you are here (your home directory, also written ~)
└── ENCflow/             made by git clone
    ├── docs/            this document and others
    ├── src/             the source code of ENCflow
    ├── test/
    │   └── wave/        the example that verifies the installation
    └── tutorials/
        ├── wave/        tutorial 1
        └── chichibu/    tutorial 2
```

**(3) Build it.** This turns the source code into the executable
`encflow`. You do it in `src` inside `ENCflow`, so move there.

```bash
cd ENCflow/src       # move to src inside ENCflow
pwd                  # → /home/taro/ENCflow/src
ls                   # Makefile and many files whose names end in .f90
make -j4 install     # build (takes 1-2 minutes)
```

**(4) Run an example to verify.** `..` means "one directory further out".
From `src` you go out to `ENCflow`, and then into `wave` inside `test`.

```bash
cd ../test/wave      # go out by one, then into wave inside test
pwd                  # → /home/taro/ENCflow/test/wave
ls                   # you can see Run.sh and param.txt
./Run.sh             # run the example and compare with verified results
```

If it ends with `=== regression test PASS ===`, the installation is
complete. Things now look like this.

```text
/home/taro/
└── ENCflow/
    ├── bin/             made in (3); holds the executable encflow
    ├── src/             where you built it in (3)
    ├── test/
    │   └── wave/        ← you are here (the results are in result/ inside it)
    └── tutorials/
        ├── wave/        tutorial 1, where you go next
        └── chichibu/    tutorial 2
```

- Step (1) also installs **gnuplot**, used for plotting in the
  tutorials. For the other visualization tool, **ParaView** (3D views;
  not needed until Step 6 of the chichibu tutorial), see
  [section 2 of the installation guide](install.md) when you get there.
- Step (2) takes the whole project, with the examples, the test cases
  and their result figures (a download of about 300 MB). On a slow
  connection you can instead check out only the program and the
  documents and add examples and test cases later
  ([Partial checkout (get.sh)](partial_checkout.md)).
- **Keep ENCflow on the Ubuntu side (inside `/home/taro`).** On the
  Windows side, such as the desktop or OneDrive (which Ubuntu sees as
  `/mnt/c/Users/…`), reading and writing files is slower, and inside
  OneDrive all the result files of a computation are synchronized.

## 4. Move around, checking where you are

This is practice. You only walk around and look, so nothing can break.

### See the same place in Explorer and in the terminal

```bash
cd ~/ENCflow/tutorials     # move to tutorials inside ENCflow
pwd                        # → /home/taro/ENCflow/tutorials
ls -F                      # → README.md  bmi/  chichibu/  en/  new_case/  wave/
explorer.exe .             # open the place where you are in Explorer (type the final . too)
```

With `-F`, `ls` puts `/` after the name of a directory, so you can tell
directories from files. The `.` after `explorer.exe` means "the place
where you are".

When Explorer has opened, compare the names in it with what `ls` shows
(the order may differ). **If the same names are there, the two windows
look at the same place.**

![Explorer and the terminal look at the same place](../figs/windows_same_place_en.svg)

| What you want | Explorer | Terminal |
|---|---|---|
| Know where you are | Look at the address bar at the top | `pwd` |
| See what is there | Look at the list in the window | `ls` |
| Go into a folder inside it | Double-click the folder | `cd name` |
| Go out by one folder | The ↑ button | `cd ..` |

In Explorer, when you enter a folder, you see its place and its contents
without doing anything. The terminal shows nothing when you move with
`cd`, so you check it yourself with `pwd` and `ls`. **After `cd`, use
`pwd` for the place and `ls` for the contents.** Make this set of three
a habit, and you avoid the single most common terminal stumble, "the
command fails because I am in the wrong place". When you are lost, open
the place with `explorer.exe .` and check it in the window you know.

> **When the names look different**: with its initial settings, Explorer
> hides the **extension** at the end of a name (the part such as `.txt`
> that tells the kind of file). That is why `param_step1.txt` looks like
> `param_step1`. Tick **"View" → "Show" → "File name extensions"** at the
> top of Explorer (in Windows 11), and you see the same names as with
> `ls`. We recommend doing this early.

### Walk around inside ENCflow

Type these one line at a time and watch how the output of `pwd` changes.

```bash
cd ~/ENCflow            # into ENCflow, wherever you are
pwd                     # → /home/taro/ENCflow
ls                      # docs, src, test, tutorials and so on
cd tutorials/wave       # into wave inside tutorials
pwd                     # → /home/taro/ENCflow/tutorials/wave
ls                      # param_step1.txt and so on
cd ..                   # out by one
pwd                     # → /home/taro/ENCflow/tutorials
cd ../test/wave         # out by one, then into wave inside test
pwd                     # → /home/taro/ENCflow/test/wave
ls                      # Run.sh and param.txt (there is no param_step1.txt)
```

There are **two** directories named `wave`.

```text
/home/taro/
└── ENCflow/
    ├── test/
    │   └── wave/        ← you are here (the example that verifies the installation)
    └── tutorials/
        └── wave/        this one is the tutorial: the same name, different contents
```

It is the same as with `report.docx` in section 2: "I am in `wave`" does
not tell which one. The whole place shown by `pwd` does.

### How to write a place

| You write | Meaning | Example |
|---|---|---|
| from `/` | The place written from the outermost directory inwards (an **absolute path**). It points to the same place wherever you are | `/home/taro/ENCflow/src` |
| from `~` | The place written from your home directory. It points to the same place wherever you are | `~/ENCflow/src` |
| from a name | The place followed **from where you are** (a **relative path**). When you are somewhere else, it points somewhere else | `ENCflow/src` |
| `..` | One directory further out | `cd ..`, `cd ../test/wave` |
| `.` | The place where you are | `explorer.exe .`, `./encflow` |

For example, `./encflow param_step1.txt`, which you type in the tutorial,
means "run the `encflow` **in the place where I am**, and give it the
`param_step1.txt` **in the place where I am**". So it does not work when
you are in a different place. To move, write the place from `~`, as in
`cd ~/ENCflow/tutorials/wave`, and you arrive at the same place from
anywhere.

The place where you are also appears in the **prompt** (the text shown to
the left of where you type). It is the part between `:` and `$`.

```text
taro@name-of-the-PC:~/ENCflow/tutorials/wave$
```

The terminal forgets where you were when you close it. The next time you
open it, first move with `cd` to the place where you want to continue,
and check with `pwd` and `ls` before you start.

### Do not type long names in full

A place written from `~` is long to type. But you do not have to type all
of it. **Type the beginning and press the `Tab` key, and the rest is filled
in** (this is called completion). `Tab` is at the left edge of the keyboard,
to the left of `Q`. Try it in this order.

| You type | The screen shows |
|---|---|
| `cd ~/E`, then `Tab` | `cd ~/ENCflow/` |
| next `tu`, then `Tab` | `cd ~/ENCflow/tutorials/` |
| next `w`, then `Tab` | `cd ~/ENCflow/tutorials/wave/` |
| `Enter` | You move into `wave` (check with `pwd` and `ls`) |

**Only names that are really there are filled in.** So `Tab` does more than
save typing: it also checks the place while you type.

- **When nothing is filled in, or it stops partway**: press `Tab` once or
  twice more, and see whether candidates are listed. For `cd ~/ENCflow/t`
  three are listed: `test/`, `tools/` and `tutorials/`. When you see the
  list, type one or two more letters and press `Tab` again.
- **When still nothing appears**: nothing there begins with that name. Look
  again at what you typed. Capital and small letters are different, so
  `cd ~/e` gives nothing. If the letters are right, check the place with
  `pwd` and `ls`.

**You do not have to type an earlier command again either.** Each time you
press the `↑` key, one earlier command appears (pressing `P` while you hold
the `Ctrl` key does the same, and the `↓` key goes back to the later ones).
It does not run until you press `Enter`, so you can change it first. Use the
`cd` you have just typed again, with only the destination changed.

1. Press `↑` until the line `cd ~/ENCflow/tutorials/wave` appears
2. Delete from the end with the `Backspace` key, back to
   `cd ~/ENCflow/tutorials/`
3. Type `c` and press `Tab`: it becomes `cd ~/ENCflow/tutorials/chichibu/`
4. Move with `Enter`, and check with `pwd` and `ls`

To change the middle of a line, move there with `←` and `→`. When a typing
mistake gives `No such file or directory`, you can also bring the line back
with `↑` and correct only the part that is wrong.

### When you are told it does not exist, check the place

Most of the errors you see when you begin to use ENCflow only mean that
you are in the wrong place.

| Message | Meaning |
|---|---|
| `cd: tutorials/wave: No such file or directory` | There is no `tutorials/wave` inside the place where you are |
| `./encflow: No such file or directory` | There is no `encflow` where you are |
| `cannot open param_step1.txt: no such file` | There is no `param_step1.txt` where you are |
| `make: *** No targets specified and no makefile found.  Stop.` | There is no instruction file for `make` (`Makefile`) where you are |

`No such file or directory` does not mean that the file is nowhere on the
PC. It means that it is not there **as seen from where you are**.

When ENCflow starts, it shows the place where you are in its first line.
This is where ENCflow looks for files.

```text
main: working directory: /home/taro/ENCflow/test/wave
reading list_sysparam in param_step1.txt
ERROR: list_sysparam: cannot open param_step1.txt: no such file
STOP 1
```

In this example you think you are in the `wave` inside `tutorials`, but
you are in the `wave` inside `test`. The name is the same, but there is no
`param_step1.txt` there. Fix it in this order.

1. See where you are with `pwd`
2. If it is the wrong place, move with the place written from `~`, as in
   `cd ~/ENCflow/tutorials/wave`
3. Check with `ls` that the file you want is there
4. Type the same command again

If the place is right and only `encflow` is missing, you have not yet
typed `make`, the command at the start of each tutorial that puts
`encflow` there.

### Keep your own computations in work/

The results of a computation go into `result/` **in the place where you
ran it**. Deciding yourself where to run is the first step to never
losing a result. The inside of ENCflow is divided by purpose.

```text
/home/taro/
└── ENCflow/
    ├── tutorials/       teaching material; practise in here
    ├── examples/        examples; read them as models
    ├── test/            for verifying ENCflow; do not make your own files here
    └── work/            your own computations (not there at first; you make it)
        └── mycase/      one directory for each computation
```

If you make your own files inside `test/` or `tutorials/`, you can no
longer tell them from the files that were there from the start. `work/`
is the place for you: updating ENCflow does not change it. You practise
how to make your first case in
[tutorial 3: new_case](../../tutorials/new_case/en/README.md), after wave
and chichibu.

When you ask an AI agent for a computation, **give the place** too: "make
it in `~/ENCflow/work/mycase`". When it is done, move there with `cd` and
see with your own eyes, with `ls` and in Explorer, what was made
([Using ENCflow with AI agents](ai_guide.md)).

### Questions to check yourself

Think before you open the answer.

**Question 1** You are in `/home/taro/ENCflow/src`. You type
`cd ../tutorials` and then `pwd`. What is shown?

<details>
<summary>Answer</summary>

`/home/taro/ENCflow/tutorials`. With `..` you go out by one to `ENCflow`,
and from there into `tutorials`.

</details>

**Question 2** Right after opening the terminal you typed
`./encflow param_step1.txt` and got `No such file or directory`. Why? What
do you do to make it run?

<details>
<summary>Answer</summary>

Right after the terminal opens, you are in your home directory. Neither
`encflow` nor `param_step1.txt` is there. Move with
`cd ~/ENCflow/tutorials/wave`, check with `pwd` and `ls`, and type it again.

</details>

**Question 3** You ran computations in both `test/wave` and
`tutorials/wave`. Where is `result`?

<details>
<summary>Answer</summary>

There are two: `~/ENCflow/test/wave/result` and
`~/ENCflow/tutorials/wave/result`. The names are the same, but they are
the results of different computations.

</details>

## These are all the commands you need (cheat sheet)

Day-to-day use of ENCflow involves about ten Unix commands. No further
preparation is needed. Always use the first three as one set.

| Command | Meaning | Example |
|---|---|---|
| `cd place` | Move | `cd ~/ENCflow/tutorials/wave` |
| `pwd` | Show where you are | |
| `ls` | List what is where you are | `ls result` (lists the inside of `result`) |
| `cd ..` | Go out by one directory | |
| `cd` | Go back to your home directory | |
| `explorer.exe .` | Open the place where you are in Explorer | |
| `mkdir name` | Make a directory | `mkdir ~/ENCflow/work` |
| `cp from to` | Copy a file | `cp param.txt param2.txt` |
| `cat file` / `less file` | Show a text file (quit less with `q`) | `less result/Log.txt` |
| `make install` | Build (compile) | run in src/ |
| `./Run.sh` | Run a script | in each test/ case |
| `./encflow param.txt` | Run ENCflow directly | |
| `touch result/stop.txt` | End a running computation early, with the distributions of the maxima written | open Ubuntu once more, move to the same place and type it there |
| `Ctrl+C` | Stop a running computation part-way (hold the `Ctrl` key and press `C`) | the same keys as "copy", so do not press them while a computation is running |
| `Tab` key | Fill in the rest of a name you began to type | type `cd ~/E` and press it |
| `↑` key | Bring back an earlier command (`Ctrl+P` does the same) | change it and use it again |

You will use these last two keys all the time
([Do not type long names in full](#do-not-type-long-names-in-full)).

## Exchanging files with the Windows side

A PC with WSL holds two directory trees: the tree of the Windows side,
which you saw in section 2, and the tree of the Ubuntu side, which you saw
in section 3.

```text
C:\                      the Windows side
└── Users\
    └── taro\
        ├── Documents\
        └── Downloads\

/                        the Ubuntu (WSL) side
└── home/
    └── taro/
        └── ENCflow/
```

The files inside WSL appear **as ordinary folders** in **Explorer**.
There are three ways to get there:

- **From the terminal**: move with `cd` to the place you want to see and
  type `explorer.exe .`. It opens exactly the place where you are, so it
  is the surest way.
- **From the left-hand pane**: scroll down the list on the left side
  of Explorer and you will find a **Linux** entry with a penguin icon
  (on recent Windows). From there, click through
  `Ubuntu` → `home` → `your user name` (the name you chose when you
  first started WSL).
- **From the address bar**: click the wide box at the top of Explorer
  that shows the current folder name (the address bar), type
  `\\wsl$`, and press Enter. What you see first is the root of the
  whole Linux system; your own files are likewise under
  `Ubuntu` → `home` → `your user name`.

If you followed the steps above, ENCflow is at
`\\wsl$\Ubuntu\home\taro\ENCflow` (it may also be shown as
`\\wsl.localhost\Ubuntu\…`, which is the same place). You will visit this
place often, so right-click the folder and **pin it to Quick access**.

## Viewing and editing files

Parameter files (`param_step1.txt` etc.) and the results and logs are
plain text files. There is no need to learn a terminal editor (vim
and the like) — move to the place in the terminal, open it with
`explorer.exe .`, and view/edit the files **just like ordinary Windows
files**. Files of the same name exist in other places too, so check the
place in the address bar before you open one.

- Text files (`.txt`) open in Notepad (or similar) with a double
  click. Other extensions (`.plt`, `.hdr`, ...) open via right-click
  → "Open with" → "Notepad".
- Edit in Notepad and **save — the WSL-side computation uses the file
  as-is** (Windows and WSL see the same actual file, so no copying or
  transferring is needed).
- Open the CSV results in Excel and the GeoTIFF outputs in GIS
  software (QGIS etc.) directly.
- When creating a new parameter file, rather than Notepad's "Save
  as", it is safer to **copy first in the terminal** — e.g.
  `cp param_step1.txt param2.txt` — and then open and edit the copy
  (this avoids accidents with the save location and file format). After
  copying, check with `ls` that the copy is there.

For serious use, [VS Code](https://code.visualstudio.com/) with the
"WSL" extension is comfortable (editing, terminal, and file browsing
in one window). The ENCflow documents (the `.md` files) can also be read
in VS Code with their tables, figures and equations
([Reading the documents on your own computer](reading.md)).

**Once you have made it this far, you are all set — head to the
[tutorial](../../tutorials/wave/en/README.md)** (the first tutorial,
wave, teaches how to run the model, how to read the output, and the
structure of parameter files, all hands-on).

## 5. Where WSL is not available

On school PCs and other machines where WSL cannot be enabled, or
where network restrictions block the installation, the Colab route in
section 1 still works in the browser alone. ENCflow is
expected to work in native Windows environments (MSYS2 etc.) as well,
but this has not been verified yet, so WSL is the recommended path.

## Appendix: mini glossary

Minimal explanations of the computer words used in this and later
documents. Words about water and computation (cell, roughness
coefficient and so on) are in the [glossary](glossary.md).

| Term | Meaning |
|---|---|
| File | One unit of data, such as a document, an image, or the input or result of a computation. It is always inside some folder |
| Folder / directory | A container for files. It can hold other folders too. Windows says folder and Unix says directory; they are the same thing |
| Path | The address of a file or directory. Unix separates it with `/` (Windows with `\`). Written from the outermost directory it is an absolute path; written from where you are it is a relative path |
| Current directory | The place where you are in the terminal, also called the working directory. `pwd` shows it |
| Home directory | Your own directory. Abbreviated `~` (its real path is `/home/username`). Type just `cd` to go back to it |
| Extension | The part at the end of a file name that tells its kind, such as `.txt` or `.docx` |
| Link (symbolic link) | A kind of signpost that holds only the place of the real file. It is similar to a shortcut in Windows. `ls -l` shows where it points ([explanation](../../tutorials/new_case/en/README.md#a-link-is-a-signpost-to-the-real-file)) |
| Terminal | The screen (black window) where you operate the computer by typing commands. It is what appears when you open Ubuntu in WSL |
| CUI / GUI | Interacting with the computer by **typed text**, as in the terminal, is called a CUI (character user interface); operating by **mouse clicks**, as in Explorer, is a GUI. In this guide's style, computations are done in the CUI, while viewing/editing files and visualization may be done in the GUI |
| Command | A one-line instruction typed into the terminal, executed with Enter ([cheat sheet](#these-are-all-the-commands-you-need-cheat-sheet)) |
| Prompt | The text shown to the left of the input line in the terminal. It signals "waiting for input" and also shows where you are |
| GitHub | The de-facto standard web service for publishing and sharing source code. ENCflow is developed and published at [github.com/ENCflow/ENCflow](https://github.com/ENCflow/ENCflow) (no account is needed just to browse or download) |
| Repository | The container of a whole project (source code, examples, documentation). `git clone` copies it from GitHub onto your PC, where it is the `ENCflow` directory |
| Build (compile) | Turning source code into an executable. `make install` does it for you |
| Editor | Software for editing text. Notepad and VS Code are editors |

### Programs (apps) used in this project

| Program | Role |
|---|---|
| apt | The mechanism (package manager) that installs and updates software on Ubuntu. `sudo apt install name` installs a program |
| gfortran | A Fortran compiler. It turns the ENCflow source code into the executable |
| git | A version-control tool for source code. In this guide it is used only for `git clone` (fetching the repository) |
| gnuplot | Graph-plotting software, used by the tutorials' plot scripts (`Plot_*.plt`) |
| less | A viewer that shows a text file one screen at a time. Quit with `q` |
| make | A tool that runs build steps automatically — it is what `make install` actually is |
| ParaView | 3D visualization software, used in Step 6 (animation) of the chichibu tutorial |
| QGIS | Free GIS software. It shows the GeoTIFF inputs and outputs directly on a map |
| sudo | A command prefix that runs a command with administrator rights, used when installing software (apt). When asked for a password, type the one you chose at the first WSL startup (**nothing appears on screen while you type, but the input is being received**) |
| VS Code | Microsoft's free editor. With the "WSL" extension, editing, terminal, and file browsing come together in one window |
