# MayaTools: đọc trước khi sửa

Bản đồ nhanh của bộ tool: nằm ở đâu, chạy theo luồng nào, dữ liệu lưu ở đâu. Đọc file này trước, sau đó mới mở code.

| File | Dùng khi |
|---|---|
| `README.md` (file này) | Cần hiểu cấu trúc và luồng chạy |
| `CHANGELOG.md` | Cần biết đã sửa gì, lúc nào, vì sao |
| `MEL-RULES.md` | Trước khi viết hay sửa code MEL / Python trong Maya |
| `THEME.md` | Cần tô màu nút, header: bảng token màu `$gMAX_*` |
| `TEST-CHECKLIST.md` | Sau khi sửa: những gì cần chạy thử trong Maya |

---

## 1. Hai tool và chỗ cài

| Tool | Loại | Nằm ở | Mở bằng |
|---|---|---|---|
| **MAX Collections** | MEL, tự viết | `Documents/maya/scripts/MayaTools/MAX_Collections/` | Shelf button → `Max_Collections.mel` |
| **HardSurface Tool (HS Tool)** | Python, bộ tool của team | `Documents/maya/<version>/scripts/` gồm `HardSurface_Tool`, `Check_Tools`, `Model_Tools`, `Mirror_Tools`, `Normal_Tools`, `UV_Tools`, `BakeSet_Tools` | Nút **HS Tool** ở cuối panel MAX Collections → `ToolsAroundTheWorld/HSTool_Run.py` → `HardSurfaceTool.GUI()` |

- **Documents có thể nằm trong OneDrive.** Trên máy nhà, Documents là `C:/Users/Max/OneDrive/Documents`. Code không được tự ghép `~/Documents/...`, mà phải hỏi Maya:
  - MEL: `internalVar -uad` → `.../Documents/maya/`
  - Python: `cmds.internalVar(userScriptDir=True)` → `.../maya/<version>/scripts/`, `userPrefDir`, `userAppDir`
- MAX Collections dùng chung cho mọi bản Maya, vì nằm trong `maya/scripts`. HS Tool thì mỗi bản Maya một bộ, nằm trong `maya/<version>/scripts`.
- **Một tool chạy được mọi bản Maya: 2018, 2019 (máy công ty, Python 2.7, Qt 5.6) và 2027 (máy nhà).** Máy nào, user nào, Documents có trên OneDrive hay không cũng được: đường dẫn luôn hỏi Maya như trên, không cần biến thư mục riêng. Các bẫy đã gặp:
  - **Icon SVG**: Qt 5.6 của Maya 2018/2019 bỏ qua khối `<style>` mà Illustrator ghi vào SVG, icon ra đen/trống. SVG phải ghi màu thẳng vào từng nét (`fill=`, `stroke=`). Trong Illustrator: Export As → SVG → Styling: **Presentation Attributes**. Quên thì chạy `Fix SVG icons.bat` (cạnh `Install.bat`): chuyển mọi SVG còn `<style>` trong `MayaTools\`, hoặc file / thư mục kéo thả vào; bản cũ chép vào `%TEMP%\FixSVG_<ngày_giờ>`.
  - **MEL**: không đưa thẳng kết quả backtick vào hàm toán: ``trunc(`timerX ...` / $n)`` báo `Invalid call to "trunc"` (cả 2018 lẫn 2027). Gán vào biến có kiểu trước (``float $t = `timerX ...`;``).
  - **Cờ lệnh mới**: `workspaceControl -minimumHeight` không có trong 2018. Cờ nào không chắc thì hỏi Maya (`help <lệnh>`) rồi mới dùng, như `StartToolCMD`.
  - **OpenMaya 2.0**: `MItMeshPolygon.next()` / `MItMeshEdge.next()` trên 2019 trở về trước bắt truyền 1 tham số. Dùng hàm `_step(it)` trong `max_uvgroups_unwrap.py`.
  - **numpy**: Maya 2018/2019 không có. Info / Result của MAX UV Groups khi đó chỉ ước lượng Coverage (cộng diện tích shell, ghi "whole shells"), không có dòng Padding và Gap.
  - **Tên trùng**: `listRelatives` không có `-f` / `-pa` trả tên trơn; scene có 2 object trùng tên (duplicate cả group) thì lệnh sau báo `More than one object matches name`. Code mới luôn dùng `fullPath=True` hoặc `pa=True`.
  - **Shelf**: Maya ghi đường dẫn đầy đủ của icon vào file shelf khi lưu (`C:/Users/Max/OneDrive/Documents/maya/...`). Máy khác không có đường dẫn đó nên mất icon. `Install.bat` sửa lúc cài (xem dưới), nên shelf luôn cài qua bat, không chép tay.
  - Kiểm trên máy nhà: mayapy 2018 (thay cho 2019) với `MAYA_APP_DIR` trỏ vào thư mục maya giả do `Install.bat /tools <thư mục giả>` tạo, không đụng Documents.
- **Bản gốc nằm trong repo** `D:\Installer\tranthangminh.github.io\products\Plugins\Maya Tools\`: `MayaTools\` (cây tool) và `maya_YEAR\` (`scripts\` + `prefs\` chép vào `<maya>\<năm>` của từng bản Maya: HS Tool, shelf, hotkey, marking menu, userPrefs). Chỉ sửa ở đây, **không sửa trong Documents**. Cài vào Maya (chỉ phần prefs cần đóng Maya: Maya ghi lại prefs khi thoát; MayaTools và scripts cài được khi Maya đang mở, tất cả thì bỏ qua prefs kèm nhắc):
  - `Install.bat`: bấm đúp hiện menu 1. MayaTools, 2. scripts trong maya_YEAR, 3. prefs trong maya_YEAR, 4. tất cả. Gọi kèm option: `/tools`, `/scripts`, `/prefs`, `/all` (thêm tham số thứ 2 là thư mục maya giả để test: không kiểm Maya, không pause).
  - `Install maya tools by max.bat`: chỉ cài MayaTools (gọi `Install.bat /tools`).
  - `Install all scripts.bat`: cài MayaTools + scripts trong maya_YEAR + **chỉ `prefs\shelves`** (các prefs khác không đụng), Maya mở vẫn chạy được (gọi `Install.bat /allscripts`). Maya đang mở thì khi thoát Maya lưu lại shelf đang nạp, đè lên shelf vừa cài: nên chạy lúc Maya đóng.
- **prefs / shelves cài vào máy khác**: sau khi chép `prefs` hoặc `prefs\shelves`, `Install.bat` gọi `_install_paths.ps1` sửa các file `.mel` vừa chép: `<ổ>:/Users/<ai cũng được>/[OneDrive.../]Documents/maya` thành thư mục maya của máy đang cài, `maya/20xx/` thành năm đang cài (VD icon HS Tool `maya/2027/scripts/...` thành `maya/2019/...`). Dòng cài in thêm `(paths set to this PC: N lines ...)`.
- **HS Tool lấy mới từ server** (code của team, không sửa trên server được): `maya_YEAR\scripts\` giữ bản HS Tool; `maya_YEAR\scripts\Fix HS tool.bat` vá bản đang cài: bấm đúp = mọi `<maya>\<năm>\scripts` có `HardSurface_Tool` (bản không có thì bỏ qua), kéo thả một thư mục `scripts` vào = vá thư mục đó. Maya mở vẫn chạy được. Logic trong `Fix HS tool.ps1`, mỗi chỗ vá là 1 quy tắc (vá rồi thì bỏ qua, không thấy code gốc thì báo và bỏ qua). Vá: đường dẫn `expanduser("~") + "/maya/..."` thành `cmds.internalVar` (đúng cả khi Documents trên OneDrive) ở 8 file; `current_user` bằng `getpass`; HS Tool: hàm `_maxfix_server_ok` (nhớ kết quả cả phiên vì Windows chờ ~20 s đường mạng thiếu), kiểm version và file setting không có server thì bỏ qua / màu mặc định, Update / Document / Change user command / Library / Help Image Camera không có server thì báo và bỏ qua, Update All Maya theo các thư mục năm đang có. File đổi được backup vào `<năm>\_install_backup\<ngày_giờ>\scripts`, `.pyc` cũ bị xoá.
  - MayaTools được mirror vào `<maya>\scripts\MayaTools` (xoá file cũ của tool). scripts / prefs chép gộp vào mọi bản Maya (thư mục năm đã có + bản cài trong Program Files); phần sắp bị thay được backup vào `<năm>\_install_backup\<ngày_giờ>\scripts` hoặc `\prefs`. `<maya>` = `MAYA_APP_DIR` nếu có, không thì Documents.

## 2. Thư mục `MayaTools`

| Thư mục | Nội dung |
|---|---|
| `MAX_Collections/` | Code chính của MAX Collections (mục 3) |
| `ToolsAroundTheWorld/` | Script lấy từ nơi khác, cộng thêm vài tool tự viết dùng chung màu với MAX (`SwapTool.mel`, `AssignTexture.mel`, `Max_ScreenshotSetUpTool.mel`), `HSTool_Run.py`, `UnBeveled.py`, `NitroPoly.py` |
| `Ari_Cgjishu.net/` | Bộ script Ari (mua hoặc tải về), chỉ gọi tới, không sửa |
| `Im3dJoe/` | rapidPlace, speedCut... (Python), chỉ gọi tới |
| `icons/` | Icon cho các nút |
| `_Shelves/` | `shelf_Max_Model.mel`, `LoadShelves_Max.mel` |
| `_Docs/` | Các file tài liệu này |

## 3. MAX Collections: luồng chạy

```
Shelf ─► Max_Collections.mel               (launcher, 5 dòng)
           ├─ source MAX_CollectionsLib.mel (chỉ proc + 1 dòng MAX_LoadPartsCMD() source các file con,
           │    cũng chỉ proc: MAX_Collections_UI, rồi từng tab <Tab>Cmd + <Tab>UI
           │    (Setup, Model, Bake, UV + UVMaya2018Fix khi Maya < 2019, Proj),
           │    GhostStory_Replay_HS_22/_PROJ_Ghost_CMD)
           └─ MAX_CheckUpdateAndStartCMD()
                ├─ đọc SYS_Version.mel local và trên U: (đọc như dữ liệu, chỉ 1 lần mỗi phiên Maya)
                │    └─ server mới hơn → hỏi update → UpdateMaxCollectionCMD(1) → evalDeferred mở lại
                └─ StartToolCMD() ─► workspaceControl "MAX_Collections"
                                        -uiScript: nếu chưa có thì source lib, rồi MAXCollectionsUI()
MAXCollectionsUI()                         (MAX_Collections_UI.mel)
   ├─ source MAX_Collections_Theme (màu) + MAX_Collections_Widgets (dùng chung với tool khác)
   ├─ menu bar: File / Others / Error Fix / Backup (chỉ hiện với user minhtran)
   ├─ tabLayout chính: Setup · Model · Bake · UV · Proj
   │     mỗi tab dựng bằng proc riêng trong file riêng, gọi qua MAX_TabUICMD
   │     (MAX_SetupTabUI, MAX_ModelTabUI, MAX_BakeTabUI, MAX_UVTabUI, MAX_ProjTabUI);
   │     tab nào lỗi thì warning rồi dựng tiếp tab sau
   │     mỗi tab gồm phần cố định ở trên + một tabLayout con (sub tab)
   ├─ hàng cuối: HS Tool · Save & Bakeup · mở thư mục _mayaBakeup
   │     Save & Bakeup chuyển đỏ khi quá 10 phút chưa bakeup (MAX_BakeupReminder*CMD,
   │     kiểm tra mỗi lần SelectionChanged, scriptJob gắn -parent vào nút)
   └─ MAXCollectionsLoadCMD(): nạp trạng thái theo từng bước qua MAX_TryStepCMD
                               (một bước lỗi chỉ hiện warning, các bước khác vẫn chạy)
```

**Sub tab** (tabLayout con trong từng tab chính):

| Tab chính | Phần cố định | Tên tabLayout con | Các sub tab |
|---|---|---|---|
| Setup | 2 nút Auto Save / Undo (không khung) | `MAX_SetupSubTabs` | Start · Attribute Editor · HUD |
| Model | các nút Modify Object (không khung) | `MAX_ModelSubTabs` | Tools · Misc Actions |
| Bake | | (không có tab con) | 3 nhóm thu gọn: Tools · LNB (Lan Ngo Bake) · LODs, nhớ trạng thái qua optionVar `MAX_BakeCollapsed_*` |
| UV | nút UV Toolkit | `MAX_UVSubTabs` | Tools (nhóm Tools + Select by Type) · Transform · Unfold / Align (nhóm Unfold + Align and Snap) |
| Proj | Server Location + Refresh | `MAX_ProjSubTabs` | Amazon · EA Respawn · Ghost Story |

- tabLayout chính là `tabLayout -scr 1 -cr 1 -mcw 275`. `-cr` làm panel giãn theo bề ngang tool, `-mcw` giữ bề rộng tối thiểu 275. Đừng bỏ `-cr`: mất cờ này là các tab đứng cứng ở 275.
- Mỗi sub tab là một `columnLayout -adj 1`.
- Trong một sub tab, mỗi nhóm có header giống Working Unit / Camera: `frameLayout -l "Tên nhóm" -bgc .2 .2 .2;` (không thu gọn), đóng bằng `setParent ..;`. Ví dụ sub tab Tools của UV gồm 2 nhóm: Tools và Select by Type.
- **Hàng nút chia đều (giãn theo bề ngang):**
  ```mel
  string $myRow = `formLayout`;
      iconTextButton -h 40 ...;  button -h 40 ...;  button -h 40 ...;
  setParent ..; maxFormLayout($myRow, "-columns 3");   //3 cột bằng nhau, khe 1px, đủ 3 nút thì xuống hàng
  ```
  Nút chỉ đặt `-h`, không đặt `-w`. Dùng ở Start (Auto Save / Undo, Color Management / Axis), Model (4 nút đầu, Combine… Freeze T/R/S, FCC), Misc Actions (Moving Zero… Instance to Object chung một form 2 cột, Snap 1/3).
  Nhiều hàng cần khe 1px giữa hàng thì để **chung một form**, proc tự xuống hàng. Hai form riêng đặt liền nhau sẽ dính sát.
- **Lưới tự thêm cột khi panel rộng** (Model > Tools):
  ```mel
  string $myGrid = `formLayout`;
      iconTextButton -h 50 ...; ...
  setParent ..; maxFormLayout($myGrid, "-columns 3 -responsive 88");   //ô tối thiểu 88px, lúc tạo 3 cột
  ```
  `MAX_Collections_Widgets.py` bắt sự kiện resize của form và gọi lại `maxFormLayout` khi số cột vừa đổi. **Không dùng** `gridLayout -columnsResizable` (không vẽ hàng cuối sau khi đổi cột) và `flowLayout` (không xuống hàng trong panel có thanh cuộn).
- **MAX Widgets** (`MAX_Collections_Widgets.mel` + `MAX_Collections_Widgets.py`): widget riêng tên `max` + tên lệnh Maya. Control luôn tạo bằng lệnh gốc của Maya (giữ 100% cờ, `-e`, `-q`, `popupMenu`), proc max chỉ thêm tính năng sau đó:
  ```mel
  string $b = `iconTextButton -h 56 -l "Freeze" -rpt 1 -c "..."`;
  maxIconTextButton($b, "-repeatCorner 1 -cornerColor cActive -cornerSize 8");
  ```
  | Proc | Gắn vào | Tuỳ chọn |
  |---|---|---|
  | `maxIconTextButton($ctrl, $opts)` | `iconTextButton` | `-repeatCorner auto/1/0` (auto = chỉ khi có `-rpt 1`), `-cornerColor <token>` (mặc định `repeatCorner` #999999, góc dưới trái), `-cornerIcon <file>` (trong `MayaTools/icons`, mặc định `repeat-last.svg`, `none` = tam giác màu), `-cornerSize <px>` (mặc định 10), `-textColor <token>|white|default` (màu chữ qua palette Qt), `-bgColor <token>` (nền, `-bgc` thường) |
  | `maxButton($ctrl, $opts)` | `button` | Như trên, nhưng `button` không có `-rpt` nên phải ghi `-repeatCorner 1` |
  | `maxFormLayout($form, $opts)` | `formLayout` | `-columns N` chia đều N cột, khe 1px. `-responsive <px>` số cột theo bề ngang |
  | `maxTabLayout($tab, $opts)` | `tabLayout` | `-tabHeight <px>` chiều cao tối thiểu của tab (tab chính và tab con đang dùng 24). Không có tuỳ chọn màu: Maya giành lại |
  | `maxColumnLayout($col, $opts)` | `columnLayout` | `-topStrip <token>`, `-stripHeight <px>` (mặc định 3): dải màu dính trên cùng vùng cuộn của trang tab (5 tab chính đang dùng), chừa 13px đầu cột |
  | `maxCanvas($canvas, $opts)` | `canvas` | `-color <token>`: tô màu canvas bằng token. Dùng cho dải màu 3px đầu mỗi tab chính, dưới dải cách 10px (Setup bgSecondary, Model cOrange, Bake cRedOrange, UV cGreen, Proj cPurple) |
  | `maxMarkRepeatButtons($root)` | cả UI | Gắn góc cho mọi `iconTextButton -rpt 1` dưới `$root`. `MAXCollectionsUI` gọi ở cuối, nên nút lặp mới tự có góc |
  - Tuỳ chọn là chuỗi `-cờ giá trị`, giá trị không có dấu cách, cờ lạ bị bỏ qua. Python lỗi thì control vẫn chạy, chỉ thiếu phần thêm.
  - Tên cũ `MAX_EqualColumnsCMD` / `MAX_ResponsiveGridCMD` vẫn còn, gọi sang `maxFormLayout`.
  - Thêm widget mới: viết proc `max<LệnhMaya>(string $ctrl, string $opts)` trong `MAX_Collections_Widgets.mel`, kiểm tra `-exists` đúng loại, phần Qt (nếu cần) để trong `MAX_Collections_Widgets.py`.- **Màu header nhóm:** `frameLayout -bgc $gMAX_header<Tab>[0..2]` (`headerSetup`, `headerModel`, `headerBake`, `headerUV`, `headerProj`). Phía trên thanh tab con có `separator -style "in"`.
- **Vạch ngăn:** luôn `separator -h 20 -style "in";` để khoảng cách đồng đều.
- **Icon vector:** để trong `MayaTools/icons/*.svg`, gọi bằng `-i (\`internalVar -uad\` + "scripts/MayaTools/icons/<tên>.svg")`. Vẽ theo khung 48×32 cho nút icon ở hàng đầu tab Model.
- `MAX_EqualColumnsCMD` dùng thang 100 của `formLayout`. Đừng đổi `-numberOfDivisions` sau khi đã tạo form.
- **Lưới nút có khe 1px:** `gridLayout` không có khoảng cách giữa ô, nên dùng `columnLayout -rowSpacing 1;` bao ngoài, mỗi hàng là `rowLayout -numberOfColumns N -columnWidthN <rộng ô...> -columnAttach i "left" 0;`. Nút đặt `-w` bằng ô trừ 1px, nên phần 1px thừa bên phải thành khe; `-h` bằng chiều cao ô. Đóng mỗi hàng bằng `setParent ..;`, cuối cùng `setParent ..; //end button rows`. **Không dùng** `rowColumnLayout -nc` với cờ hàng `-rh` / `-rat` / `-rs`: lần trước làm UI dừng hẳn.
- Không còn frame thu gọn nào ở cấp nhóm. Chỉ còn ô **Advance Setting** (tuỳ chọn Bake Pivot, nằm trong Misc Actions) là thu gọn được như trước.
- `MAX_SubTabEndCMD(tên, {nhãn...})` đặt nhãn cho các tab và mở lại tab dùng lần cuối.
- `MAX_SubTabChangedCMD` lưu tab đang mở vào optionVar `MAX_SubTab_<tên>`.

**Thêm một sub tab mới:**
1. Trong file của tab chính (`MAX_Collections_<Tab>UI.mel`, proc `MAX_<Tab>TabUI`), chèn một `columnLayout -adj 1;` mới, kèm nội dung và `setParent ..;`. Chỗ chèn phải nằm **trước** dòng `setParent ..; //end sub tabs`.
2. Thêm nhãn vào mảng của `MAX_SubTabEndCMD` theo đúng thứ tự. Nhãn có dấu `&` phải viết `&&`, ví dụ `"Tools && Bake"`. Qt coi một dấu `&` đơn là phím tắt nên nó sẽ biến mất khỏi nhãn.

## 4. File trong `MAX_Collections/`

**Lõi**

| File | Vai trò |
|---|---|
| `Max_Collections.mel` | Launcher: chỉ source lib (lib tự gọi `MAX_CheckUpdateAndStartCMD`). Shelf, installer và bản cũ trên máy khác đều source đúng file này, **không đổi tên** |
| `MAX_CollectionsLib.mel` | Start, update, chạy file Python, helper dữ liệu, danh sách bước load (`MAXCollectionsLoadCMD`), sub tab, `MAX_TryStepCMD`, `ScenePath`/`ShortName`/`FileNameMa`/`FileExtention`, `MAX_NextFileNumber`/`MAX_PadNumber`. `MAX_LoadPartsCMD()` source các file thành phần (qua `MAX_SourcePartCMD`, thiếu file thì warning, cờ `$gMAX_PartsLoading`), rồi mở tool như launcher nếu `MAX_ShouldOpenCMD()` (không batch, không đang nạp, không lúc Maya restore panel). Các file thành phần (UI, Setup/Model/Bake/UV Cmd + UI, ProjUI, UVMaya2018Fix) dán riêng vào Script Editor cũng mở tool; `_PROJ_Ghost_UI.mel` chỉ dựng sub tab khi `$gMAX_GhostUIBuilding` = 1 (ProjUI bật), chạy riêng thì mở tool |
| `MAX_Collections_UI.mel` | Khung panel `MAXCollectionsUI`: theme, widgets, menu bar, tabLayout chính, gọi 5 tab qua `MAX_TabUICMD`, thanh Save & Bakeup + bộ nhắc Bakeup (`MAX_BakeupReminder*CMD`, `SETUP_SaveButtonUpdate`) |
| `MAX_Collections_SetupUI.mel` | `MAX_SetupTabUI()` + nạp trạng thái tab Setup (`MAX_LoadCheckButtonsCMD`, `MAX_LoadSceneSetupCMD`, `MAX_LoadViewSetupCMD`, `MAX_LoadHUDStateCMD`) |
| `MAX_Collections_ModelUI.mel` | `MAX_ModelTabUI()` |
| `MAX_Collections_BakeUI.mel` | `MAX_BakeTabUI()` |
| `MAX_Collections_UVUI.mel` | `MAX_UVTabUI()` + Map size / Texel (`MAX_SaveOptionVar`, `MAX_LoadUVValuesCMD`) |
| `MAX_Collections_ProjUI.mel` | `MAX_ProjTabUI()` + `AMAZON_AssignID`, `PROJ_ServerPathCMD`, `PROJ_Server_LoadCMD` |
| `MAX_Collections_SetupCmd.mel` | Lệnh cho tab Setup: color management, trục, đơn vị, màu nền, camera, Attribute Editor, normal |
| `MAX_Collections_ModelCmd.mel` | Lệnh cho tab Model: edge loop, merge, bake pivot, freeze, selection/transform constraint |
| `MAX_Collections_BakeCmd.mel` | Lệnh cho tab Bake: rename High/Low, Create BakeSet (`BAKE_CombineIntoGroup`), export FBX (`BAKE_ReadyToExport`), LOD calculator |
| `MAX_Collections_UVCmd.mel` | Lệnh cho tab UV: texel density (cần UV Toolkit, kiểm tra bằng `UV_ToolkitExists`), ratio scale, straighten, match UV |
| `MAX_Collections_Theme.mel` | `MAX_ThemeInitCMD()`: gán toàn bộ token màu `$gMAX_*`. Xem `THEME.md` |
| `MAX_Collections_Widgets.mel` | Widget riêng `max<LệnhMaya>` (xem mục MAX Widgets). Được source lại mỗi lần dựng UI |
| `MAX_Collections_Widgets.py` | Phần Qt của max widgets: theo dõi resize cho lưới tự thêm cột, vẽ góc màu. Chạy cả PySide2 lẫn PySide6. Sửa file này xong chỉ cần mở lại tool: `maxWidgetsPython` tự reload khi giờ sửa của file thay đổi |
| `MAX_Collections_UVMaya2018Fix.mel` | Ghi đè `texCalculateTexelDensity` / `texStraightenUVs` của Maya. **Chỉ** source khi Maya < 2019 |

**Project**

| File | Vai trò |
|---|---|
| `GhostStory_Replay_HS_22/_PROJ_Ghost_CMD.mel` | Lưu/đọc path P4 và Unreal, export, copy lên server, hierarchy |
| `GhostStory_Replay_HS_22/_PROJ_Ghost_UI.mel` | UI sub tab Ghost Story, được source bên trong `MAXCollectionsUI` |
| `GhostStory_Replay_HS_22/PROJ_GhostStory_Check.py` | Checking tool (cần mạng virtuosgames) |
| `PROJ_GhostStoryPath.mel` | Cửa sổ kiểm tra path Ghost Story, dùng chung global `$gMAX_p4Path*` |
| `EARespawn_R5_HS/*.py` | Checking Tool và LOD Tool của Respawn (cần mạng virtuosgames) |
| `AmazonGames_Irvine-Double Helix_HS_Pilot/AMAZON_InputMetrics.mel` | Import metric mesh từ U: |

**Script cho nút bấm** (source là chạy luôn)

`Combine.mel`, `Detach.mel`, `Clone.mel`, `SETUP_SaveNBakeUpCMD.mel` (Save & Bakeup), `Screenshot.mel` (cửa sổ Screenshot và `RENDER_RenderCMD`), `SETUP_ScreenshotCMD.mel` (playblast jpg), `HowToUseCMD.mel`, `HowToUse.html`.

**Hệ thống: update, cài đặt, backup**

| File | Vai trò |
|---|---|
| `SYS_Version.mel` | Số version (`$versionTemp = 20240411;`). **Giữ nguyên định dạng**, vì bản cũ trên máy khác `source` file này. Chỉ tăng version khi mày yêu cầu |
| `SYS_Copy.mel` | **Source file này là copy luôn** từ U: về máy, kết quả ghi vào `$gSysCopyResult`. Bản cũ trên máy khác dựa vào hành vi này nên không được đổi |
| `SYS_SafeMirror.mel` | `SYS_SafeMirrorCMD(src, dest)`: xcopy vào `_temp`, đếm file, đổi chỗ, lỗi thì rollback |
| `SYS_Backup.mel` | Menu Backup (chỉ user minhtran): mirror bản local lên `D:/MULTIMEDIA/...` và `U:/minhtran/MAX_Collections/MayaTools` |
| `Drag this to Maya to Install.mel` | Cài lên máy mới từ U: và tạo nút shelf |

**Còn giữ nhưng không nút nào gọi** (nhóm B, mày chọn giữ): `SETUP_ExportTemp_01-03`, `SETUP_ImportTemp_01-03` (kèm png), `SETUP_FBXExportNameCMD`, `BAKE_OneClickBakeCMD`, `CurrentCameraName.py`, `CubeSphere.fbx`.

**Rác, bản cũ không dùng:** đã dọn ngày 28/11 (vào Recycle Bin): `* - Copy.mel`, `*_old.mel`, `_PROJ_Ghost_CMD.mel` và `PROJ_GhostStory_Check.py` ở gốc `MAX_Collections` (bản dùng thật nằm trong `GhostStory_Replay_HS_22/`), `SETUP_RenderScreenshotCMD.mel`, `ToolsAroundTheWorld/Screenshot.mel`, `ToolsAroundTheWorld/SETUP_ScreenshotCMD.mel`. Chúng từng bị xoá ngày 19/11 nhưng quay lại vì `Maya Tools.zip` vẫn giữ bản cũ: nếu thấy lại thì đừng sửa nhầm vào đây.

## 5. Dữ liệu lưu ở đâu

| Loại | Chỗ lưu | Ghi chú |
|---|---|---|
| Màu giao diện | Viết trong code: `MAX_Collections_Theme.mel` (token `$gMAX_*`, xem `THEME.md`) | Không lưu ở optionVar nữa. Các optionVar cũ `MAX_FrameColor0-2`, `RepLastButColor0-2` không còn được đọc |
| Texture prefix/suffix | optionVar `MAX_Prefix*`, `MAX_Suffix*`, `MAX_RemoveName` | |
| Frame đang thu gọn (cũ) | optionVar `set_/model_/swap_/UV_/proj_CollapseFrame<n>` | Không còn dùng. Các optionVar cũ vẫn nằm trong userPrefs, không ảnh hưởng gì |
| Sub tab đang mở | optionVar `MAX_SubTab_<tên tabLayout>` | |
| Map Size, Texel | optionVar `MAX_MapSize`, `MAX_Texel` | Lần đầu chạy tự chuyển từ `FileInformation/__MAX_OptionVar.mel` cũ |
| Kích thước ảnh Screenshot | optionVar `MAX_imagePreset` | |
| Path theo từng scene | `Documents/maya/scripts/FileInformation/ServerPath_<scene>.txt`, `GHOST_<scene>.txt` | Text dạng `key=value`, đọc như dữ liệu chứ không chạy như code. File `.mel` cũ tự chuyển sang và vẫn được giữ lại |
| Backup scene | `<thư mục scene>/_mayaBakeup/<scene>_(0001).ma` | 4 chữ số, số mới = lớn nhất + 1, tối đa 9999 |
| Ảnh | `<scene>/_screenshot/<scene>_N.jpg`, `RD_<scene>_NN.png`, `<scene>.png` | |
| FBX | `<scene>/BakeFBX/`, `<scene>/Export/` (Ghost Story khi chưa chọn path P4) | |
| HS Tool | `%TEMP%/HardSurfaceTool_Setting.json`, `%TEMP%/HardSurfaceTool_ImportExportFile.json` | Không có server thì tạo file setting màu mặc định |

**Biến global MEL:** đều có prefix `$gMAX_`, dùng chung với `SwapTool.mel`, `AssignTexture.mel`, `Max_ScreenshotSetUpTool.mel`. Biến màu là các token trong `MAX_Collections_Theme.mel`. Có 2 ngoại lệ, giữ nguyên tên:
- `$gSysCopyResult`: bản cũ trên server còn dùng.
- `$gMainProgressBar`: biến của Maya.

## 6. Server và mạng

| Đường dẫn | Dùng cho |
|---|---|
| `U:/minhtran/MAX_Collections/MayaTools` | Nguồn update và đích backup của MAX Collections |
| `U:/minhtran/MAX_Collections/Projects/...` | Asset project: Scale_Ref, colorID table, metrics |
| `//virtuosgames.com/geh/TOOLS/...` | HS Tool (version, setting, hotkey, library, document), Python env của Respawn và Ghost Story |

**Không có mạng công ty:**
- MAX Collections bỏ qua bước update, chỉ chậm ở lần mở đầu tiên.
- HS Tool bỏ qua check version và dùng màu mặc định.
- Các nút cần server sẽ báo warning hoặc lỗi riêng cho nút đó, tool vẫn mở.

## 7. Quy tắc khi sửa
- Đọc `MEL-RULES.md` trước.
- `MAX_CollectionsLib.mel` chỉ được chứa proc, cộng đúng 1 dòng `MAX_LoadPartsCMD();` ở cuối. Các file con (`MAX_Collections_<Phần>.mel`) chỉ chứa proc. Code chạy ngay khi source thì để ở launcher hoặc file script cho nút bấm.
- **Đặt tên file:** `<Tool>_<Phần>.mel` cho cả MAX Collections (`MAX_Collections_SetupUI.mel`, `MAX_Collections_SetupCmd.mel`...) và MAX UV Groups (`MAX_UVGroups_Sets.mel`...). Riêng launcher (`Max_Collections.mel`, `MAX_UVGroups.mel`) và Lib (`MAX_CollectionsLib.mel`, `MAX_UVGroupsLib.mel`) giữ tên cũ: shelf, installer và layout dock Maya đã lưu gọi đúng các tên này. File Python của UV Groups theo quy ước Python: `max_uvgroups_<phần>.py`.
- Sửa giao diện một tab thì sửa `MAX_Collections_<Tab>UI.mel`; sửa lệnh của nút thì sửa `MAX_Collections_<Tab>Cmd.mel`. File con mới thì thêm tên vào mảng trong `MAX_LoadPartsCMD`.
- Đường dẫn trên máy luôn lấy từ `internalVar` (mục 1).
- Global mới phải có prefix `$gMAX_`, và chỉ khai báo kiểu ở một file.
- Không tự tăng `SYS_Version.mel`. Mỗi thay đổi ghi vào mục **Unreleased** của `CHANGELOG.md`.
- **Phải test trong Maya trước khi bấm Backup.** Backup mirror bản local lên U:, máy khác sẽ nhận đúng bản đó.
- **Đóng gói `Maya Tools.zip`:** tạo zip mới, đừng dùng chế độ update archive. Update archive giữ lại cả file đã xoá, giải nén ra là rác quay lại. Cũng đừng bật tuỳ chọn "xoá file sau khi nén": ngày 19/11 đã có 2 lần file trong repo bị mất đúng sau lúc đóng zip (00:23 và 08:10).

## MAX UV Groups (`MayaTools/MAX_UVGroups/`)

Gốc thư mục chỉ có file khởi động (`MAX_UVGroups.mel`, `MAX_UVGroupsLib.mel`), khung panel (`MAX_UVGroups_UI.mel`) và cửa Python (`max_uvgroups_core.py`). Mỗi tab một thư mục chứa cả MEL lẫn Python của tab đó: `Unwrap/`, `Groups/` (Group & Pin), `Layout/` (gồm bộ packer MAX), `Info/`. Python dùng chung ở `Common/`. Tên file giữ nguyên nên Python vẫn import nhau bằng tên trần: `max_uvgroups_core.py` đưa các thư mục con vào `sys.path` (`_FOLDERS` / `_FOLDER_OF`), `MAXUVG_LoadParts` source MEL theo đường dẫn `<Thư mục>/<file>.mel`. Thêm file mới: đặt vào thư mục của tab, thêm vào `_PARTS` + `_FOLDER_OF` (Python) hoặc danh sách `MAXUVG_LoadParts` (MEL).

| File | Vai trò |
|---|---|
| `MAX_UVGroups.mel` | Launcher: source lib (lib tự mở panel). Nút UV Groups trong MAX Collections gọi file này. **Mọi file của tool** (`.mel` lẫn `.py`) dán riêng vào Script Editor rồi Run cũng mở được tool (`_RULE-maya-mel.md` §5.3) |
| `MAX_UVGroupsLib.mel` | Cầu nối Python `MAXUVG_Python`, `MAXUVG_Status`, `MAXUVG_OptInt`; `MAXUVG_LoadParts()` source các file thành phần (qua `MAXUVG_SourcePart`). uiScript của panel chỉ source file này. Cuối file: `MAXUVG_LoadParts()` (cờ `$gMAXUVG_Loading`) rồi mở panel nếu `MAXUVG_ShouldOpen()` (không batch, không đang nạp, không lúc Maya restore panel: panel có sẵn mà `MAXUVG_UI` chưa định nghĩa trước khi source) |
| `Groups/MAX_UVGroups_Sets.mel` | Group / pin (objectSet `Group_01`... dưới `MAX_UVGroups` / `MAX_UVPinned`): New, Add, Remove, Rename, Ungroup, xoá set rỗng, 2 danh sách |
| `Groups/MAX_UVGroups_Select.mel` | Select UV as, click danh sách, chọn theo group / chồng / Lock pins (`MAXUVG_SyncSelection`), handler scriptJob, nút Select overlapping shells |
| `Layout/MAX_UVGroups_Layout.mel` | Option (optionVar `MAXUVG_*`), map size / padding, Layout, khung Result, 5 mẫu |
| `Info/MAX_UVGroups_Info.mel` | Tab Info: `MAXUVG_Info(quick)`, `MAXUVG_InfoLater` (đo khi Maya rảnh, gom nhiều lần đổi selection thành 1) |
| `Unwrap/MAX_UVGroups_UnwrapUI.mel` | Tab 1 Unwrap: `MAXUVG_UnwrapTab()`, khung Auto Unwrap (check box, nút, mô tả các bước) và khung Unwrap (2 nút `iconTextButton -rpt 1` lặp được bằng G: Straighten grid shells (rectangle shape) có icon `icons/straighten-grid-shell-rectangle.svg`, Straighten grid shells (any shape) có icon `icons/straighten-grid-shell-any.svg`) |
| `Unwrap/MAX_UVGroups_UnwrapCmd.mel` | Lệnh tab Unwrap: `MAXUVG_UnwrapStraighten(anyShape)` (2 nút khung Unwrap, 1 bước undo, gọi `straighten_selected`), `MAXUVG_AutoUnwrap` (Automatic Mapping → cắt UV ở hard edge → may lại soft edge theo kiểu cây + Unfold → may khe cụt trong shell + Unfold lại → làm thẳng shell lưới (thẳng, unfold 1 chiều, thẳng lại) → texel density → orient shell (góc gọn nhất, +Y lên +V) → unstack → mirror UV mesh đối xứng → stack similar (từng mesh, chỉ dời) → orient lại shell đã stack → pack từng mesh vào hình vuông (MaxRects) → mọi mesh cùng texel, mỗi mesh một khối ô lưới, 1 bước undo), bước 13-14 xếp block trong `max_uvgroups_unwrap.py` (`grid_layout`), `MAXUVG_UnwrapMeshes`. Lệnh mới đặt tên `MAXUVG_Unwrap<Tên>` |
| `MAX_UVGroups_UI.mel` | Dựng panel (`workspaceControl MAX_UVGroupsWS`), hàng option `MAXUVG_RowStart` / `MAXUVG_RowEnd`, `MAXUVG_Green`, `MAXUVG_TabHeight` |
| `max_uvgroups_core.py` | Cửa cho MEL: hàm mỏng gọi sang các file dưới. Mỗi lần gọi kiểm giờ sửa của các file, đổi thì nạp lại tất cả theo thứ tự. `core.<tên bất kỳ>` vẫn dùng được (Python 3.7+) |
| `Common/max_uvgroups_shells.py` | Đọc shell, tìm đè nhau (`build_clusters`), diện tích, `texel_density`, helper chọn |
| `Common/max_uvgroups_write.py` | Ghi UV 1 bước undo (`apply_uvs`, `_write`, `_PENDING`) |
| `Common/max_uvgroups_cmd.py` | Plugin lệnh `maxUVGroupsSetUVs`: ghi UV mesh không history, có undo (lấy dữ liệu ở `max_uvgroups_write._PENDING`) |
| `Layout/max_uvgroups_raster.py` | Bộ MAX (numpy): vẽ khối lên lưới (`_raster`, vectorized), `_Atlas` (bảng cộng dồn cập nhật dần), một lượt (`_one_pass` / `_place`), best fit (`_place_best_fit`), ghim. Hình đã vẽ lưu trên khối theo cỡ (`_mask_of`). `DEBUG` |
| `Layout/max_uvgroups_search.py` | Bộ MAX: tìm scale, đột biến `_mutate`, bước nhỏ dần (`STEPS`), mài mép trên (`_polish`), size tiers, Keep parts together, giữ 5 kết quả. `pack()` |
| `Layout/max_uvgroups_tighten.py` | Kéo sát theo viền thật (`tighten`), đo khe (`gap_stats`) |
| `Groups/max_uvgroups_sets.py` | `assign_shells`, `refresh`, `on_selection`, `select_overlaps`, `set_stats` |
| `Layout/max_uvgroups_choices.py` | `_CHOICES`, hình thu nhỏ, `choices_info`, `apply_choice`, `_packer()` |
| `Layout/max_uvgroups_layout.py` | `run_layout`, `layout`, bộ Smart / Maya (`u3dLayout`), `auto_grid` |
| `Unwrap/max_uvgroups_unwrap.py` | Tab Unwrap: `sew_soft` may soft edge theo cây (không khép vòng thành ống / mặt kín), `close_slits` / `_slit_edges` (bước 4: xác định cạnh phải giữ cắt: hard edge, đường giữa 2 shell, trong shell chỉ đủ để còn tấm phẳng; may các khe còn lại rồi Unfold lại mesh đó, không chốt góc), `pieces_report` (Euler, số viền mỗi mảnh), `mirror_uvs` (nửa âm của mesh đối xứng chồng khít UV nửa dương), `straighten_grids` (shell lưới tứ giác / tứ giác chia đôi thành lưới thẳng, `polyOptUvs` 1 chiều rồi thẳng lại; bước 5 chỉ khung chữ nhật), `straighten_selected` (2 nút: mesh hoặc shell đang chọn; `any_shape` nhận lưới hình bất kỳ: L, bậc thang, dải cong, khung có lỗ; bề rộng cột / chiều cao hàng khớp log 50/50 giữa diện tích và kích thước ô (`GRID_FIT_SHAPE`), Unfold 1 chiều chỉ giữ khi giảm méo diện tích (`_grid_area_error`)), `orient_shells` (Orient Shells của Maya + góc gọn nhất + chiều lên), `stack_similar` (chồng shell giống nhau chỉ bằng dời), `pack_shells` / `_square_pack` (MaxRects vào hình vuông nhỏ nhất, chồng đi nguyên mảnh), `grid_layout` / `plan_blocks` (block khởi đầu `floor(10 / ceil(sqrt(n)))`, tăng tới khi hết vừa 0-1, xếp block lớn trước) |
| `Info/max_uvgroups_info.py` | `coverage()` / `coverage_rows()` (Coverage + Padding cho cả Result), tab con Selection Info: `info()` (Shells, Coverage, + Padding, Gap, Texel, Outside của shell đang chọn), `_fill` (vẽ tam giác lên lưới theo tâm ô), `_grow_round` (nở hình tròn). `QUICK_GAP` |

- Group theo **face**, không theo id shell (id đổi khi cắt / may UV).
- Pin = set `Pin_01`... dưới `MAX_UVPinned` (giống group). Panel 3 tab: Unwrap / Group & Pin / Layout; dưới nút Layout có 2 tab con Layout Result / Selection Info (`MAXUVG_SubTabs`). Tab cao 24px qua `core.tab_height` (dò thanh tab theo chữ đã bỏ `&`). Không có dòng thông báo trong panel: `MAXUVG_Status` in ra dòng lệnh của Maya, lỗi bằng `warning`. Danh sách ghi số shell (`refresh()` trong core), click thì chọn theo nút **Select UV as** (UV Shell mặc định / UV Vertices). Tab Layout có 2 khung Map settings / Layout settings, kết quả Layout ở khung Result (từng dòng `Nhãn<TAB>giá trị` từ `run_layout`).
- **1 shell chỉ ở 1 group và 1 pin:** New / Add / Remove đi qua `assign_shells()` (lấy cả shell, chuyển shell khỏi set khác cùng loại, xoá set rỗng, 1 bước undo). Group và pin độc lập với nhau.
- **scriptJob khi panel mở** (gắn `-parent MAXUVG_MainForm`, đóng panel là tắt): `SelectionChanged` → `MAXUVG_OnSelection` → `on_selection(expand, stacks, lock_pins)` (sáng dòng; Auto select whole Group / Pin và Auto select whole Auto Group mở theo khối như Layout, pin chỉ 1 lớp; Lock pins gỡ shell pin mới được chọn. Lần chọn lại của panel tắt ghi undo bằng `undoInfo -stateWithoutFlush 0`, không thì Ctrl+Z bị kẹt); `SceneOpened` / `NewSceneOpened` → `MAXUVG_SceneChanged`; `Undo` / `Redo` → chỉ đếm lại (không xoá set rỗng để khỏi cắt chuỗi redo). Bảng tra face → set dựng lại ở mỗi `refresh()`.
- **Shell padding** = khoảng cách giữa các shell, **Tile padding** = khoảng cách tới mép ô 0-1 (px theo Map size). Đổi Map size thì 2 ô này nhảy theo 1/256 và 1/512 của map.
- **Lưới bộ MAX tự chọn** (`auto_grid` trong core, không có ô Quality): ô ≥ 1px, padding chia ô ra số chẵn, khoảng 512 ô, tối đa 1024. Lưới chỉ đảm bảo khe tối thiểu; phần dư do mép shell làm tròn ra nguyên ô thì `tighten()` kéo lại. Mask nở **hình vuông** (`_dilate`), nở chữ thập thì góc chéo bị thiếu padding.
- Layout giữ group bằng mesh tạm: mỗi khối chép đúng hình, nối shell bằng cầu mỏng, chạy `u3dLayout`, rồi áp phép dời / xoay / scale đo được lên UV thật. Xếp xong tự kiểm đè nhau; khối dính lỗi được xếp lại bằng bao lồi (tối đa 3 lượt).
- `u3dLayout -res` là độ phân giải lưới tính (Maya mặc định 256), không phải kích thước texture. Padding / margin px chia cho map size. Không truyền `-ls` (mặc định = scale đều cho vừa khung; `-ls 1` = không scale).
- **4 bộ xếp:** `raster` = MAX (exact) (bộ xếp riêng, khít nhất, giữ ghim, cần numpy), `tiers` = MAX (size tiers) (thứ tự theo tầng lớn > 512 ô 8×8 trên map 2048 / trung / nhỏ ≤ 16 ô / siêu nhỏ ≤ 4 ô, đo được lỏng hơn chút), `smart` (xoay trước theo hình chữ nhật bao nhỏ nhất + nhiều lượt trong quỹ thời gian), `maya` (1 lượt `u3dLayout`). Ghim (`MAX_UVPinned`) chỉ bộ MAX giữ được. Thứ tự menu Packer: MAX, MAX (size tiers), Smart, Maya (`MAXUVG_PackerName`).
- **Layout theo vùng chọn** (`run_layout`): chọn object thì xếp mọi shell; chọn UV / face / shell thì chỉ các khối chạm tới (kèm group / chồng). Shell không chọn đứng yên, pin của mesh luôn được tính.
- **5 kết quả** của bộ MAX nằm trong `_CHOICES` (core, chỉ trong phiên Maya): `choices_info()` cho panel, `apply_choice(n)` ghi 1 bước undo, kéo sát (`_finish_choice`) lúc được chọn. Hình thu nhỏ: `_thumbnail` (Qt QPainter, PNG `MAXUVG_choice_*` trong thư mục temp, tên mới mỗi lần vì Maya cache ảnh theo tên).
- Muốn đổi heuristic của bộ MAX: thứ tự khối ở `orders()` / `_mutate` (search), cách chấm điểm chỗ đặt ở `_place` (raster, đang là đỉnh thấp nhất rồi trái nhất), độ mịn lưới ở `auto_grid()` (layout), các hằng `STEPS`, `POLISH_*`, `VARIANT_SHARE`, `TOGETHER` (search). Bật `max_uvgroups_raster.DEBUG = True` để Script Editor in từng lượt (scale, đỉnh, thời gian), từng lần mài mép trên và từng vòng kéo sát.
- **Coverage (Result và Selection Info):** cùng `max_uvgroups_info.coverage()`, vẽ trên lưới 2048 (phần ô bị phủ, chỗ đè tính 1 lần). Bên trong bộ MAX vẫn so sánh các lượt bằng tổng diện tích shell, chỉ số hiện ra mới đo kiểu này. + Padding = shell nở nửa shell padding (tròn) + viền tile padding. Thanh tiến trình Layout ghi `giây đã chạy / Layout Time` (`Progress(..., budget)` trong shells).
- Phương án "scale texel lên xuống cho vừa ô" chính là bước Scale search (chia đôi tới khi 2 mức cách nhau 0.4%); phần trống trên là do cách đặt khối ở mức texel đó, không phải do texel.
