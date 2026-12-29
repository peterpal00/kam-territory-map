"""English and Hungarian texts. ``tr(key, lang, **values)``."""

from __future__ import annotations

LANGUAGES = ("hu", "en")

TEXTS: dict[str, tuple[str, str]] = {
    # key: (English, Hungarian)
    "app.name": ("KAM Territory Map", "KAM Területtérkép"),
    "app.version": ("Version {version}", "Verzió: {version}"),
    "btn.help": ("Help", "Súgó"),
    "btn.ok": ("OK", "OK"),
    "btn.cancel": ("Cancel", "Mégse"),
    "btn.back": ("Back", "Vissza"),
    "btn.back_check": ("Back to checking", "Vissza az ellenőrzéshez"),
    "step.file": ("Choose file", "Fájl kiválasztása"),
    "step.check": ("Check data", "Adatok ellenőrzése"),
    "step.map": ("Map & save", "Térkép és mentés"),
    # step 1
    "file.drop": ("Drag your Excel file here", "Húzza ide az Excel-fájlt"),
    "file.or": ("or", "vagy"),
    "file.choose": ("Choose a file…", "Fájl kiválasztása…"),
    "file.types": ("Works with .xlsx, .xls, .xlsm, .ods and .csv files",
                   "Az .xlsx, .xls, .xlsm, .ods és .csv fájlokkal működik"),
    "file.filter": ("Spreadsheets", "Táblázatok"),
    "file.recent": ("Recent files:", "Legutóbbi fájlok:"),
    "file.default_name.budapest": ("Budapest - KAM territories", "Budapest - KAM-területek"),
    "file.default_name.hungary": ("Hungary - KAM territories", "Magyarország - KAM-területek"),
    "error.not_found": ("The file could not be found: {detail}", "A fájl nem található: {detail}"),
    "error.unsupported": ("This file type ({detail}) cannot be opened. Please save it as an Excel "
                          "file (.xlsx) and try again.",
                          "Ez a fájltípus ({detail}) nem nyitható meg. Mentse el Excel-fájlként (.xlsx), "
                          "és próbálja újra."),
    "error.locked": ("The file is locked. Close it in Excel and try again.",
                     "A fájl zárolva van. Zárja be az Excelben, és próbálja újra."),
    "error.broken": ("The file could not be read. It may be damaged or password protected. "
                     "Open it in Excel, save it again as .xlsx and try again.\n\nDetails: {detail}",
                     "A fájl nem olvasható. Lehet, hogy sérült vagy jelszóval védett. Nyissa meg Excelben, "
                     "mentse újra .xlsx formátumban, és próbálja újra.\n\nRészletek: {detail}"),
    "error.empty": ("The file has no table with at least two columns.",
                    "A fájlban nincs legalább kétoszlopos táblázat."),
    # step 2
    "check.sheet": ("Sheet", "Munkalap"),
    "check.region_col": ("Which column has the region names?", "Melyik oszlopban vannak a területek?"),
    "check.kam_col": ("Which column has the KAM names?", "Melyik oszlopban vannak a KAM-ok?"),
    "check.choose_col": ("— choose a column —", "— válasszon oszlopot —"),
    "check.hint.auto": ("Found automatically", "Automatikusan megtalálva"),
    "check.hint.manual": ("Chosen by you (remembered next time)", "Ön választotta (legközelebb is ez lesz)"),
    "check.hint.missing": ("Please choose the column", "Kérem, válassza ki az oszlopot"),
    "check.scheme": ("Region system", "Területi beosztás"),
    "check.scheme.auto": ("Auto: {name}", "Auto: {name}"),
    "check.need_columns": ("Choose the two columns above to continue.",
                           "A folytatáshoz válassza ki a fenti két oszlopot."),
    "check.summary.ok": ("{total} rows read  ·  {placed} placed on the map",
                         "{total} sor beolvasva  ·  {placed} felkerült a térképre"),
    "check.summary.warn": ("{n} rows need your attention (see the list)",
                           "{n} sor ellenőrzést igényel (lásd a listát)"),
    "check.list.outdated.title": ("Your list of small regions looks outdated",
                                  "Elavultnak tűnik a kistérséglistája"),
    "check.list.outdated.text": ("Your file has {in_file} of the {total} official small regions; {missing} are "
                                 "missing. It is probably an older list, from before the 2004 and 2007 changes. "
                                 "How should the missing areas look?",
                                 "A fájlban a {total} hivatalos kistérségből {in_file} szerepel, {missing} hiányzik. "
                                 "Valószínűleg egy régebbi, a 2004-es és 2007-es változások előtti lista. "
                                 "Hogyan jelenjenek meg a hiányzó területek?"),
    "check.list.missing.title": ("Some areas are not in your file", "Néhány terület nincs a fájlban"),
    "check.list.missing.text": ("{missing} of the {total} official areas have no row in your file. "
                                "How should they look?",
                                "A {total} hivatalos területből {missing} nem szerepel a fájlban. "
                                "Hogyan jelenjenek meg?"),
    "check.mode.official": ("Official areas: missing ones stay grey", "Hivatalos területek: a hiányzók szürkék"),
    "check.mode.neighbour": ("Fill them from their neighbour (custom)", "Kapják a szomszédjuk KAM-ját (egyedi)"),
    "check.update_list": ("Save an updated list (Excel)…", "Frissített lista mentése (Excel)…"),
    "check.update_list.hint": ("The updated list has all official areas: your rows with the official names, "
                               "and the {n} missing ones added with a suggested KAM (marked). Check it and use "
                               "it next time.",
                               "A frissített listában minden hivatalos terület benne van: az Ön sorai a hivatalos "
                               "nevekkel, és a {n} hiányzó egy javasolt KAM-mal (megjelölve). Nézze át, és "
                               "legközelebb ezt használja."),
    "check.summary.unsure": ("Please check the {n} marked with ⚠️.", "Kérem, nézze meg a ⚠️-tel jelölt {n} területet."),
    "check.tab.problems": ("Rows to check ({n})", "Ellenőrizendő sorok ({n})"),
    "check.tab.grey": ("Not in your file ({n})", "Nincs a fájlban ({n})"),
    "check.tab.preview": ("Your file", "Az Ön fájlja"),
    "check.problems.help": ("These rows could not be placed on the map. Pick the right area from the list, "
                            "or leave it as “Skip”. Your choices are remembered next time.",
                            "Ezeket a sorokat nem sikerült a térképre tenni. Válassza ki a helyes területet "
                            "a listából, vagy hagyja „Kihagyás” állapotban. A választását a program megjegyzi."),
    "check.grey.help.official": ("Your file has no row for these areas, so they stay grey (official areas). "
                                 "You can give one the KAM of a neighbour here, or choose “Fill them from their "
                                 "neighbour” on the left for all of them.",
                                 "Ezekhez a területekhez nincs sor a fájlban, ezért szürkék maradnak (hivatalos "
                                 "területek). Itt egyenként megadhatja egy szomszéd KAM-ját, vagy bal oldalt "
                                 "mindegyikre választhatja a „Kapják a szomszédjuk KAM-ját” lehetőséget."),
    "check.grey.help.neighbour": ("Your file has no row for these areas. Each one was given the KAM of the "
                        "neighbouring "
                        "region it shares the longest border with (in the same county). You can choose another "
                        "neighbour or leave it grey. Your choice is remembered.",
                        "Ezekhez a területekhez nincs sor a fájlban. Mindegyik annak a szomszédos területnek a "
                        "KAM-ját kapta, amelyikkel a leghosszabb közös határa van (ugyanabban a megyében). "
                        "Választhat másik szomszédot, vagy hagyhatja szürkén. A választását a program megjegyzi."),
    "check.preview.help": ("📍 = region column, 👤 = KAM column", "📍 = terület oszlop, 👤 = KAM oszlop"),
    "check.col.row": ("Row", "Sor"),
    "check.col.value": ("In your file", "A fájlban"),
    "check.col.kam": ("KAM", "KAM"),
    "check.col.problem": ("What is wrong", "Mi a gond"),
    "check.col.action": ("What to do", "Mi legyen vele"),
    "check.grey.area": ("Area", "Terület"),
    "check.grey.county": ("County", "Megye"),
    "check.grey.action": ("What to do", "Mi legyen vele"),
    "check.grey.leave": ("Leave grey", "Maradjon szürke"),
    "check.grey.auto": ("Auto: like {name} ({kam})", "Auto: mint {name} ({kam})"),
    "check.grey.official": ("Grey (not in the file)", "Szürke (nincs a fájlban)"),
    "check.grey.unsure_tip": ("Its neighbours have different KAMs. Please check that this one is right.",
                              "A szomszédainak más-más KAM-ja van. Kérem, ellenőrizze, hogy ez jó-e."),
    "check.grey.follow": ("Same KAM as {name} ({kam})", "Ugyanaz, mint {name} ({kam})"),
    "check.act.skip": ("Skip this row", "Sor kihagyása"),
    "check.act.ignored": ("Ignored", "Figyelmen kívül hagyva"),
    "check.act.suggest": ("Use: {name}", "Legyen: {name}"),
    "check.act.pick": ("Choose another area…", "Másik terület választása…"),
    "check.act.give": ("Give it to {kam}", "Kapja: {kam}"),
    "check.act.keep": ("Keep {kam} (first row)", "Maradjon {kam} (első sor)"),
    "check.act.use": ("Use {kam} instead", "Legyen inkább {kam}"),
    "check.accept_all": ("Use all suggestions", "Minden javaslat elfogadása"),
    "check.next": ("Make the maps", "Térképek készítése"),
    "issue.unknown_region": ("Name not recognised", "Ismeretlen név"),
    "issue.similar": ("Name not recognised, but a similar one exists",
                      "Ismeretlen név, de van hasonló"),
    "issue.no_such_district": ("Budapest has no such district", "Budapestnek nincs ilyen kerülete"),
    "issue.empty_kam": ("The KAM cell is empty", "Üres a KAM cella"),
    "issue.empty_region": ("The region cell is empty", "Üres a terület cella"),
    "issue.conflict": ("Listed twice with different KAMs (first: {kam})",
                       "Kétszer szerepel, más-más KAM-mal (első: {kam})"),
    "issue.summary_row": ("Looks like a total row", "Összesítő sornak tűnik"),
    # step 3
    "map.tab.budapest": ("Budapest districts", "Budapesti kerületek"),
    "map.tab.hungary": ("Hungary small regions", "Országos kistérségek"),
    "map.tip": ("Dotted outline: not in the file, filled from a neighbour. "
                "Click an area to change its KAM. Click a name in the legend to change its colour or text. "
                "Drag your own texts to move them, double-click to edit them.",
                "Pontozott keret: nincs a fájlban, a szomszédja alapján kitöltve. "
                "Kattintson egy területre a KAM megváltoztatásához. A jelmagyarázatban egy névre kattintva "
                "módosíthatja a színt és a szöveget. A saját szövegeket húzással mozgathatja, dupla "
                "kattintással szerkesztheti."),
    "map.title.budapest": ("Budapest – KAM territories", "Budapest – KAM-területek"),
    "map.title.hungary": ("Hungary – KAM territories", "Magyarország – KAM-területek"),
    "map.no_kam": ("No KAM (grey)", "Nincs KAM (szürke)"),
    "map.hover.changed": ("changed by hand", "kézzel módosítva"),
    "map.hover.filled": ("not in the file: same KAM as its neighbour", "nincs a fájlban: a szomszéd KAM-ja"),
    "map.hover.click": ("click to change", "kattintson a módosításhoz"),
    "map.menu.excel": ("In the Excel: {kam}", "Az Excelben: {kam}"),
    "map.menu.new_person": ("New person…", "Új személy…"),
    "map.menu.undo": ("Back to the Excel value", "Vissza az Excel szerinti értékre"),
    "map.new_person.ask": ("Name of the new KAM:", "Az új KAM neve:"),
    "map.changes.title": ("Changed by hand, so different from the Excel file: {n}. The pink "
                          "outline is only shown here, not on the saved picture.",
                          "{n} terület eltér az Excel-fájltól, mert kézzel módosította. A rózsaszín keret "
                          "csak itt látszik, a mentett képen nem."),
    "map.changes.undo_one": ("Undo selected", "Kijelölt visszavonása"),
    "map.changes.undo_all": ("Undo all changes", "Minden módosítás visszavonása"),
    "map.side.texts": ("Texts on the map", "Szövegek a térképen"),
    "map.side.title": ("Title", "Cím"),
    "map.side.subtitle": ("Subtitle", "Alcím"),
    "map.side.footer": ("Text at the bottom", "Szöveg alul"),
    "map.side.subtitle_ph": ("(optional)", "(nem kötelező)"),
    "map.side.footer_ph": ("(optional)", "(nem kötelező)"),
    "map.side.add_text": ("Add text", "Szöveg hozzáadása"),
    "map.side.texts_hint": ("Drag a text on the map to move it. Double-click it to edit or delete it.",
                            "A szöveget a térképen húzással mozgathatja, dupla kattintással szerkesztheti "
                            "vagy törölheti."),
    "map.side.people": ("People and colours", "Személyek és színek"),
    "map.side.people_hint": ("Click a colour to change it. The number is how many areas they have.",
                             "Kattintson a színre a módosításhoz. A szám a területeik darabszáma."),
    "map.side.change_color": ("Change colour", "Szín módosítása"),
    "map.side.edit_person": ("Name and legend text", "Név és jelmagyarázat szövege"),
    "map.side.show": ("Show on the map", "Megjelenítés"),
    "map.side.labels": ("Area names", "Területnevek"),
    "map.side.water": ("Rivers and Lake Balaton", "Folyók és a Balaton"),
    "map.side.counties": ("County borders", "Megyehatárok"),
    "map.side.save_as": ("Save as", "Mentés formátuma"),
    "map.side.save": ("Save map", "Térkép mentése"),
    "map.side.save_both": ("Save both maps", "Mindkét térkép mentése"),
    "format.png": ("PNG – e-mail, PowerPoint", "PNG – e-mail, PowerPoint"),
    "format.jpg": ("JPG – smaller file", "JPG – kisebb fájl"),
    "format.pdf": ("PDF – for printing", "PDF – nyomtatáshoz"),
    "format.svg": ("SVG – for editing", "SVG – szerkesztéshez"),
    "size.1": ("Normal (1536 × 1024)", "Normál (1536 × 1024)"),
    "size.2": ("Large (3072 × 2048)", "Nagy (3072 × 2048)"),
    "size.3": ("Print (4608 × 3072)", "Nyomtatás (4608 × 3072)"),
    "saved.title": ("Saved", "Mentve"),
    "updated.sheet": ("Small regions", "Kistérségek"),
    "updated.note": ("Note", "Megjegyzés"),
    "updated.added": ("Added: not in your old list. Please check the KAM.",
                      "Hozzáadva: nem volt a régi listában. Kérem, ellenőrizze a KAM-ot."),
    "updated.suffix": ("updated", "frissített"),
    "updated.saved": ("The updated list was saved. The added rows are marked in yellow.",
                      "A frissített lista elkészült. A hozzáadott sorok sárgával jelölve."),
    "updated.open_now": ("Open it now", "Megnyitás most"),
    "saved.text": ("The map was saved:", "A térkép elkészült:"),
    "saved.open": ("Open it", "Megnyitás"),
    "saved.folder": ("Show folder", "Mappa megnyitása"),
    # legend
    "legend.regions": ("{n} small regions", "{n} kistérség"),
    "legend.districts": ("{n} Budapest districts", "{n} budapesti kerület"),
    "legend.none": ("—", "—"),
    "legend.no_kam": ("No KAM in the file", "Nincs KAM a fájlban"),
    # dialogs
    "dlg.color": ("Choose a colour", "Szín kiválasztása"),
    "dlg.text.title_new": ("Add text", "Szöveg hozzáadása"),
    "dlg.text.title_edit": ("Edit text", "Szöveg szerkesztése"),
    "dlg.text.placeholder": ("Type the text here", "Írja ide a szöveget"),
    "dlg.text.text": ("Text", "Szöveg"),
    "dlg.text.size": ("Size", "Méret"),
    "dlg.text.color": ("Colour", "Szín"),
    "dlg.text.bold": ("Bold", "Félkövér"),
    "dlg.text.delete": ("Delete this text", "Szöveg törlése"),
    "dlg.text.drag_hint": ("Tip: drag the text on the map to move it.",
                           "Tipp: a szöveget a térképen húzással mozgathatja."),
    "dlg.person.title": ("{name}", "{name}"),
    "dlg.person.color": ("Colour", "Szín"),
    "dlg.person.click_color": ("Click to change", "Kattintson a módosításhoz"),
    "dlg.person.name": ("Name in the legend", "Név a jelmagyarázatban"),
    "dlg.person.text": ("Text under the name", "Szöveg a név alatt"),
    "dlg.person.hint": ("Leave the text empty to list the areas automatically.",
                        "Ha üresen hagyja, a program automatikusan felsorolja a területeket."),
    "dlg.pick.title": ("Choose an area", "Terület kiválasztása"),
    "dlg.pick.text": ("Which area is “{value}”?", "Melyik terület ez: „{value}”?"),
    "dlg.pick.search": ("Type to search…", "Kezdjen el gépelni a kereséshez…"),
    "help.title": ("How to use", "Használati útmutató"),
    "help.body": (
        "<ol>"
        "<li><b>Choose your Excel file.</b> Drag it onto the window, or click <i>Choose a file</i>.</li>"
        "<li><b>Check the data.</b> The app finds the region and KAM columns by itself. If a column was "
        "renamed, choose it from the list. Rows the app could not place are listed with the reason.</li>"
        "<li><b>Look at the maps.</b> Switch between <i>Budapest</i> and <i>Hungary</i>. Click an area to "
        "give it to someone else. Click a name in the legend to change its colour.</li>"
        "<li><b>Save.</b> Choose the format (PNG is best for e-mail and PowerPoint) and click "
        "<i>Save map</i>.</li></ol>"
        "<p>Your settings (colours, column names, texts) are remembered for next time.</p>"
        "<p>More help: <a href='https://github.com/peterpal00/kam-territory-map#readme'>"
        "github.com/peterpal00/kam-territory-map</a></p>",
        "<ol>"
        "<li><b>Válassza ki az Excel-fájlt.</b> Húzza az ablakra, vagy kattintson a <i>Fájl "
        "kiválasztása</i> gombra.</li>"
        "<li><b>Ellenőrizze az adatokat.</b> A program magától megtalálja a terület és a KAM oszlopot. Ha "
        "egy oszlopot átneveztek, válassza ki a listából. A program felsorolja, mely sorokat nem tudta a "
        "térképre tenni, és miért.</li>"
        "<li><b>Nézze meg a térképeket.</b> Váltson a <i>Budapest</i> és az <i>Országos</i> nézet között. "
        "Egy területre kattintva másik KAM-hoz teheti. A jelmagyarázatban egy névre kattintva módosíthatja "
        "a színt.</li>"
        "<li><b>Mentés.</b> Válassza ki a formátumot (e-mailhez és PowerPointhoz a PNG a legjobb), majd "
        "kattintson a <i>Térkép mentése</i> gombra.</li></ol>"
        "<p>A beállításokat (színek, oszlopnevek, szövegek) a program megjegyzi.</p>"
        "<p>További segítség: <a href='https://github.com/peterpal00/kam-territory-map#readme'>"
        "github.com/peterpal00/kam-territory-map</a></p>",
    ),
}


def tr(key: str, lang: str = "hu", **values) -> str:
    pair = TEXTS.get(key)
    if pair is None:
        return key
    text = pair[1] if lang == "hu" else pair[0]
    return text.format(**values) if values else text
