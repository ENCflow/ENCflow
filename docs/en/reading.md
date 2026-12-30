# Reading the documents on your own computer

> English mirror of docs/reading.md. The Japanese file is the master copy.

The ENCflow documents (files with the extension `.md`) can be read on GitHub, and once downloaded they can also be
read on your own computer without a network connection. This page explains how to prepare for that and how to read
them.

If this page shows marks such as `#` at the start of lines, words wrapped in `**`, or `[text](file name)` as they are,
you are simply not using software that displays the documents formatted. The file is not broken. These four steps
let you read the documents with their headings, tables, figures, equations and footnotes.

1. Install VS Code (a free editor) (chapter 4)
2. Open the ENCflow folder in VS Code (chapter 4)
3. Install the extension "Markdown Footnotes", which displays footnotes (chapter 5)
4. Open a `.md` file, click once in the text, and press Ctrl+Shift+V (Cmd+Shift+V on macOS) (chapter 6)

**Contents**

1. [What a Markdown (.md) file is](#1-what-a-markdown-md-file-is)
2. [Why ENCflow writes its documents in Markdown](#2-why-encflow-writes-its-documents-in-markdown)
3. [Software for the formatted view](#3-software-for-the-formatted-view)
4. [Installing VS Code and opening the ENCflow folder](#4-installing-vs-code-and-opening-the-encflow-folder)
5. [Installing the extension that displays footnotes](#5-installing-the-extension-that-displays-footnotes)
6. [Displaying a document](#6-displaying-a-document)
7. [Settings for easier reading (optional)](#7-settings-for-easier-reading-optional)
8. [Checking the display](#8-checking-the-display)
9. [When things do not display properly](#9-when-things-do-not-display-properly)
10. [Reading with other software](#10-reading-with-other-software)

## 1. What a Markdown (.md) file is

A file with the extension `.md` is a document written in a notation called Markdown. It is a plain text file
(encoded in UTF-8), which you can also open in a text editor such as Notepad. Windows File Explorer may hide file
extensions; the Type column then shows something like "MD File".

Markdown expresses headings, bullet lists and so on with marks like these:

```markdown
# A large heading
## A smaller heading

An ordinary paragraph. **This part is bold**.

- First bullet item
- Second bullet item

A link to the [installation guide](install.md)

![Description of the figure](figs/example.svg)

| Column 1 | Column 2 |
|---|---|
| value | value |
```

In software that displays Markdown formatted, the marks disappear: a line starting with `#` becomes a heading, a
part wrapped in `**` becomes bold, `[text](target)` becomes a link that opens its target, `![description](file)`
becomes the figure in that file, and lines separated by `|` become a table. This page calls this the "formatted
view" (VS Code calls it the "preview"). Markdown was designed to be readable even with its marks[^gruber], but
tables, figures, equations and footnotes are much easier to read in the formatted view.

The ENCflow documents are written in the Markdown notation that GitHub uses (GitHub Flavored Markdown[^gfm]) and use
the following:

- Links between pages: the target is written as the location of the file (`install.md`,
  `../tutorials/wave/README.md` and so on). Appending `#` and a name made from a heading, as in
  `install.md#8-checking-for-and-installing-updates`, makes a link to that heading.
- Figures: SVG, WebP and PNG image files placed near the page, for example in a `figs` folder.
- Equations: written in GitHub's notation for mathematics[^ghmath]. An equation in a sentence is written like
  `` $`h + z`$ ``, and an equation on a line of its own goes in a block that starts with a ```` ```math ```` line.
- Footnotes: `[^name]` in the text points to an entry in the references at the end of the page (chapter 8 has a
  sample).
- Collapsible sections: sections written with `<details>` that open when clicked (such as the contents of the
  user's guide).

On GitHub all of these are displayed formatted. To read them on your own computer, use the software in chapter 3.

## 2. Why ENCflow writes its documents in Markdown

The ENCflow documents are kept as Markdown files in the same repository (the whole project published on GitHub) as
the program that does the computations. The reasons for choosing Markdown, and the drawbacks that come with them,
are as follows.

### 2.1 Advantages

- **Managed and displayed on GitHub as they are**: the same files are version-controlled with git and displayed
  formatted on GitHub's pages. There is no separate step that builds files for display. The difference before and
  after a change can be compared both as raw text and formatted[^ghdiff].
- **Easy for AI to read and write**: the content is just text, so an AI agent can read it directly and rewrite only
  the lines it needs to ([Using ENCflow with AI agents](ai_guide.md)). With little formatting markup, there are fewer
  characters to read and write than with the same content in HTML (the format of web pages): for the ENCflow user
  documents, the HTML body has about 1.3 times as many characters[^ratio]. A Word document (.docx) is XML packed into
  a ZIP file[^ooxml], so its text has to be extracted by a conversion before it can be read.
- **Readable by people even with the marks**: the marks are little more than `#` for headings and `**` for bold, so
  you can follow the content even in Notepad[^gruber]. The documents can be read where no software for the formatted
  view is available.
- **Changes are recorded line by line**: git records when, which lines and why things changed, and older versions
  of the documents can be retrieved.
- **Machine-checkable**: on every change, ENCflow automatically checks the targets of links, links to headings, the
  shape of tables, the notation of equations, mismatches between code and documents, the correspondence between
  the Japanese and English versions and more ([project policy](policy.md), item 13). Because the files are plain
  text, the checking programs are simple to write.
- **The documents at hand describe the program at hand**: the documents and the program are downloaded together, so
  the documents on your computer describe the same version as the program on your computer. GitHub's pages describe
  the latest version, so if you use an earlier version, the documents on your computer fit it better.
- **Not tied to particular software**: the notation has a published specification[^commonmark] and can be read and
  written with free software. Being plain text, it stays readable when the software you use changes. The files are
  small, and searching all the documents for a word is fast.
- **Translations are easy to keep aligned**: the Japanese version (the master copy) and the English version are kept
  as separate files with the same order of headings and paragraphs, and their correspondence is checked by machine
  ([multilingual policy](multilingual.md)).

### 2.2 Drawbacks

- **Some parts are hard to read with the marks**: tables, equations and footnotes are hard to follow as raw text.
  That is why the preparation in chapters 3 to 6 of this page is needed.
- **There are dialects**: many programs have extended the notation on their own, so the interpretation differs
  slightly between programs[^commonmark]. Some programs cannot display the GitHub equations, footnotes and
  collapsible sections that the ENCflow documents use. Even programs that can display them differ slightly in the
  fine appearance of equations (GitHub displays them with a component called MathJax, VS Code with one called KaTeX)
  and in how they make the names used for links to headings. A heading that contains an equation gets different
  names in GitHub and VS Code, so the ENCflow documents do not put equations in headings.
- **No fine control of appearance**: the font size, the size and placement of figures, page breaks and so on are
  decided by the displaying software. There is no mechanism that numbers equations, figures and tables automatically
  and refers to them from the text, nor one that manages references, so numbers are written by hand and references
  are given as footnotes.
- **Tables have restrictions**: cells cannot be merged; a line break in a cell is written `<br>`, and a `|` in a cell
  is written `\|`. Tables with many columns are hard to read as raw text.
- **Bold may not work in Japanese**: when the inner edge of `**` is a bracket or punctuation mark and a letter
  follows on the outer side, the text does not become bold (this comes from the Markdown rules[^gfm]). The ENCflow
  documents write such cases with `<strong>…</strong>`.
- **Mixing in HTML lowers raw readability**: HTML such as `<details>` for collapsible sections and the `<strong>`
  above is hard to read in Notepad.
- **Figures are separate files**: figures are image files outside the page, referred to by their location, so moving
  a file breaks the links. ENCflow checks the targets of links and figures automatically.
- **No fixed way to print or make a PDF**: printing or making a PDF relies on the functions of the displaying
  software, and the result differs between programs.

The ENCflow documents are written for the way GitHub displays them, and on your own computer the software in the
next chapter gives a display close to it.

## 3. Software for the formatted view

We recommend VS Code (Visual Studio Code), a free editor from Microsoft, with one extension added: "Markdown
Footnotes".

- VS Code supports the formatted view of Markdown (the preview) out of the box and displays tables, figures,
  equations and links between pages[^vscode].
- Only footnotes are not displayed by VS Code itself, so the extension (an add-on program that adds features to
  VS Code) Markdown Footnotes adds them[^fnext].
- It runs on Windows, macOS and Linux. It can also open ENCflow placed in WSL (Linux inside Windows) (section 4.4).
- The network is used only for installing; displaying works without a network (except for opening links to external
  sites).

For reading with other software, see chapter 10.

## 4. Installing VS Code and opening the ENCflow folder

### 4.1 Installing VS Code

1. Open https://code.visualstudio.com/, then download and install the version for your OS. On Windows, keep "Add to
   PATH (requires shell restart)" checked on the "Select Additional Tasks" page of the installer (it is used to open
   ENCflow from WSL in section 4.4).
2. VS Code's menus are in English unless a language pack is installed. If a notification at the bottom right offers
   to switch the display language when VS Code starts for the first time, you may accept or ignore it; this page uses
   the English menu names.
3. If you use a VS Code installed earlier, update it to a new version (the gear icon at the bottom left → "Check for
   Updates..."). Older versions do not display the notation ENCflow uses for equations.

### 4.2 Getting ENCflow onto your computer

There are two ways to get ENCflow onto your computer.

- With git: the `git clone` in [section 1.2 of the installation guide](install.md#12-downloading-encflow). Choose
  this if you also want to run computations (updating to a new version is also easy).
- As a ZIP file: on the ENCflow page on GitHub (https://github.com/ENCflow/ENCflow), use the green "Code" button →
  "Download ZIP" to get everything as a single file. Extract the file before using it (on Windows, right-click the
  file → "Extract All..."). Extracting creates the folder `ENCflow-main`. This is enough for reading.

If you took only the program and the documents with a [partial checkout](partial_checkout.md), the figures of the
user's guide (`docs/figs`) and the directories you did not take (examples, test cases and so on) are not on your
computer. Those figures are not displayed, and links to them do nothing when clicked. You can add what you need,
for example with `./get.sh add docs/figs`.

### 4.3 Opening the folder

1. In VS Code, use "File" → "Open Folder..." and select the top folder of ENCflow (the one that contains `README.md`
   and the `docs` folder) (on macOS, "File" → "Open..." also works). The list of files (the Explorer) appears on the
   left.
2. A folder opened for the first time opens in Restricted Mode (a safety state in which programs in the folder are
   not run automatically), with a banner at the top that starts "Restricted Mode is intended for safe code
   browsing. …"[^trust]. Some versions first show a dialog asking "Do you trust the authors of the files in this
   folder?".
3. If you got ENCflow from the official page (https://github.com/ENCflow/ENCflow), trust the folder with "Manage" →
   "Trust" in the banner (in the dialog, choose "Yes, I trust the authors").

You can read in Restricted Mode as well, but the footnote extension of chapter 5 does not work there, so footnotes
show as the text `[^name]`. To trust the folder later, open the same screen from "Manage" in the banner or from the
"Restricted Mode" item at the bottom edge (the status bar).

Open the top folder, not a single file. VS Code does not display figures outside the opened folder (or, when a
single file is opened, outside that file's folder), so figures that point to a higher level, such as `../figs/`,
would not be displayed.

### 4.4 Opening ENCflow inside WSL

If you installed ENCflow in WSL (Ubuntu inside Windows) as in [Using ENCflow on Windows](windows.md), add the
extension "WSL" (publisher Microsoft) to the VS Code installed on Windows, and open ENCflow from the Ubuntu terminal.

```bash
cd ~/ENCflow    # move to the top of the repository
pwd             # -> .../ENCflow
ls              # you can see README.md, docs, tutorials and so on
code .
```

`code .` means "open the current directory in VS Code". The first time, it fetches components used on the WSL side,
so a network connection is needed. The bottom left of the window that opens shows "WSL: Ubuntu".

In a WSL window, extensions are installed on the WSL side too. If you installed Markdown Footnotes in a Windows
window earlier, open its entry in the list of extensions and click "Install in WSL: Ubuntu".

## 5. Installing the extension that displays footnotes

1. Among the icons lined up vertically at the left edge, click "Extensions", the one shaped like squares put
   together (Ctrl+Shift+X, Cmd+Shift+X on macOS).
2. Type `Markdown Footnotes` into the search box at the top ("Search Extensions in Marketplace").
3. Select "Markdown Footnotes" (publisher Matt Bierner) in the list and click "Install".
4. The first time you install an extension from this publisher, you are asked 'Do you trust the publisher "Matt
   Bierner"?'; click "Trust Publisher & Install".

If you install it while the folder is in Restricted Mode (section 4.3), you are told "Enabling this extension requires
a trusted workspace.". If you got ENCflow from the official page, click "Trust Workspace & Install". If you click
"Install" instead, the extension is installed, but footnotes are not displayed until you trust the folder.

## 6. Displaying a document

1. Click a `.md` file (for example `README.md`) in the Explorer on the left; the text with its marks opens.
2. Click once in the text, then press Ctrl+Shift+V (Cmd+Shift+V on macOS). The same tab changes to the formatted
   view. Pressing it again returns to the text with its marks.

In the formatted view, read on as follows.

- Clicking a link opens the target page in the formatted view. To go back to the previous page, choose "Go" →
  "Back" or press the keys (Alt+← on Windows, Ctrl+- on macOS, Ctrl+Alt+- on Linux).
- Clicking a link to a folder (such as `examples/`) selects that folder in the Explorer on the left. Open the
  `README.md` inside it.
- Links to external sites open only when you are connected to a network. When asked "Do you want … to open the
  external website?", click "Open".
- To search all the documents for a word, open the search box with Ctrl+Shift+F (Cmd+Shift+F on macOS). To open a
  file by name, press Ctrl+P (Cmd+P on macOS) and type part of the name.
- Double-clicking in the formatted view opens the text with its marks at that place in another tab. To return to the
  formatted view, select the original tab.

The files to start reading from are these. The English versions are in folders named `en`, such as `docs/en/`.

- [README.md](../../README.md) (the Japanese master copy is [README.ja.md](../../README.ja.md)): an introduction to
  ENCflow and a route for learning it
- [docs/en/tutorial.md](tutorial.md): the entrance to the tutorials
- [docs/en/users_guide.md](users_guide.md): the contents of the user's guide

## 7. Settings for easier reading (optional)

### 7.1 Always opening Markdown files in the formatted view

In the Explorer on the left, right-click a `.md` file → "Open With..." → "Configure default editor for '*.md'..." →
choose "Markdown Preview". From then on, clicking a `.md` file opens it in the formatted view from the start. To see
the text with its marks, switch with Ctrl+Shift+V. To undo this, choose "Text Editor" by the same steps.

To write it in the settings file (settings.json), use the following[^vscode].

```json
"workbench.editorAssociations": {
    "*.md": "vscode.markdown.preview.editor"
}
```

### 7.2 Making the text larger

Open the settings screen with the gear icon at the bottom left → "Settings" (Ctrl+, or Cmd+, on macOS), type
`markdown.preview.fontSize` into the box at the top, and increase the number (14 by default).

### 7.3 Making it look like GitHub

Installing the extension "Markdown Preview Github Styling" (publisher Matt Bierner) by the same steps as in chapter 5
makes the formatted view look closer to GitHub's pages.

## 8. Checking the display

If the samples in this chapter look as described, you are ready.

**Table** (becomes a table with 3 columns):

| Quantity | Symbol | Unit |
|---|---|---|
| Water depth | h | m |
| Velocity | u | m/s |

**Equations** (the equation in a sentence and the one on its own line take the form of mathematics): the water
level is $`H = h + z_b`$.

```math
\frac{\partial h}{\partial t} + \frac{\partial (uh)}{\partial x} + \frac{\partial (vh)}{\partial y} = 0
```

**Footnote** (a small number appears at the end of the sentence; clicking it moves to the references at the end of
the page): footnotes follow GitHub's notation[^ghfn].

**Figures** (two figures appear, an SVG and a WebP):

![Distance a wave marker travels in one step and the Courant number](../figs/courant_distance_en.svg)

![The shape of the cells and the neighbours that exchange water](../figs/connectivity_meshes_en.webp)

**Link** (clicking it moves to the heading of chapter 8 of the installation guide):
[chapter 8 of the installation guide](install.md#8-checking-for-and-installing-updates)

**Collapsible section** (opens when clicked):

<details>
<summary>Click here to open</summary>

The text written inside is displayed.

</details>

## 9. When things do not display properly

| What you see | Cause | Fix |
|---|---|---|
| The marks `#` and `**` as they are | Not switched to the formatted view | Click in the text, then press Ctrl+Shift+V (chapter 6) |
| Pressing Ctrl+Shift+V changes nothing | The list on the left or similar is selected, and the keys do not reach the text | Click once in the text, then press it |
| Equations stay as `` $`…`$ `` or ```` ```math ```` | VS Code is old, or the display of equations is turned off | Update VS Code (section 4.1). Check `markdown.math.enabled` in the settings |
| A mark like ‘ appears on both sides of equations | Displayed with Markdown Preview Enhanced | Add the setting in chapter 10 |
| `[^…]` stays as text | The footnote extension is not installed, or Restricted Mode | Install the extension (chapter 5). Trust the folder (section 4.3) |
| Figures do not appear | The figure files are not on your computer (partial checkout), or the figure is outside the opened folder | Add them, for example with `./get.sh add docs/figs`. Open the top folder (section 4.3) |
| Clicking a link does nothing | The target is a folder (it gets selected in the list on the left), or the target file is not on your computer | For a folder, open the `README.md` inside. For a partial checkout, add it |
| "Back" does not return to the previous page | The view was opened with "Open Preview" in the right-click menu or with the "Open Preview to the Side" button at the top right (clicking a link replaces its content) | Reopen it by pressing Ctrl+Shift+V in the text |
| Garbled characters | Read with an encoding other than UTF-8 | Click the encoding at the bottom right (such as "UTF-8") and choose "Reopen with Encoding" → "UTF-8" |

## 10. Reading with other software

- **GitHub's pages**: when you are connected to a network, https://github.com/ENCflow/ENCflow displays everything
  formatted. The ENCflow documents are written for the way GitHub displays them. GitHub shows the latest version,
  which may differ from the one on your computer (section 2.1).
- **Markdown Preview Enhanced** (a VS Code extension, publisher Yiyi Wang): it also displays footnotes and equations.
  As installed, however, it puts a mark like ‘ on both sides of equations in sentences, so add the following line to
  the settings file opened with "Preferences: Open User Settings (JSON)" in the Command Palette (Ctrl+Shift+P,
  Cmd+Shift+P on macOS).

  ```json
  "markdown-preview-enhanced.mathInlineDelimiters": [["$`", "`$"], ["$", "$"], ["\\(", "\\)"]]
  ```

- **Other software**: many programs can display Markdown, but some do not support GitHub's notation for equations and
  footnotes. Check that the samples in chapter 8 look right before relying on one.

## References

[^gruber]: Gruber, J.: [Markdown: Syntax](https://daringfireball.net/projects/markdown/syntax#philosophy), *Daring Fireball*. The design philosophy of Markdown (the Philosophy section): readability of the document as plain text comes above everything else.
[^gfm]: GitHub: [GitHub Flavored Markdown Spec](https://github.github.com/gfm/). The specification of GitHub's Markdown. The rule for bold when the inner edge is punctuation or a bracket is in section 6.4.
[^ghmath]: GitHub Docs: [Writing mathematical expressions](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/writing-mathematical-expressions). GitHub's notation for equations (`` $`…`$ `` and ```` ```math ````) and their display with MathJax.
[^ghdiff]: GitHub Docs: [Working with non-code files](https://docs.github.com/en/repositories/working-with-files/using-files/working-with-non-code-files#rendering-differences-in-prose-documents), the section Rendering differences in prose documents. Comparing before and after a change both as raw text and formatted.
[^ratio]: Trial calculation. The user-facing Markdown files (excluding the development records and the handoff records) were converted to HTML bodies with markdown-it (a component that turns Markdown into HTML by the CommonMark rules) and its footnote plugin, and the numbers of characters were compared: about 1.3 times overall, and 1.05 to 3.8 times per page (median 1.3). The decorations that GitHub adds to a page, such as the marks at headings, are not included, so the difference from actual web pages is larger.
[^ooxml]: Ecma International: [ECMA-376 Office Open XML File Formats](https://ecma-international.org/publications-and-standards/standards/ecma-376/). The format of Word's .docx and others. Part 2 (Open Packaging Conventions) defines how XML parts are packed into a ZIP file.
[^commonmark]: MacFarlane, J.: [CommonMark Spec](https://spec.commonmark.org/). The common specification of Markdown. Sections 1.1–1.2 describe how many implementations added their own notations for footnotes, tables and so on, and how interpretation came to differ between implementations.
[^vscode]: Microsoft: [Markdown and Visual Studio Code](https://code.visualstudio.com/docs/languages/markdown). The formatted view (preview) and switching to it, equations displayed with KaTeX, and the setting `workbench.editorAssociations` that opens files in the formatted view from the start.
[^fnext]: Bierner, M.: [Markdown Footnotes](https://marketplace.visualstudio.com/items?itemName=bierner.markdown-footnotes), *Visual Studio Marketplace*. An extension that adds the footnote notation (`[^name]`) to VS Code's formatted view.
[^trust]: Microsoft: [Workspace Trust](https://code.visualstudio.com/docs/editing/workspaces/workspace-trust). Restricted Mode and how to trust a folder. Extensions that do not declare support for Restricted Mode do not work in it.
[^ghfn]: GitHub Docs: [Basic writing and formatting syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax#footnotes), the Footnotes section. How to write footnotes.
