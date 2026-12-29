<p align="center">
  <img src="src/kam_map/data/icon.png" width="110" alt="KAM Territory Map icon">
</p>

<h1 align="center">KAM Territory Map</h1>

<p align="center">
  <b>Turn your Excel list of regions and KAMs into colourful territory maps of Budapest and Hungary.</b><br>
  Drag the file in, check the list, save the picture. No other software is needed.
</p>

<p align="center">
  <img src="docs/images/en_result_budapest.png" width="49%" alt="Budapest map made by the app">
  <img src="docs/images/en_result_hungary.png" width="49%" alt="Hungary map made by the app">
</p>

---

## Contents

1. [Download](#download)
2. [Installation](#installation) – [Windows](#windows) · [Mac](#mac)
3. [How to use it](#how-to-use-it)
4. [What your Excel file should look like](#what-your-excel-file-should-look-like)
5. [Questions and problems](#questions-and-problems)
6. [For developers](#for-developers)

---

## Download

Click the button for your computer. The download starts right away.

| Your computer | Download |
|---|---|
| 🪟 **Windows** 10 or 11 | [⬇️ **Download for Windows**](https://github.com/peterpal00/kam-territory-map/releases/latest/download/KAM-Territory-Map-Windows.exe) |
| 🍏 **Mac** with Apple chip (M1, M2, M3, M4 …) | [⬇️ **Download for Mac (Apple Silicon)**](https://github.com/peterpal00/kam-territory-map/releases/latest/download/KAM-Territory-Map-macOS-AppleSilicon.zip) |
| 🍏 **Mac** with Intel processor (older Macs) | [⬇️ **Download for Mac (Intel)**](https://github.com/peterpal00/kam-territory-map/releases/latest/download/KAM-Territory-Map-macOS-Intel.zip) |

<details>
<summary><b>Which Mac do I have?</b> (click here)</summary>

Click the  Apple menu in the top left corner of the screen, then **About This Mac**.

* If you see **Chip** with **Apple M…** → choose **Apple Silicon**.
* If you see **Processor** with **Intel** → choose **Intel**.

<img src="docs/images/install_mac_chip.png" width="600" alt="About This Mac: Chip means Apple Silicon, Processor Intel means Intel">
</details>

> **Updates:** the buttons above always give you the newest version. To update, download again and
> replace the old file. Your settings are kept. The version you have is shown next to the app's name
> and under **Help**.

---

## Installation

The app is free and is not registered with Microsoft or Apple (that costs money every year). So the
first time you open it, Windows or macOS shows a warning. This is normal. You only have to do the steps
below **once**.

### Windows

1. Click **Download for Windows** above.
2. If your browser asks whether to keep the file, choose **Keep** (in Edge: **…** → **Keep** →
   **Show more** → **Keep anyway**).
3. Open your **Downloads** folder and double-click **KAM-Territory-Map-Windows.exe**.
   *Tip: move it to your Desktop first, so you can find it easily next time.*
4. A blue window appears. Click **More info**:

   <img src="docs/images/install_windows_1.png" width="560" alt="Windows protected your PC – click More info">

5. Then click **Run anyway**:

   <img src="docs/images/install_windows_2.png" width="560" alt="Click Run anyway">

6. The app opens. The first start can take **up to 20 seconds**. Later starts are faster.

### Mac

1. Click the right **Download for Mac** button above.
2. Open your **Downloads** folder. Safari unpacks the file by itself; if you see a `.zip` file,
   double-click it. You now have **KAM Territory Map**.
3. Drag **KAM Territory Map** into the **Applications** folder (in the Finder sidebar).
4. Double-click **KAM Territory Map**. A message says it was *not opened*. Click **Done**:

   <img src="docs/images/install_mac_1.png" width="560" alt="KAM Territory Map Not Opened – click Done">

5. Open the  Apple menu → **System Settings** → **Privacy & Security**. Scroll down to **Security**
   and click **Open Anyway**:

   <img src="docs/images/install_mac_2.png" width="560" alt="Privacy & Security – click Open Anyway">

6. Enter your Mac password if asked, and click **Open Anyway** again:

   <img src="docs/images/install_mac_3.png" width="560" alt="Confirm with Open Anyway">

7. The app opens. From now on a double-click is enough. The first start can take **up to 20 seconds**.

> The **Open Anyway** button only appears for about an hour after step 4. If you do not see it, do step 4
> again. Apple's own guide: [Open a Mac app from an unknown developer](https://support.apple.com/guide/mac-help/mh40617/mac).

*The pictures are simplified drawings. Your screen may look a little different, but the button names are the same.*

---

## How to use it

The app guides you through three steps. You can switch between **Magyar** and **English** in the top
right corner at any time; the maps' default texts follow the language too.

<details>
<summary>🇭🇺 <b>Így néz ki magyarul</b> (click here)</summary>

<img src="docs/images/hu_2_check_data.png" width="820" alt="Adatok ellenőrzése">
<img src="docs/images/hu_5_manual_change.png" width="820" alt="Térkép és mentés">
<img src="docs/images/hu_result_hungary.png" width="820" alt="Országos térkép">
</details>

### Step 1 – Choose your Excel file

Drag the file onto the window, or click **Choose a file…**. Files you used before are listed at the bottom.

<img src="docs/images/en_1_choose_file.png" width="820" alt="Step 1: drag the Excel file here">

### Step 2 – Check the data

The app finds the right sheet and the **Small Region** and **KAM** columns by itself (✔ *Found automatically*).
If somebody renamed a column, simply pick the right one from the list. The app remembers your choice.

<img src="docs/images/en_2_check_data.png" width="820" alt="Step 2: check the data">

* **Green box:** how many rows were read and placed on the map.
* **Yellow box:** rows that need your attention. The list on the right tells you **which row** and
  **what is wrong**, for example *“Budapest has no such district”* or *“The KAM cell is empty”*.
  In the **What to do** column you can choose the right area, give the row to a KAM, or skip it.
  For names that look like a typo, the app offers the closest match (*Use: Szegedi*), and
  **Use all suggestions** accepts all of them at once. Your choices are remembered next time.
* **Not in your file / outdated list:** many data sources still use an older list of small regions,
  from before the 2004 and 2007 changes. Then some official areas (for example *Gyulai* or *Érdi*) have no
  row, and the app tells you that your list looks outdated. You choose how the missing areas look:
  * **Official areas: missing ones stay grey** (the default), or
  * **Fill them from their neighbour:** each one gets the KAM of the neighbouring region it shares the
    longest border with, in the same county. If its neighbours belong to different KAMs it is marked with ⚠️.
    On the map these areas get a dotted outline (only on the screen, not on the saved picture).

  You can also pick a neighbour for single areas on the **Not in your file** tab. Even better:
  click **Save an updated list (Excel)**. You get your list with the official names and all missing
  areas added with a suggested KAM, marked in yellow. Check it, and use that file from now on.
  Your choices are remembered.

<img src="docs/images/en_3_grey_areas.png" width="820" alt="Areas that are not in the file">

When you are happy, click **Make the maps**.

### Step 3 – Look at the maps, change them, save them

Switch between **Budapest districts** and **Hungary small regions** at the top.

<img src="docs/images/en_4_map_budapest.png" width="820" alt="Step 3: the Budapest map">

**Change what you see:**

| You want to… | Do this |
|---|---|
| give an area to another KAM | **click the area** on the map and pick a name (or **New person…**) |
| change a KAM's colour | click the **coloured square** next to the name on the right |
| change the name or the text in the legend | click the **name in the legend**, or the **✎** button |
| change the title | type into **Title** (also **Subtitle** and **Text at the bottom**) |
| add your own text | click **Add text**, type it, then **drag it** where you want it. Double-click it to edit or delete it |
| hide area names, rivers or county borders | untick them under **Show on the map** |

**Changes you make by hand are clearly marked.** The app lists every area that now differs from the
Excel file, and outlines it in pink on the screen. The pink outline is **never** on the saved picture.
You can undo one change or all of them.

<img src="docs/images/en_5_manual_change.png" width="820" alt="A manual change is listed and outlined in pink">

The national map shows the small regions, county borders, the Danube, the Tisza and Lake Balaton, with
Budapest enlarged in the corner:

<img src="docs/images/en_6_map_hungary.png" width="820" alt="The national map">

**Save:** choose the format and size under **Save as**, then click **Save map** (or **Save both maps**).

| Format | Best for |
|---|---|
| **PNG** | e-mail, PowerPoint, Word (recommended) |
| **JPG** | when the file must be small |
| **PDF** | printing |
| **SVG** | further editing in a drawing program |

Example with a subtitle and an extra text:

<img src="docs/images/en_result_budapest_texts.png" width="600" alt="Map with subtitle and extra text">

> **Everything is remembered:** language, column names, colours, titles, texts, your answers in step 2
> and the save format are stored on your computer and come back the next time you open the app.

---

## What your Excel file should look like

One row per area, with one column for the area and one for the KAM. Other columns are ignored.
The order of the columns does not matter, and the table does not have to start in the first row.

| Small Region | Product A | TOTAL | KAM |
|---|---|---|---|
| Bacsalmasi | 1 204 | 1 204 | Anna |
| Bajai | 8 911 | 8 911 | Dávid |
| Budapest XI-i | 15 420 | 15 420 | Anna |
| … | … | … | … |

An example file with invented data: [examples/example_territories.xlsx](examples/example_territories.xlsx).

**File types:** `.xlsx`, `.xlsm`, `.xls`, `.ods`, `.csv`.

**Area names can be written in many ways.** All of these work:

| Written as | Understood as |
|---|---|
| `Budapest XI-i`, `XI. kerület`, `Budapest 11`, `Bp. XI.` | Budapest, district XI |
| `Bajai`, `Bajai kistérség`, `Baja`, `BAJAI` | the small region of Baja |
| `Janoshalmi`, `Jánoshalmai` | the small region of Jánoshalma (accents do not matter) |
| `Hegyháti járás`, `Cigándi járás` | today's districts (*járás*): the app switches to the district map by itself |
| `Budapest` | every Budapest district that has no row of its own |

**If something changes later:** if the names lose the `-i` ending, regions are added or removed, columns
are renamed or reordered, the app still works. Anything it cannot place is listed in step 2 with the
row number and the reason, never silently dropped. Total rows such as *Total Result* are recognised and ignored.

---

## Questions and problems

<details>
<summary><b>The app does not open on Mac / says it is damaged</b></summary>

Follow the [Mac installation steps](#mac) again, especially step 5 (**Open Anyway**). On a company Mac,
the IT department may block apps from outside the App Store; ask them to allow it.
</details>

<details>
<summary><b>Windows says the file is dangerous or deletes it</b></summary>

The app is not signed with a paid certificate, so Windows and some virus scanners are cautious. Follow
the [Windows installation steps](#windows). On a company computer, ask the IT department to allow it.
</details>

<details>
<summary><b>An area is grey although it should have a KAM</b></summary>

Grey means no row in your file matched that area and none of its neighbours is in the file either, or you chose
*Leave grey*. Look at the **Not in your file** tab in step 2, or simply click the area on the map.
</details>

<details>
<summary><b>A row was placed on the wrong area</b></summary>

Click the area on the map and give it to the right KAM. If the name in the file is wrong, correct the
Excel file and open it again.
</details>

<details>
<summary><b>I want to start again with the default settings</b></summary>

Close the app and delete the settings file:

* Windows: `%APPDATA%\KAM Territory Map\settings.json`
* Mac: `~/Library/Application Support/KAM Territory Map/settings.json`
</details>

<details>
<summary><b>Is my data sent anywhere?</b></summary>

No. The app works completely offline on your computer. Your Excel file never leaves it.
</details>

<details>
<summary><b>Which map boundaries does the app use?</b></summary>

* **Budapest:** the 23 districts.
* **Hungary:** the statistical small regions (*kistérség*) as they were in 2007–2013 (174 areas outside
  Budapest), or, if your file uses today's names, the districts (*járás*, 174 areas). You can choose
  in step 2 under **Region system**.

The boundaries are built from OpenStreetMap settlement borders, grouped by the Hungarian Central
Statistical Office (KSH) gazetteers. Because every border is drawn from the same lines, county borders
and area borders always line up.
</details>

---

## For developers

<details>
<summary>Build, test and release</summary>

How to develop this project (rules, workflow, tests, releases): see [AGENTS.md](AGENTS.md).

Requirements: [uv](https://docs.astral.sh/uv/) and `make`.

```bash
make install       # create .venv with all dependency groups
make run           # start the app
make test          # unit + integration tests (pytest, pytest-qt; set QT_QPA_PLATFORM=offscreen on servers)
make lint          # ruff
make build         # build the program for THIS operating system into dist/ (PyInstaller)
make screenshots   # regenerate the README screenshots from the real app
make docs-images   # all pictures in docs/images (screenshots, installation drawings, icon)
make geodata       # rebuild src/kam_map/data/geo.json from OpenStreetMap + KSH (needs network)
```

`make build` cannot cross-compile: it makes a Windows `.exe` on Windows and a zipped `.app` on macOS
(Apple Silicon or Intel, matching the machine).

**CI** (`.github/workflows/`):

| Workflow | When | What |
|---|---|---|
| `pr.yml` | every pull request to `main` (must be green to merge) | `ci.yml` + `package.yml`; nothing is published |
| `release.yml` | every merge to `main` (not for documentation-only changes) | `ci.yml` + `package.yml` on the merged code, then publish the release, then check the README download links |
| `ci.yml` | called by both | ruff, unit and integration tests on Linux, Windows and macOS |
| `package.yml` | called by both | build on `windows-latest`, `macos-26` (Apple Silicon), `macos-15-intel`; `--self-test`; end-to-end test |

The **end-to-end test** runs each finished program on a clean runner: the file is marked as downloaded from
the internet (Mark of the Web / Safari quarantine), Gatekeeper must refuse it on macOS (the warning the
installation guide explains), then the program runs with `--e2e examples/example_territories.xlsx <folder>`:
the real window opens, the example is loaded, both maps are saved. `tests/e2e/verify.py` checks the pixel
colour of all 197 areas against `tests/e2e/example_expected.json`, the saved files, and the window
screenshots (kept as a workflow artifact). After publishing, a last job downloads the files through the
README links and checks they are byte for byte the tested ones.

The README links use `releases/latest/download/…`, so they always point to the newest build.

**Layout**

```text
src/kam_map/
  names.py      name normalisation (accents, "-i" endings, Budapest districts)
  matching.py   rows -> areas, issues, scheme detection (kistérség / járás)
  reader.py     xlsx/xlsm/xls/ods/csv reading, header and column detection
  state.py      the whole workflow without GUI code
  render.py     matplotlib maps (same figure on screen and on disk)
  settings.py   JSON settings in the user config folder
  i18n.py       English and Hungarian texts
  ui/           PySide6 window, pages, dialogs
  data/geo.json bundled map data (built by tools/build_geodata.py)
tools/          geodata builder, example file, icon, screenshots, install pictures
tests/unit, tests/integration
packaging/      PyInstaller spec
```

**Data sources and licences**

* Boundaries, rivers, lake: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors,
  [ODbL 1.0](https://opendatacommons.org/licenses/odbl/). The maps carry this attribution.
* Settlement → small region / district: KSH *Helységnévkönyv* 2012 and 2018, joined to OpenStreetMap via
  Wikidata property [P939](https://www.wikidata.org/wiki/Property:P939) (CC0).
* Font: [Montserrat](https://github.com/JulietaUla/Montserrat), SIL Open Font License 1.1
  (`src/kam_map/fonts/OFL.txt`).
</details>

## License

Code: [MIT](LICENSE). Map data: ODbL (see above).
