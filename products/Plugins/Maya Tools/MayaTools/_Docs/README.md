# MayaTools

Bản đồ của bộ tool: nằm ở đâu, cài thế nào, chạy theo luồng nào, dữ liệu lưu ở đâu. Chỉ cần đọc mục đang liên quan.

| File | Dùng khi |
|---|---|
| `README.md` (file này) | Cấu trúc, luồng chạy, quy tắc |
| `CHANGELOG.md` | Đã sửa gì, lúc nào, vì sao |
| `TEST-CHECKLIST.md` | Cần chạy thử gì trong Maya, theo từng tính năng |
| `THEME.md` | Token màu `$gMAX_*` |
| `D:\Installer\Rules for AI\_RULE-maya-mel.md` | Quy tắc viết MEL / Python cho Maya (bản duy nhất) |

---

## 1. Cài đặt

### 1.1 Chỗ sửa và chỗ cài

- **Chỉ sửa trong repo** `D:\Installer\tranthangminh.github.io\products\Plugins\Maya Tools\`. Không sửa trong Documents.
  - `MayaTools\`: cây tool, cài vào `<maya>\scripts\MayaTools`. Dùng chung cho mọi bản Maya.
  - `maya_YEAR\scripts\`: HS Tool và các tool Python của team. Cài vào `<maya>\<năm>\scripts`.
  - `maya_YEAR\prefs\`: shelf, hotkey, marking menu, userPrefs. Cài vào `<maya>\<năm>\prefs`. Marking menu: Maya mới ghi thêm cờ `-header`, `-visible` mà 2018 / 2019 không có (cả menu lỗi), `_install_paths.ps1` bỏ các dòng đó khi cài (12/12).
- `<maya>` = `MAYA_APP_DIR` nếu có, không thì `<Documents>\maya` (Documents trên OneDrive cũng được).
- `<năm>` = mọi bản Maya: các thư mục năm đã có, cộng các bản cài trong Program Files.

| Tool | Loại | Nằm ở | Mở bằng |
|---|---|---|---|
| **MAX Collections** | MEL, tự viết | `maya/scripts/MayaTools/MAX_Collections/` | Shelf → `Max_Collections.mel` |
| **UV Max Power** (trước là MAX UV Groups) | MEL + Python, tự viết | `maya/scripts/MayaTools/MAX_Collections/UVMaxPower/` | Nút UV Max Power ở tab UV > Tools (ô thứ 2, sau UV Toolkit) → `UVMaxPower.mel` |
| **HS Tool** | Python, của team | `maya/<năm>/scripts/` (`HardSurface_Tool`, `Check_Tools`, `Model_Tools`, `Mirror_Tools`, `Normal_Tools`, `UV_Tools`, `BakeSet_Tools`) | Nút HS Tool cuối panel MAX Collections → `ToolsAroundTheWorld/HSTool_Run.py` → `HardSurfaceTool.GUI()` |

### 1.2 Các file bat

| File | Làm gì |
|---|---|
| `Install.bat` | Menu: 1 MayaTools, 2 scripts, 3 prefs (đóng Maya trước), 4 tất cả. Hoặc `/tools`, `/scripts`, `/prefs`, `/allscripts`, `/all`. Tham số thứ 2 là thư mục maya giả để test (không kiểm Maya, không pause; `MAXINSTALL_TEST_RUNNING=1` giả Maya đang mở) |
| `Install maya tools by max.bat` | `Install.bat /tools`. **Sửa xong MayaTools là chạy file này** để Maya nhận |
| `Install all scripts.bat` | `Install.bat /allscripts`: MayaTools + scripts + chỉ `prefs\shelves` |
| `Drag this into Maya to Install.mel` | Kéo vào viewport Maya: cài MayaTools và thêm nút vào shelf đang mở. Nguồn: `MayaTools` cạnh file, rồi `U:/minhtran/MayaTools`, rồi `U:/minhtran/MAX_Collections/MayaTools`. Biết chỗ của mình nhờ `whatIs`. Giữ `ShortcutMaster\Data` |
| `Pack Maya Tools zip.bat` | Nén `maya_YEAR` + `MayaTools` + `Drag this into Maya to Install.mel` + `Install all scripts.bat` (kèm `Install.bat`, `_install_paths.ps1` mà nó gọi) thành `Plugins\Maya Tools.zip`, đè zip cũ (bản cũ vào `%TEMP%\MayaToolsZip_backup`). Bỏ `__pycache__`, `.pyc`, `ShortcutMaster\Data` |
| `Fix SVG icons.bat` | Chuyển SVG còn khối `<style>` sang thuộc tính trên từng nét (mục 2) |
| `maya_YEAR\scripts\Fix HS tool.bat` | Vá HS Tool lấy từ server (mục 5) |

- MayaTools được mirror (file cũ của tool bị xoá, bỏ `__pycache__`; riêng `MAX_Collections\ShortcutMaster\Data` ở chỗ cài không bị đụng, loại bằng `/XD` đường dẫn đầy đủ phía đích). scripts / prefs chép gộp; phần sắp bị thay được backup vào `<năm>\_install_backup\<ngày_giờ>\<phần>`.
- **Chỉ prefs cần đóng Maya**, vì Maya ghi lại prefs khi thoát. `/prefs` khi Maya mở thì dừng; `/all` thì bỏ qua prefs và nhắc.
- Shelves cài khi Maya đang mở: lúc thoát, Maya lưu shelf đang nạp đè lên shelf vừa cài. Nên chạy lúc Maya đóng.
- **Đường dẫn trong prefs**: Maya ghi đường dẫn đầy đủ vào file nó lưu, VD icon shelf `C:/Users/Max/OneDrive/Documents/maya/...`. Sau khi chép `prefs` hoặc `prefs\shelves`, `Install.bat` gọi `_install_paths.ps1` sửa các file `.mel` vừa chép:
  - `<ổ>:/Users/<ai cũng được>/[OneDrive.../]Documents/maya` → thư mục maya của máy đang cài;
  - `maya/20xx/` → năm đang cài.
  - Dòng cài in thêm `(paths set to this PC: N lines ...)`. Vì vậy shelf luôn cài qua bat, không chép tay.

## 2. Chạy được mọi bản Maya

Một tool phải chạy trên **2018, 2019** (máy công ty: Python 2.7, Qt 5.6, user `ext.minh.tran`, Documents thường) **và 2027** (máy nhà: Documents trên OneDrive).

### 2.1 Đường dẫn

Không bao giờ tự ghép `~/Documents/...`. Luôn hỏi Maya, không cần biến thư mục riêng:
- MEL: `internalVar -uad` → `.../maya/`
- Python: `cmds.internalVar(userScriptDir=True)` → `.../maya/<năm>/scripts/`; `userPrefDir`, `userAppDir`.

### 2.2 Các bẫy đã gặp

| Bẫy | Cách làm đúng |
|---|---|
| Qt 5.6 (2018/2019) bỏ qua khối `<style>` mà Illustrator ghi vào SVG: icon đen hoặc trống | Illustrator: Export As → SVG → Styling: **Presentation Attributes**. Quên thì chạy `Fix SVG icons.bat` (bản cũ vào `%TEMP%\FixSVG_<ngày_giờ>`) |
| ``trunc(`timerX ...` / $n)`` báo `Invalid call to "trunc"` (cả 2018 lẫn 2027) | Gán kết quả backtick vào biến có kiểu trước rồi mới đưa vào hàm toán |
| `workspaceControl -minimumHeight` không có trong 2018 | Cờ không chắc thì hỏi `help <lệnh>` trước, như `StartToolCMD` |
| OpenMaya 2.0 `MItMesh*.next()` trên 2019 trở về trước cần 1 tham số | Hàm `_step(it)` trong `UVMaxPower_MeshData.py` |
| 2018/2019 không có numpy | Code numpy phải có đường lui. Info / Result của UV Max Power (15/12): Coverage, + Padding, Gap tính bằng Python thường trong `SelectionInfo_Measure.py` (`_coverage_py` lưới 512 = ô 4 px ở map 2048, lệch numpy vài phần mười %; `_gap_stats_py` cùng số với `gap_stats`), chậm hơn (257 shell: 1.8 s so với 0.2 s) |
| `listRelatives` không có `-f` / `-pa` trả tên trơn: object trùng tên báo `More than one object matches name` | Luôn `fullPath=True` hoặc `pa=True` |
| Maya ghi đường dẫn đầy đủ vào shelf / userPrefs | `_install_paths.ps1` sửa lúc cài (mục 1.2) |
| Vị trí đọc bằng OpenMaya (`MFnMesh.getPoint`) luôn là cm, còn `cmds.xform` / `move` hiểu theo Working Unit: máy để m thì đỉnh văng xa 100 lần (Loop Rebuild 2019, 04/12) | Đổi trước khi ghi: `om.MDistance.internalToUI(x)` (như `_set_pos` của Loop Rebuild); test cả unit cm / m / mm / in |
| File có `unicode_literals` gọi `cmds.<lệnh>(**kw)`: Python 2 (2018–2020) báo `Invalid flag ''` vì tên cờ là unicode (Shortcut Master 2019, 04/12) | Tên cờ trong dict phải là `str('tên')`; gọi cờ trực tiếp (`k=...`) thì không sao |

### 2.3 Kiểm trên máy nhà

mayapy 2018 (thay cho 2019) với `MAYA_APP_DIR` trỏ vào thư mục maya giả do `Install.bat /tools <thư mục giả>` tạo, để không đụng Documents. Đối chiếu cờ lệnh với `help`, source từng file MEL, chạy lệnh Python trên mesh mẫu, rồi so với mayapy 2027.

## 3. MAX Collections

### 3.1 Luồng chạy

```
Shelf ─► Max_Collections.mel               (launcher, chỉ source lib)
           ├─ MAX_CollectionsLib.mel: chỉ proc + MAX_LoadPartsCMD() source các file con
           │    (UI, từng tab <Tab>Cmd + <Tab>UI: Setup, Model, Bake, UV (+ UVMaya2018Fix và UVMaxPower/Texel/Texel_Maya2018Fix khi < 2019, UVMaxPower/UVChecker), Proj,
           │     GhostStory_Replay_HS_22/_PROJ_Ghost_CMD), rồi mở tool nếu MAX_ShouldOpenCMD()
           └─ MAX_CheckUpdateAndStartCMD()
                ├─ đọc SYS_Version.mel local và trên U: (như dữ liệu, 1 lần mỗi phiên)
                │    └─ server mới hơn → hỏi update → UpdateMaxCollectionCMD(1) → evalDeferred mở lại
                └─ StartToolCMD() ─► workspaceControl "MAX_Collections"
                                        -uiScript: chưa có thì source lib, rồi MAXCollectionsUI()
MAXCollectionsUI()                         (MAX_Collections_UI.mel)
   ├─ source Theme (màu) + Widgets
   ├─ menu bar: File / Others / Error Fix / Backup (chỉ user minhtran)
   ├─ tabLayout chính: Setup · Model · UV · Bake · Proj, mỗi tab một proc qua MAX_TabUICMD
   │     (tab lỗi thì warning rồi dựng tab sau); mỗi tab = phần cố định + tabLayout con
   ├─ hàng cuối: HS Tool · Save & Bakeup · mở _mayaBakeup
   │     Save & Bakeup đỏ khi quá 10 phút chưa bakeup (MAX_BakeupReminder*CMD, kiểm ở SelectionChanged)
   └─ MAXCollectionsLoadCMD(): nạp trạng thái từng bước qua MAX_TryStepCMD (bước lỗi chỉ warning)
```

- **Chạy riêng từng file**: mọi file thành phần dán vào Script Editor cũng mở tool (`MAX_ShouldOpenCMD`: không batch, không đang nạp `$gMAX_PartsLoading`, không lúc Maya restore panel). `_PROJ_Ghost_UI.mel` chỉ dựng sub tab khi `$gMAX_GhostUIBuilding` = 1.

### 3.2 Sub tab

| Tab chính | Phần cố định | tabLayout con | Sub tab |
|---|---|---|---|
| Setup | Auto Save / Undo | `MAX_SetupSubTabs` | Start · Attribute Editor · HUD (Start > Background Color, 13/12: 3 chế độ Maya Default / Solid / Gradient, 3 trang chồng trong `formLayout -h 64 SETUP_BGPagesFL`, hiện 1 trang bằng `layout -vis`; chế độ trong optionVar `MAX_BGMode`, sai với viewport thì theo viewport; `SETUP_BGShowCMD` vẽ lại; ô gradient mặc định của trang Maya Default dùng `MAXUVC_SwatchIcon` kiểu 3 = gradient trên xuống; 12 ô trang Gradient (khối 4×2 màu đơn sắc + khối 2×2 cặp màu, `SETUP_BGGradientPreset` 0–7 / 8–11) là `button` thường như Solid, tô bằng style sheet Qt không viền (`SETUP_GradientButtonLook`), vì nút icon luôn vẽ hình nhỏ hơn ô 2px) |
| Model | | (không có, 13/12) | 4 nhóm thu gọn Modify Object · Tools · Ari Tools (cgjishu) · Misc Actions (optionVar `MAX_ModelCollapsed_*`, Ari Tools giữ `MAX_ToolsAriCollapsed`) |
| Bake | | (không có) | 3 nhóm thu gọn Tools · LNB · LODs (optionVar `MAX_BakeCollapsed_*`) |
| UV | | (không có, 13/12) | 4 nhóm thu gọn Tools · Select by Type · Unfold · Snap and Pivot (optionVar `MAX_UVCollapsed_*`; 13/12: Tools cùng cấu trúc Model > Tools (mỗi hàng 1 `formLayout` + `maxFormLayout -columns 3 -responsive 72`, nút `-h 70 iconAndTextVertical`, divider 20px giữa các hàng): hàng 1 UV Toolkit, UV Max Power, UV Checker; hàng 2 UV Set List, Flatten Model by UV. Bỏ nhóm UV Toolkit, nền xanh, UV Gridding, Delete Edge Preserve Border (file vẫn ở `Ari_Cgjishu.net`), Polyraven (file vẫn ở `ToolsAroundTheWorld`). Bake > Tools (Swap Tool, Assign Textures) cũng cấu trúc đó; Transform chuyển sang UV Max Power > Texel, 11/12; Align sang UV Max Power > Layout, 12/12) |
| Proj | Server Location + Refresh | `MAX_ProjSubTabs` | Amazon · EA Respawn · Ghost Story |

**Thêm sub tab:**
1. Trong `MAX_<Tab>TabUI` (`MAX_Collections_<Tab>UI.mel`), chèn `columnLayout -adj 1;` + nội dung + `setParent ..;` **trước** dòng `setParent ..; //end sub tabs`.
2. Thêm nhãn vào mảng của `MAX_SubTabEndCMD` đúng thứ tự. Dấu `&` viết `&&`.

`MAX_SubTabChangedCMD` lưu tab đang mở vào optionVar `MAX_SubTab_<tên>`.

**Nhóm thu gọn (Model, UV, Bake):** `MAX_CollapseFrameCMD(nhãn, optionVar, màu header)` trong `MAX_CollectionsLib.mel` tạo `frameLayout -cll 1` và bên trong một `columnLayout -adj 1` (frameLayout trống tự chừa 7px giữa các hàng, column thì 0, divider `separator -h 20` đúng 20px), nhớ đóng/mở bằng optionVar (1 = đang đóng). Thêm nhóm: gọi proc này, nội dung, rồi `setParent ..; setParent ..;` (column, rồi frame). Model / UV xoá optionVar `MAX_SubTab_MAX_ModelSubTabs` / `MAX_SubTab_MAX_UVSubTabs` cũ lúc dựng.

### 3.3 Bố cục

- tabLayout chính `-scr 1 -cr 1 -mcw 275`. Đừng bỏ `-cr`, mất nó là tab đứng cứng 275px.
- Header nhóm: `frameLayout -l "Tên" -bgc $gMAX_header<Tab>[0..2];` đóng bằng `setParent ..;`. Vạch ngăn: `separator -h 20 -style "in";`.
- **Hàng nút chia đều:** nút chỉ đặt `-h`, không `-w`; nhiều hàng để chung một form (proc tự xuống hàng, khe 1px).
  ```mel
  string $myRow = `formLayout`;
      iconTextButton -h 40 ...;  button -h 40 ...;  button -h 40 ...;
  setParent ..; maxFormLayout($myRow, "-columns 3");
  ```
- **Lưới tự thêm cột:** `maxFormLayout($myGrid, "-columns 3 -responsive 88");` (ô tối thiểu 88px). Không dùng `gridLayout -columnsResizable` hay `flowLayout`. `formLayout` dùng thang 100, đừng đổi `-numberOfDivisions`.
- **Không dùng** `rowColumnLayout -nc` với `-rh` / `-rat` / `-rs` (từng làm UI dừng hẳn).
- **Icon vector:** `MayaTools/icons/*.svg`, gọi bằng `-i (\`internalVar -uad\` + "scripts/MayaTools/icons/<tên>.svg")`, khung 48×32 cho hàng đầu tab Model.

### 3.4 MAX Widgets

`MAX_Collections_Widgets.mel` + `.py`. Control luôn tạo bằng lệnh gốc của Maya; proc `max<Lệnh>` chỉ thêm tính năng sau. Python lỗi thì control vẫn chạy, chỉ thiếu phần thêm.

```mel
string $b = `iconTextButton -h 56 -l "Freeze" -rpt 1 -c "..."`;
maxIconTextButton($b, "-repeatCorner 1 -cornerColor cActive -cornerSize 8");
```

| Proc | Tuỳ chọn |
|---|---|
| `maxIconTextButton` | `-repeatCorner auto/1/0`, `-cornerColor <token>`, `-cornerIcon <file>` (tên file trong `icons/`, hoặc đường dẫn có `/` tính từ thư mục MayaTools, không khoảng trắng; mặc định `repeat-last.png`, `none` hoặc file không có = tam giác), `-cornerSize <px>`, `-textColor <token>/white/default`, `-bgColor <token>` |
| `maxButton` | Như trên, phải ghi `-repeatCorner 1` |
| `maxFormLayout` | `-columns N`, `-responsive <px>` |
| `maxTabLayout` | `-tabHeight <px>` (đang dùng 24) |
| `maxColumnLayout` | `-topStrip <token>`, `-stripHeight <px>` |
| `maxCanvas` | `-color <token>` |
| `maxMarkRepeatButtons($root)` | Gắn góc cho mọi `iconTextButton -rpt 1`; `MAXCollectionsUI` gọi ở cuối |

Widget mới: proc `max<LệnhMaya>(string $ctrl, string $opts)` trong `.mel`, phần Qt trong `.py`. Sửa `.py` xong chỉ cần mở lại tool (tự reload theo giờ sửa). Tên cũ `MAX_EqualColumnsCMD` / `MAX_ResponsiveGridCMD` vẫn gọi được.

### 3.5 File

**Lõi**

| File | Vai trò |
|---|---|
| `Max_Collections.mel` | Launcher. Shelf, installer, bản cũ đều source file này: **không đổi tên** |
| `MAX_CollectionsLib.mel` | Start, update, chạy file Python, helper dữ liệu, `MAXCollectionsLoadCMD`, sub tab, `MAX_TryStepCMD`, `ScenePath` / `ShortName` / `FileNameMa`..., `MAX_LoadPartsCMD` |
| `MAX_Collections_UI.mel` | Khung panel, menu, tab chính, thanh Save & Bakeup + bộ nhắc |
| `MAX_Collections_<Tab>UI.mel` | Giao diện từng tab (Setup, Model, Bake, UV, Proj) |
| `MAX_Collections_<Tab>Cmd.mel` | Lệnh của nút từng tab (Setup, Model, Bake, UV) |
| `MAX_Collections_Theme.mel` | `MAX_ThemeInitCMD()`: token màu, xem `THEME.md` |
| `MAX_Collections_Widgets.mel / .py` | MAX Widgets (3.4) |
| `MAX_Collections_UVMaya2018Fix.mel` | Ghi đè `texStraightenUVs`. **Chỉ** source khi Maya < 2019; khi đó lib cũng source `UVMaxPower/Texel/Texel_Maya2018Fix.mel` (`texCalculateTexelDensity`, 11/12) |

**Project:** `GhostStory_Replay_HS_22/` (`_PROJ_Ghost_CMD.mel`, `_PROJ_Ghost_UI.mel`, `PROJ_GhostStory_Check.py`), `PROJ_GhostStoryPath.mel`, `EARespawn_R5_HS/*.py` (cần mạng virtuosgames), `AmazonGames_Irvine-Double Helix_HS_Pilot/AMAZON_InputMetrics.mel`.

**Script cho nút** (source là chạy): `Combine.mel`, `Detach.mel`, `Clone.mel`, `Separate.mel` (marking menu, 16/12: `MAX_SeparateCMD` tách từng mesh đang chọn, bỏ mesh 1 phần, chọn kết quả, 1 undo), `SETUP_SaveNBakeUpCMD.mel`, `Screenshot.mel`, `SETUP_ScreenshotCMD.mel`, `HowToUseCMD.mel`, `HowToUse.html`.

**Normal Check (`MAX_Collections/NormalCheck/`, 16/12):** nút ở Bake > Tools, `MAX_RunPythonModuleCMD` gọi `max_normal_check.open_normal_check()`; dán riêng file `.py` nào cũng mở cửa sổ. 4 file, tên đều bắt đầu `max_normal_check_` (thư mục phẳng, đưa vào `sys.path`): `max_normal_check.py` (cửa sổ, `run_check`), `_find.py` (các kiểu kiểm, dữ liệu thuần, không Maya), `_mesh.py` (đọc mesh bằng `maya.api.OpenMaya`: tam giác UV, cạnh mềm trong shell + 2 đường chéo của quad, hard edge trong shell; tìm map trong material), `_image.py` (đọc map bằng `MImage`, hàng từ dưới lên như UV; ghi PNG bằng `zlib`). Icon `normal-check.png` vẽ bằng script. Cách tính từng loại ghi đầu `max_normal_check_find.py`. Không numpy: mask shell vẽ bằng gán slice `bytearray` / `array`, lọc pixel nghi lỗi bằng `translate` + AND số nguyên lớn + `find` (chạy trong C), vòng lặp Python chỉ chạm pixel / cạnh nghi lỗi. `MImage.resize` lấy mẫu gần nhất (không trung bình) nên luôn kiểm ở độ phân giải gốc. Maya 2027 `MImage` nhân alpha vào màu: có alpha < 255 thì đọc lại bằng Qt (`_qt_load`). Dòng kết quả chọn vertex: `near_vertices` (Tilt / Spot) lấy vertex của các face dưới vùng lỗi có UV cách pixel lỗi tối đa `max(4, map / 256)` px, không có thì vertex gần tâm nhất (`face_uv` của `read_mesh` cho biết vertex nằm đâu trên map). UV Editor: `show_in_uv_editor` / `clear_uv_editor` (ảnh tên `MAXNC_uv_<giờ>.png` trong `internalVar -userTmpDir`, xoá bản cũ mỗi lần nạp; nhớ `imageNumber` / `imageDisplay` cũ để Clear trả lại); `draw_marks` vẽ các chỗ lỗi lên bản map nhỏ.

**UV Checker (`MAX_Collections/UVMaxPower/UVChecker/`, 09/12; 11/12 chuyển vào UV Max Power, thành cửa sổ riêng):** một file `UVChecker.mel`, proc `MAXUVC_*`. MAX Collections (nút UV Checker cả hàng ở UV > Tools; nút Texel Density đã bỏ 11/12) và UV Max Power (tab Texel) đều source file này và gọi `MAXUVC_Open`; dán riêng cũng mở cửa sổ. `checker/` là texture (từ HS Tool), `icons/` là ảnh cận cảnh 40 px cho nút. Mở cửa sổ thì `MAXUVC_FixPath` trỏ texture của scene cũ (thư mục cũ) sang thư mục mới, không vào undo. Cửa sổ luôn mở rộng 280px (`windowPref -e -w 280`, giữ vị trí): lưới icon theo bề ngang, đã rộng thì đòi rộng mãi.

**Maya Checker (13/12, khung thứ 2 của cửa sổ, `MAXUVC_MayaUI`):** checker có sẵn của UV Editor (`textureWindow -displayCheckered`). Setting nằm trong optionVar của chính Maya (`tvChecker*`, như cửa sổ Checker Map Options; `performTextureViewCheckerMapOptions 2` tạo chúng lần đầu), nên cửa sổ đó và nút trên toolbar UV Editor khớp với khung này; áp cho mọi `polyTexturePlacementPanel`. Size = Map size / Shell padding của UV Max Power (`MAXUVC_MayaDensity`; 2048 / 8 = 256 → menu Size của Maya mục 8 = 2^8, số không phải 2^n → mục 11 Custom), đổi Map size / padding thì checker đang bật đổi theo (`UVMP_MapSave` → `MAXUVC_MayaFollow`). Mode: 0 = 2-Color, 1 = Multi-Color. Mẫu: 6 cặp 2 màu (đầu là xám của Maya 0.738 / 0.463), checkbox Gradient (`-cgo`) + 4 cặp gradient + ô Multi-Color (`MAXUVC_MayaPreset`). Mỗi mẫu là ô vuông 30px (`iconTextButton -style iconOnly` 32×32 trong `flowLayout -columnSpacing 4`): 2 màu chia chéo (màu 1 góc trên trái, màu 2 góc dưới phải), gradient chuyển từ góc tới góc, Multi-Color lưới 3×3. Hình là SVG vẽ lúc dựng khung từ chính bảng `MAXUVC_MayaPreset` (`MAXUVC_SwatchIcon`, ghi vào `internalVar -userTmpDir`, chỉ presentation attribute cho 2018 / 2019), không có file hình phải giữ khớp. Bản đầu dùng `canvas` dính liền: canvas là QPushButton đòi ít nhất 34px, 2 hàng đòi tới 852px làm cửa sổ không hẹp lại được; ô cố định 32px thì hàng khoảng 210px.
- Node trong scene: `MAX_UVChecker` (lambert), `_file`, `_uv`, và một `MAX_UVCheckerSG*` cho mỗi shading group cũ, nối `message` → `maxCheckerFrom`. Remove chuyển face về theo đường nối đó, rồi xoá node khi không còn ai dùng. Material cũ bị xoá giữa chừng (VD Delete Unused Nodes) thì về lambert1.
- `ls -dag` trên instance trả đường dẫn đầu tiên, `ls -ap <shape>` đưa đường dẫn đang hỏi lên đầu: xem `MAXUVC_Instance`.
- optionVar `MAXUVC_Image`, `MAXUVC_Repeat`. Repeat không vào undo.
- Heatmap texel của UV Max Power đổi material cùng kiểu (11/12): group `MAX_TexelHeatSG*` (attr `maxTexelHeat` = màu 0-12, cũng có `maxCheckerFrom`), shader `MAX_TexelHeat0`-`12`. Trả material cũ (Hide / Remove Checker, 12/12): hỏi từ mesh đang thấy (`MAXUVC_MeshesOf` theo connection của group → `MAXUVC_Pieces` → `MAXUVC_PutBack`), không dùng tên member của set (sau Combine còn history, member là `transform1.f[..]` không tồn tại, lệnh dừng giữa chừng); node bị lock thì mở lock rồi xoá; mất link về material cũ thì về lambert1 và báo tên mesh. `MAXUVC_Groups` bỏ qua group heat; bấm ảnh / Remove Checker khi heatmap bật thì gỡ heatmap trước (group checker không được nối vào group heat).

**Icon và nút shelf của Loop Rebuild / View Flatten / UV Max Power (13/12):** mỗi tool có icon 32×32 riêng trong folder của nó (`LoopRebuild/loop-rebuild.png`, `ViewFlatten/view-flatten.png`, `UVMaxPower/uv-max-power.png`, người dùng tự vẽ), nút MAX Collections dùng icon đó. Cạnh icon là file `<tên>-shelf.mel`: kéo vào viewport (hoặc source) thì thêm 1 nút vào shelf đang mở, kéo lại thì cập nhật nút cùng label (không tạo trùng).
- File tự tìm folder của nó (`whatIs` proc của nó → `os.path.dirname`), icon + code lấy từ folder đó, không ghi cứng đường dẫn; dán vào Script Editor (không có file) thì dùng folder Install cài. Maya lưu shelf bằng đường dẫn tuyệt đối lúc kéo: dời folder thì kéo lại.
- Nút Loop Rebuild / View Flatten: Python, import module từ folder đó (reload) rồi `open_*()`, như `MAX_RunPythonModuleCMD`, không cần MAX Collections. Nút UV Max Power: `source` `UVMaxPower.mel` của folder đó (các phần của tool vẫn nạp từ chỗ Install cài).
- `MAXShelf_AddButton` giống nhau ở 3 file (mỗi file phải tự chạy được một mình). Không gọi script proc của Maya (`fromNativePath`...) trong proc: lần nạp đầu proc đó chưa có, MEL báo `Invalid call`.

**View Flatten (`MAX_Collections/ViewFlatten/`, Model > Tools sau Loop Rebuild, 09/12):** ép vertex / edge / face đang chọn theo view đang dùng, như bóp lattice. 4 file: `max_view_flatten.py` (nút, cửa sổ), `_target.py` (2 đầu, đường / điểm đích), `_slide.py` (trượt), `_base.py` (view, selection, đọc mesh).
- **Squash Horizontal / Perpendicular / Vertical**: 2 đầu là 2 điểm xa nhau nhất trên màn hình, đứng yên. Điểm đi ngang / vuông góc với đường / đi dọc tới đường nối 2 đầu. Điểm trùng một đầu trên màn hình (khác độ sâu) thì lấy trung bình. Đường gần song song hướng đi thì báo dùng nút khác.
- **Squash hàng loạt (16/12)**: chỉ khi selection toàn cạnh (`picked()` trong `_base.py` đọc từng mục selection, vì Maya gộp cạnh + điểm của 1 mesh vào 1 mục) và Each edge piece bật: `edge_pieces()` (`_groups.py`, chung hàm `_join` với Multi Point) chia cụm cạnh nối nhau, mỗi cụm 1 `target()`; cụm lỗi (2 điểm, 2 đầu sai hướng) bị bỏ qua, mọi cụm lỗi thì báo lỗi. Chỉ 1 cụm thì chạy y như cũ. `along_edges(mesh, t, ids)` trượt từng cụm, điểm cụm khác vẫn tính là đang chọn; `along_surface` cắt mesh 1 lần cho mỗi đường. Dòng đếm `count_text()` chạy theo scriptJob SelectionChanged gắn với cửa sổ, trên 50000 phần tử thì chỉ đếm số lượng; nằm trong formLayout nên dòng dài không nới cửa sổ.
- **Point**: về giữa bounding box trên màn hình. Icon các nút: `squash-*.png`, `point.png` (24 px) cùng folder.
- **Multi Point** (`max_view_flatten_groups.py`): nối các điểm bằng đường ngắn nhất (cây khung nhỏ nhất), cắt ở chỗ độ dài nhảy nhiều nhất (từ 2.5 lần). Cách đều quá hoặc trên 3000 điểm thì báo nhập Group distance (scene unit, optionVar `MAXVF_groupDist`, 0 = tự tìm). Điểm chồng nhau theo độ sâu không tính vào khoảng cách.
- **Slide Edge**: theo cạnh đi ra ngoài selection, cạnh chạm đích trước đầu kia được ưu tiên, đầu hở thì kéo dài cạnh; điểm giữa nắp đi theo hướng của điểm bên cạnh. **Slide Surface**: chỗ trên mesh gần vị trí ép thẳng nhất, hết mặt thì coi như mặt đi tiếp phẳng. Point + Edge chạy như Surface.
- View chỉ cho hướng nhìn, không tính phối cảnh. optionVar `MAXVF_slide`, `MAXVF_snapAxis` (mặc định bật).

**Hold Edges (`MAX_Collections/HoldEdges/`, Model > Tools sau View Flatten, 17/12):** chặn cạnh cho highpoly. 2 file: `max_hold_edges.py` (cửa sổ bảng 5 dòng, nút, Adjust last, dòng đếm), `max_hold_edges_ops.py` (Hold, Set Length, đọc selection từng mục, Smooth preview).
- **Hold 2 / Hold 4**: `polyBevel3` chamfer off, worldSpace, offset không theo tỉ lệ: segments 2 = cạnh cách Width, segments 4 + offset 2 × Width = cạnh ở Width và 2 × Width, cạnh gốc giữ nguyên (đo thử 2018 / 2027). Width so với nửa cạnh bên ngắn nhất (cạnh chạm đầu cạnh chọn mà không được chọn), lớn hơn thì giảm; cạnh bên < 3 × offset báo mặt mỏng; đếm face không phải tứ giác trước / sau để báo.
- **Adjust last**: nhớ node bevel của lần Hold cuối; kéo = setAttr offset không undo, thả = trả về giá trị cũ rồi setAttr trong 1 undo chunk. Tắt construction history thì không có node, báo.
- **Set Length**: cạnh chọn có cả 2 đầu chạm cạnh chọn khác = cạnh đánh dấu bên giữ, còn lại là cạnh ngang. Đầu cạnh ngang nối nhau bằng cạnh không phải cạnh ngang thành 2 bên; bên giữ = bên có cạnh đánh dấu, không thì bên có hàng cạnh gập góc lớn hơn (bên 1 điểm: cạnh gắt nhất ở điểm đó, viền = 90°); chênh < 2° thì đoán và báo. Đầu kia đi dọc cạnh tới đúng Width (`move -puv`).
- optionVar `MAXHE_width0..4`, `MAXHE_flip`, `MAXHE_keepUVs` (mặc định bật). Icon `hold-edges.png` 32 px vẽ bằng script.

**Loop Rebuild (`MAX_Collections/LoopRebuild/`, Model > Tools sau Average; tên cũ Loop Count, `max_loop_count.py`, đổi 03/12):** đổi số cạnh của edge loop đang chọn và nối lại lưới xung quanh, giống Rebuild Curve của Maya nhưng cho edge loop (số cạnh, Keep Shape, Even Spacing). Gọi bằng `MAX_RunPythonModuleCMD("MAX_Collections/LoopRebuild", "max_loop_rebuild", "open_loop_rebuild()")`, chỉ dùng `maya.cmds` + `maya.api.OpenMaya` (đọc topology, không dùng iterator `next()`). Hàm chính `rebuild_loops()` (tên cũ `apply_count` vẫn gọi được). Undo chunk `MAX Loop Rebuild`, cửa sổ `MAXLoopRebuildWindow`; vị trí đỉnh ghi qua `_set_pos` (đổi cm → Working Unit, 04/12); tên control và optionVar đều prefix `MAXLR_` (đổi từ `MAXLC_` ngày 03/12, cài đặt cũ không chuyển qua, về mặc định; checkbox cài đặt của mỗi shape lưu vào optionVar cùng tên với nó).
- **File** (6 file phẳng trong 1 folder, tên đều bắt đầu `max_loop_rebuild_` để không đụng module của tool khác trong `sys.path`; mỗi file chỉ import file nằm dưới nó trong danh sách):

  | File | Nội dung |
  |---|---|
  | `max_loop_rebuild.py` | file chính: cửa sổ, cài đặt riêng từng shape, chữ cam (Qt), `open_loop_rebuild()` |
  | `max_loop_rebuild_apply.py` | `describe`, chọn chỗ cắt (`_picker`), `rebuild_loops` (nhiều lượt, 1 undo), `shift_last` |
  | `max_loop_rebuild_mesh.py` | cắt lưới: `_run_split`, Reduce, Increase, sửa ngũ giác |
  | `max_loop_rebuild_shape.py` | khớp tròn / cung, `classify`, Keep Shape (`_shape_points`), bước cuối Circle / Even Spacing |
  | `max_loop_rebuild_loops.py` | `_Topo`, đọc selection, dựng loop có thứ tự, đỉnh cố định / mirror, loop song song |
  | `max_loop_rebuild_base.py` | `CHUNK`, `MODES`, góc mặc định, số 2^x / 3·2^x / 9·2^x, rải chỗ cắt, toán vector (không dùng Maya) |

  Nút chỉ reload file chính, nên file chính reload 5 file con theo thứ tự (base → loops → shape → mesh → apply): sửa file con không cần tắt Maya. Paste riêng file chính vào Script Editor: nó tự thêm `scripts/MayaTools/MAX_Collections/LoopRebuild` vào `sys.path` rồi mở cửa sổ.
- **Giảm** (N → M, M ≥ N/2): bỏ 1 đỉnh mỗi k đỉnh. Với mỗi cạnh nan b–x: x cũng bị bỏ (loop song song, cùng số) → xoá nan, 2 quad thành 1; không thì cắt a–x, c–x rồi xoá nan → 3 tam giác chuyển tiếp; mặt đã là tam giác (quạt về tâm) chỉ xoá nan. Cuối cùng 1 lệnh `polyDelEdge -cv 1` xoá các đỉnh còn 2 cạnh.
- **Tăng** (M ≤ 2N): chèn đỉnh giữa cạnh, nối sang đỉnh mới của loop song song; phía tam giác nối tới đỉnh thứ 3 rồi xoá đường chéo nếu ghép lại thành quad (ngược đúng bước Giảm); phía quad nối tới 2 góc xa (quạt 3 tam giác); ngũ giác nối tới góc đối diện (2 quad); n-gon ≥ 6 cạnh (nắp cylinder mặc định) không cắt, chỉ thêm đỉnh. Chuỗi cắt chỉ nối qua quad giữa 2 loop song song. Vị trí chèn ưu tiên cạnh giáp tam giác, nên Giảm rồi Tăng về đúng lưới cũ.
- **Keep Shape** (cài đặt riêng của Corners / Freeform, Circle luôn bật; chỉ tác dụng khi Tăng): đỉnh mới dời lên đường cong của loop, tính từ loop trước khi cắt. Loop tròn (khớp mặt phẳng + đường tròn, lệch < 1%) → nằm đúng trên đường tròn; còn lại dùng đường cong 4 điểm `9/16(a+c) − 1/16(p+n)`; sát góc (bẻ quá góc Corner) hoặc đầu loop hở → đường cong bậc 2 qua 3 điểm phía kia, nên đoạn thẳng vẫn thẳng, góc vẫn nhọn. UV giữ chỗ lúc cắt (giữa cạnh).
- **Shape** (nhận diện từng loop mỗi khi đổi selection, theo kín / hở, không theo góc): **Circle** = loop kín khớp tròn (lệch < 1%), hoặc loop hở ≥ 4 đỉnh nằm trên **cung tròn** đi một chiều, quét ≥ 45° (`_arc`, `ARC_MIN_DEG`; chặn loop hở gần thẳng khớp vào vòng tròn rất lớn); **Corners** = mọi loop kín còn lại (có góc hoặc không, ví dụ elip / hình trứng); **Freeform** = mọi loop hở còn lại, 2 đầu luôn đứng yên. `Corner angle` (mặc định 65°) không quyết định loại nữa, chỉ quyết định đỉnh nào của Corners / Freeform là góc giữ nhọn (Corners: optionVar `MAXLR_cornerDeg`; Freeform: `MAXLR_cornerDegFreeform`; cả 2 mặc định 65; `rebuild_loops(corner_deg=dict)`, `_deg`). Freeform muốn cong trơn cả góc thì đặt góc 179. Ghi cuối mỗi dòng info: `1 loop x 20 edges (Circle)`, 1 dòng lẫn nhiều loại thì `(Circle / Corners)`. **3 nút Circle / Corners / Freeform không đổi loại nữa** mà là nút xem **cài đặt riêng** của từng shape: shape có trong selection thì nút sáng (bấm được), shape đang mở cài đặt màu `cOrange`, shape không có thì tối (`bgTertiary`, không bấm được); không chọn gì thì tối hết, vẫn hiện cài đặt đang mở. Cài đặt riêng (mỗi cái 1 optionVar cùng tên với checkbox, mặc định bật): Circle → **Even Spacing** (`MAXLR_evenCircle`); Corners → **Corner angle**, **Keep Shape** (`MAXLR_keepCorners`), **Spacing** Off / Even / Smart (`MAXLR_spaceCorners` 0 / 1 / 2, mặc định Even), **Focus** (`MAXLR_focusCorners`, mặc định 75, slider nhảy 5, ô số gõ số lẻ được, chỉ hiện với Smart); Freeform → đủ như Corners: **Corner angle** riêng, **Keep Shape** (`MAXLR_keepFreeform`), **Spacing** (`MAXLR_spacingFreeform`, mặc định Smart), **Focus** (`MAXLR_focusPctFreeform`, mặc định 75). Mỗi loop dùng cài đặt của đúng shape của nó (`rebuild_loops(keep_shape=dict, even=dict)`, `_opt`). Bảng cài đặt là 3 `columnLayout` bật / tắt `manage`, cửa sổ cao / thấp theo chênh lệch (`_panel_h`). **Even Spacing** (dời cả đỉnh cũ): Circle kín → mọi đỉnh cách đều trên đường tròn; cung hở → cách đều trên cung, 2 đầu đứng yên; Corners / Freeform → góc, 2 đầu (loop hở) và đỉnh cố định đứng yên, mỗi đoạn giữa chúng rải đều theo chiều dài đường cong (refine 4 điểm 3 lần rồi chia đều; loop kín không góc thì 1 đường cong kín từ đỉnh cố định). Keep Shape của cung hở: đỉnh mới đúng trên cung. Chọn chỗ bỏ / thêm: loop hở (Freeform, cung) và loop kín có góc chia theo đoạn giữa các đỉnh giữ (`_pick_runs`, chưa ăn Shift / offset); loop kín không góc thì đối xứng quanh đỉnh cố định. Đổi loại: xem **Đổi loại shape** bên dưới. Gõ lại đúng số cạnh đang có = chỉ bước rải đều.
- **Đỉnh cố định / mirror**: loop kín bắt đầu từ đỉnh cố định: đỉnh đang chọn (chọn kèm vertex với edge), không thì đỉnh gần đường mirror nhất. Đường mirror nằm trong mặt loop, qua tâm của chính loop, theo mặt đầu tiên cắt được loop: YZ → XY (Y up) / XZ (Z up) → mặt còn lại (object space). Bỏ / thêm đỉnh đối xứng qua đỉnh này (số chẵn giữ luôn đỉnh đối diện); Tăng vẫn ưu tiên cạnh giáp tam giác (Giảm rồi Tăng về lưới cũ). Loop song song dùng chung nan cố định.
- Loop song song (cùng số, nối đỉnh–đỉnh) đổi cùng chỗ cho thẳng hàng. Nút số: 2^x, 3·2^x, 9·2^x từ N/4 đến 4N; quá nửa / gấp đôi tự chạy nhiều lần trong 1 undo; số khác gõ tay được nhưng cảnh báo. Sau Giảm, đỉnh giữ lại tìm theo vị trí (`polyDelEdge -cv` có thể xoá thêm đỉnh chuyển tiếp); ngũ giác cạnh loop (Giảm / Tăng lần 2 trên chuyển tiếp) cắt thành quạt tam giác. **Shift** (`shift_last`): ngay sau 1 lần đổi (lệnh cuối vẫn là chunk của tool) thì undo nó rồi làm lại cùng số với offset + 1 (chỗ bỏ / thêm đỉnh lệch thêm 1 đỉnh), vẫn 1 undo. Cả lần đổi là 1 undo chunk `MAX Loop Rebuild`. Cắt bằng `polySplit -ip` (cạnh + tham số 0/1 = đỉnh, 0.5 = giữa cạnh); id đỉnh không đổi khi split nên tính theo cặp đỉnh, xoá gom 1 lần cuối.
- **Soft edge** (06/12): mọi đường cắt mới (tam giác chuyển tiếp, quạt, cắt giữa 2 loop song song, sửa ngũ giác) là soft edge (`_soften_new`, `polySoftEdge -a 180`). Nhận ra bằng cặp vị trí đỉnh trước / sau khi cắt (`_edge_keys`, chỉ quanh đỉnh của loop, vì mọi đường cắt đều bắt đầu ở đỉnh loop), làm trước khi Keep Shape dời đỉnh. Cạnh cũ và cạnh của chính loop giữ hard / soft như trước. 2018: sau `polySoftEdge` phải đọc lại `_Topo`, MFnMesh cũ hết hiệu lực.
- **Smart Spacing** (07/12, Corners / Freeform): `even=('smart', focus 0–0.9)`. Cùng đường cong và đỉnh đứng yên như Even, nhưng mỗi khúc tính nặng `(1 − f) + f × (độ cong / độ cong trung bình của đoạn)` rồi chia đều theo tổng đó (`_smart_weights`, `_resample(weights)`). Độ cong đo ở đỉnh thật của loop, làm mượt 2 lượt (`SMART_BLUR`, ít nhất 1 cạnh), chặn ở `SMART_MAX` = 4 lần trung bình; đoạn quay tổng dưới 30° (`SMART_FULL`) giảm Focus nên gần thẳng thì vẫn đều. Chỗ thẳng thưa nhất = 1 / (1 − f) lần Even. Focus 0 = Even. Góc quá Corner angle vẫn là góc, không dồn đỉnh.
- **Đổi loại shape** (07/12): mọi loop đang chọn cùng loại và cùng kín / cùng hở thì đổi được: kín Circle ↔ Corners, hở Circle ↔ Freeform (`_ui['can']`, `rebuild_loops(mode=...)`). Bấm nút loại chỉ chọn (info ghi "Freeform → Circle"), bấm số / OK / 0 mới áp dụng. Circle: loop kín uốn tròn như Ari Circle Vertex, loop hở uốn thành cung qua 2 đầu (`_bend_arc`, bình phương tối thiểu; dưới 10°, chữ S cân, 2 đầu trùng nhau thì không uốn + warning). Loại đã chọn giữ theo vùng chọn (`_ui['keys']`: vùng chọn trước / sau mỗi lần chạy, Undo vẫn giữ), chọn loop khác thì tự nhận diện lại. Lẫn loại: mỗi loop theo loại của nó.
- **Repeat last** (07/12): 7 nút Relative và 2 nút OK đăng ký `repeatLast` (nền `repeatLast` + icon góc, `maxButton`); G gọi `repeat_run('delta' / 'edges', n)` lên loop đang chọn, cửa sổ đóng thì theo optionVar. Lệnh tự tìm tool nên Shortcut Master ghi lại được (tên "Loop Rebuild -1").
- **Relative 0** (07/12): `delta=0` không cắt, mỗi loop giữ số cạnh, chỉ rải lại đỉnh theo Even / Smart của shape đó; Spacing Off thì warning. 13/12: nút đó ghi **Respace**, chữ cam (`_text_color`, `cOrange`), ô rộng 160 so với 100 của nút số (`widths` trong `open_loop_rebuild`) để chữ + icon repeat ở góc không bị cắt; ghi chú dưới hàng "Respace = same edge count...". Ô `± Edges` gõ 0 vẫn chạy như cũ.
- **Relative** (06/12): `rebuild_loops(delta=d)`: mỗi loop đổi từ số cạnh của chính nó (15 / 8 / 9, −1 → 14 / 7 / 8). Loop kín còn ít nhất 3 cạnh, loop hở ít nhất 1 (chạm thì warning). Đích của từng loop giữ qua các lượt bằng vị trí đỉnh cũ (`goal_at`, đỉnh cũ không bị dời lúc cắt). Không báo "số không đẹp". Shift dùng lại `delta`.
- **Không có xem trước** (03/12): bấm nút số / gõ Edges + Enter là sửa thẳng, mỗi lần 1 undo; bấm tiếp thì tính từ loop hiện tại (20 → 10 → 5). Đã bỏ Apply, ô Offset, Commit, Revert.
- **Cửa sổ** (từ trên xuống): dòng info · Reduce | Increase · `Edges [ô số] [OK] [Shift]` (Enter hoặc OK = đổi sang số đó, kể cả số không "đẹp") · vạch chia · Relative (7 nút bằng nhau `−3 −2 −1 0 +1 +2 +3`, dòng ghi chú về 0 bên dưới) · `± Edges [ô số] [OK]` (gõ bước tuỳ ý, cả số âm; 0 = chỉ rải lại đỉnh) · header **Settings** (07/12, thay vạch chia; phần trên không có header) · 3 nút shape · cài đặt riêng của shape đang mở · link More products (`PRODUCTS`, không có dấu / cuối: có thì 404). Dựng sẵn mọi control lúc mở (6 nút mỗi cột Reduce | Increase, lưới 3 cột; dãy 2^x / 3·2^x / 9·2^x trong N/4..N và N..4N không bao giờ quá 6 số), xếp bằng `formLayout` theo phần trăm (helper `_form_rows`, khe 1px), form đặt chiều cao cố định nên cửa sổ không bị cắt dưới. 2 cột Reduce | Increase cách nhau `COL_GAP` = 20px, giữa có vạch dọc (`separator` đứng, gắn ở giữa). Lưới số và hàng 3 nút shape dùng `formLayout -nd 300` (1/6 và 1/3 ra số nguyên; 100 phần thì thành 17/16/17%), mỗi nút trừ cùng số px (offset âm / dương bù khe 1px và khe giữa 10px) nên 6 nút rộng bằng nhau. Dòng info là HTML (13px, số cạnh đậm màu `cOrange`, mỗi cỡ loop một dòng kèm shape); đổi số dòng thì text và cửa sổ cao thêm / bớt đúng phần chênh. Nút 12 / 16 / 24 / 32: **chữ màu `cOrange`**, nền thường (Maya `button` không có cờ màu chữ → lấy QWidget qua `MQtUtil.findControl` + shiboken6 / shiboken2, đổi palette ButtonText / WindowText / Text; không lấy được Qt thì nền cam như cũ). Nhiều loop khác số cạnh: nút số tính theo số cạnh nhiều loop có nhất (hoà lấy số lớn), mỗi loop tự lên / xuống số đó.

**Shortcut Master (`MAX_Collections/ShortcutMaster/`, nút "Hotkey Memory" ở Model > Tools sau Assign Textures, thêm 04/12):** lưu thao tác Maya vào phím tắt tuỳ ý. Gọi bằng `MAX_RunPythonModuleCMD("MAX_Collections/ShortcutMaster", "max_shortcut_master", "open_shortcut_master()")`. Cửa sổ `MAXShortcutMasterWindow`, control prefix `MAXSM_`, undo chunk `MAX Shortcut Master`. Giao diện tiếng Anh.
- **Chỉ chạy khi cửa sổ mở, chỉ phím của tab đang mở.** Mở cửa sổ / đổi tab / đổi phím / đổi lệnh: `activate()` làm lại từ đầu: lưu bộ phím đang dùng vào optionVar `MAXSM_prevHotkeySet`, tạo bản copy `MAX_ShortcutMaster` (`hotkeySet -source`) làm current, mỗi dòng có phím + lệnh được 1 nameCommand `MAXSM_key<i>` (MEL `python("... max_sm_run.run(i)")`: hotkey luôn chạy nameCommand như MEL, `-sourceType python` bị bỏ qua) gán `hotkey -k ... -releaseName ""` (xoá cả lệnh nhả phím cũ, như marking menu của W). Dòng chưa có lệnh không gán, phím Maya giữ nguyên. `run(i)` đọc dòng lúc bấm, nên sửa lệnh trong bảng là phím chạy lệnh mới.
- **Gán phím lỗi** thì dòng trên hiện chữ đỏ `cRed` "N key(s) not set: <phím>: <lỗi>" (`STATE['key_errors']`), không im lặng ra 0 phím. Cờ của `cmds.hotkey(**kw)` là `str` (Python 2, mục 2.2).
- **ON / OFF** (góc phải dòng trên, xanh `cGreen` / đỏ `cRed`): OFF thì `deactivate()`, Maya có lại phím của mình mà cửa sổ vẫn mở; ON thì `activate()` lại. Mỗi lần mở cửa sổ là ON.
- **Bề ngang:** dòng trạng thái (số phím + tên tab đậm `cOrange`) và ghi chú (2 dòng) tự xuống hàng (`ww`), không đòi rộng cửa sổ. Bảng chỉnh qua Qt (`_layout`, gọi lại sau mỗi lần điền vì Maya có thể giãn cột): cột Key vừa chữ "Key" hoặc phím dài nhất của tab, Name 140px (kéo tay được), Command `Stretch`, chữ dài cắt "…" + tooltip đủ chữ; tắt cuộn ngang, size policy ngang `Ignored`, nên ghi thao tác dài không làm cửa sổ rộng ra.
- **Trả phím:** đóng cửa sổ (job `uiDeleted`) → `deactivate()`: bộ cũ làm current, xoá `MAX_ShortcutMaster`, xoá mọi nameCommand `MAXSM_key*`, kill job thoát. Thoát Maya lúc cửa sổ mở: job `quitApplication` (hàm `max_sm_on_quit`, tìm lại qua `scriptJob -listJobs`). Crash: `MAX_ModelTabUI` gọi `guard()` (trong `catch`, bỏ qua lúc batch), còn set / nameCommand của tool mà cửa sổ không mở thì trả.
- **Record:** chọn dòng → bấm → làm thao tác trong Maya; job `RecentCommandChanged` (gắn cửa sổ) lấy `repeatLast -q -commandList / -commandNameList` (phần tử đầu = mới nhất, như Edit > Repeat), bỏ lệnh của tool và callback Python (`<function ... at 0x...>`), hiện live trong dòng (● trước tên). **Set** lưu lệnh + tên, **Cancel** bỏ. Nút / shelf không có tên riêng (Maya trả cả lệnh làm tên) thì rút tên gọn (`short_name`): hàm mà `MAX_RunPython...CMD` mở (`open_loop_rebuild()` → "Loop Rebuild"), không thì file script được source (`Combine.mel` → "Combine"), không thì chữ đầu của lệnh. Chỉ ghi được thứ Maya cho lặp lại (menu, shelf, hotkey, marking menu, tool), không ghi chọn object, kéo gizmo, xoay camera.
- **Phím:** mặc định 1–5 (`+ Row` lấy số trống tiếp theo 6–9, 0). **Change Key**: hộp Qt bắt phím theo virtual key Windows (Ctrl+1 vẫn là "1"). Hoặc gõ vào cột Key (`Ctrl+Shift+Q`, `F5`, `Alt+Home`, `pgup`). Tên phím theo Maya: Shift + chữ = chữ hoa (`Q`), Shift + ký tự = ký tự nó gõ ra (`!`, `<`), Shift + phím tên (F1, Home...) = cờ `-sht`. Trùng phím trong tab: Change Key hỏi đổi chỗ, gõ tay thì từ chối.
- **Lệnh:** MEL; ghi `py: ...` là Python (chạy trong `__main__`). Mỗi lần bấm là 1 undo chunk; lệnh lỗi thì warning kèm phím + tên dòng.
- **Dữ liệu:** `Data/shortcuts.json` ngay trong folder tool ở chỗ cài (`{"version", "current", "tabs": [{"name", "rows": [{"key", "ctl", "alt", "sht", "name", "cmd", "lang"}]}]}`, ASCII escape, LF, ghi qua file `.tmp`). File hỏng thì giữ lại thành `shortcuts.bad.json`, tool chạy với mặc định. Mang sang máy khác: copy folder `Data`.
- **File** (27 file phẳng, tên bắt đầu `max_sm_`, mỗi file 1 lệnh; dán bất kỳ file nào vào Script Editor cũng mở tool, batch thì không mở):

  | File | Lệnh |
  |---|---|
  | `max_shortcut_master.py` | cửa sổ, các nút, reload 26 file con theo thứ tự import |
  | `max_sm_base.py` | tên chung, dữ liệu mặc định, `make_key` / `key_label` / `key_id`, `end_recording`, `token`, `STATE` (giữ qua reload) |
  | `max_sm_load.py` / `_save.py` | đọc / ghi JSON |
  | `max_sm_activate.py` / `_deactivate.py` / `_guard.py` | bật phím tab đang mở / trả phím Maya / trả phím sau crash |
  | `max_sm_run.py` | chạy lệnh của dòng i (phím gọi) |
  | `max_sm_record_last.py` / `_start.py` / `_set.py` / `_cancel.py` | thao tác cuối / bắt đầu ghi / Set / Huỷ |
  | `max_sm_key_capture.py` / `_parse.py` / `_conflict.py` | hộp bắt phím / đọc phím gõ / trùng phím |
  | `max_sm_row_add.py` / `_remove.py` / `_edit.py` / `_key.py` | thêm / xoá / sửa tên-lệnh / đổi phím (đổi chỗ) |
  | `max_sm_tab_add.py` / `_remove.py` / `_rename.py` / `_select.py` | tab: thêm ("+") / xoá / đổi tên (chuột phải thanh tab) / mở |
  | `max_sm_ui_form.py` / `_tabs.py` / `_table.py` / `_close.py` | xếp nút theo % / thanh tab / bảng 3 cột / đóng cửa sổ |

  Lệnh dữ liệu (tab, row, record_set) chỉ sửa dữ liệu + lưu; cửa sổ gọi `activate()` sau đó, nên test được bằng mayapy. Bảng là `scriptTable` (đếm cả header: dòng dữ liệu 1..rows−1; `cellChangedCmd` chạy cả khi code ghi ô, nên lúc tool tự điền thì `STATE['filling']` cho qua), cột Command giãn theo cửa sổ (xem Bề ngang).
- **Lưu ý:** sửa Hotkey Editor của Maya lúc cửa sổ mở thì thay đổi rơi vào bộ tạm và mất khi đóng.

**Hệ thống**

| File | Vai trò |
|---|---|
| `SYS_Version.mel` | `$versionTemp = 20240411;`. **Giữ nguyên định dạng** (bản cũ source file này). Chỉ tăng khi được yêu cầu |
| `SYS_Copy.mel` | Source là copy luôn từ U: về máy (`$gSysCopyResult`). Không đổi hành vi |
| `SYS_SafeMirror.mel` | `SYS_SafeMirrorCMD(src, dest)`: copy vào `_temp`, đếm, đổi chỗ, lỗi thì rollback |
| `SYS_Backup.mel` | Menu Backup (user minhtran): mirror lên `D:/MULTIMEDIA/...` và `U:/minhtran/MAX_Collections/MayaTools` |

**Giữ nhưng không nút nào gọi:** `SETUP_ExportTemp_01-03`, `SETUP_ImportTemp_01-03`, `SETUP_FBXExportNameCMD`, `BAKE_OneClickBakeCMD`, `CurrentCameraName.py`, `CubeSphere.fbx`.

### 3.6 Thư mục khác trong `MayaTools`

| Thư mục | Nội dung |
|---|---|
| `ToolsAroundTheWorld/` | Script lấy từ nơi khác (`UnBeveled.py`, `NitroPoly.py`...; `unBevel1.54.py` giữ nhưng không nút nào gọi) và vài tool tự viết dùng chung màu (`SwapTool.mel`: 3 tab Swap Tool / Swap 2 Objects / Layer Management trong `SwapToolTabs`, nhớ tab bằng optionVar `MAX_SwapToolTab`, 16/12; `AssignTexture.mel`, `Max_ScreenshotSetUpTool.mel`), `HSTool_Run.py` |
| `ToolsAroundTheWorld/HS_ModelTools/` | Unbevel, Edge Length, Average tách từ HS Tool (`hs_unbevel.py`, `hs_edge_length.py`, `hs_average_line.py`, `HS_AriCircleVertex.mel` = AriCircleVertex bản HS đổi tên `MAXHS_*`, icon). Nút ở Model > Tools sau unBevel, gọi bằng `MAX_RunPythonModuleCMD` (import module, tên hàm không đè script khác trong `__main__`). Khác HS: tên đầy đủ (object trùng tên vẫn chạy), chỉ xoá history của mesh đang sửa (HS xoá cả scene), sửa `MVector.dot` không tồn tại ở Unbevel (Bevel Edge), không cần mở cửa sổ HS. Chỉ dùng `maya.cmds` / `maya.mel` + thư viện chuẩn (toán vector `_Vec` tự viết, không `maya.OpenMaya`) |
| `ToolsAroundTheWorld/MirrorSeam/` | Phần seam của Mirror Helper (08/12), `MirrorHelper.mel` gọi qua `MHpy`. `max_mh.py` (lệnh của các nút), `max_mh_base.py` (đọc mesh, mặt phẳng, undo), `max_mh_check.py`, `max_mh_fix.py`, `max_mh_merge.py`, `max_mh_camera.py`, `max_mh_delete.py`, `max_mh_report.py` (cửa sổ Seam check). **Merge**: mirror không gộp thì đỉnh `i` có bản mirror là `i + N`; chỉ lấy cạnh hở nằm trên mặt phẳng, gộp từng cặp, đếm lại đỉnh / cạnh / face, sai thì undo. **Kiểm mesh nguyên**: cạnh / face xuyên mặt phẳng; đầu gần hơn nhiều và trong Check range = điểm lệch, còn lại = thiếu điểm (Fix cắt thêm). **Kiểm nửa mesh**: đi theo cạnh hở dọc mặt phẳng, bỏ qua cổ áo / lỗ. **Lưu ý Maya**: poly node quên dịch chuyển dưới khoảng 1e-5 (object space), nên cặp chưa trùng được kéo ra xa, gộp, rồi đặt về; `polyCut` đẻ điểm trùng khi đi qua đỉnh có sẵn, nên face đó cắt bằng `polySplit`. Mesh có skin / deformer hoặc instance: Merge và HALF bỏ qua, có warning. |
| `Ari_Cgjishu.net/`, `Im3dJoe/` | Script mua / tải về, chỉ gọi tới, không sửa |
| `icons/` | Icon cho các nút: 7 SVG của tab Model, 14 PNG của shelf Max_Model, `repeat-last.png` (góc nút lặp, 10×10, dùng từ 13/12 thay cho `repeat-last.svg`; Loop Rebuild, View Flatten và UV Max Power có bản riêng trong thư mục của mình; `maxIconTextButton` ghép tên lúc chạy nên tìm chữ không thấy). Icon không dùng đã dọn 01/12 (bản cũ ở `Maya Tools\_icons_removed_20261201`) |
| `_Shelves/` | `shelf_Max_Model.mel` cũ (8 nút) + `LoadShelves_Max.mel`. Shelf đang dùng nằm ở `maya_YEAR\prefs\shelves` |

## 4. UV Max Power

Thư mục `MAX_Collections/UVMaxPower/` (01/12: MAX_UVGroups/ → UV_MaxPower/; 10/12: chuyển vào MAX_Collections, đổi hết tên bên trong). Proc / control / optionVar `UVMP_*`, panel `UVMaxPowerWS`, set gốc trong scene `UVMaxPower_Groups` / `UVMaxPower_Pins` / `UVMaxPower_Locks` (set con vẫn `Group_NN` / `Pin_NN` / `Lock_NN`), plugin `uvMaxPowerSetUVs`. Scene làm bằng bản trước 10/12 không đọc được group / pin / lock cũ (tool chưa public, không chuyển đổi).

### 4.1 Cấu trúc

- Gốc: `UVMaxPower.mel` (launcher), `uv-max-power.png` + `uv-max-power-shelf.mel` (icon, kéo vào viewport để thêm nút shelf; xem 3.5), `UVMaxPowerLib.mel` (cầu Python `UVMP_Python`, `UVMP_Status`, `UVMP_OptInt`, `UVMP_LoadParts`, `UVMP_ShouldOpen`), `UVMaxPower_Panel.mel` (panel `workspaceControl UVMaxPowerWS`, look chung, nút info + cửa sổ chữ `UVMP_InfoButton` / `UVMP_InfoWindow`, `UVMP_UI` dựng 5 tab), `UVMaxPower_Core.py` (cửa cho MEL, tự reload khi file đổi). Python dùng chung: `UVMaxPower_Shells.py` (đọc shell), `UVMaxPower_WriteUV.py` (ghi UV 1 bước undo), `UVMaxPower_SetUVsPlugin.py` (plugin `uvMaxPowerSetUVs`), `UVMaxPower_MeshData.py` (topology mesh / UV, selection thành mesh / face / UV, ghi UV 1 mesh).
- 5 thư mục ứng với 5 tab: `Unwrap/`, `GroupPin/`, `Layout/`, `Texel/`, `Check/` (15/12); thêm `UVChecker/` (cửa sổ riêng, MAX Collections dùng chung). Thứ tự tab: `UVMP_TabNames` (Unwrap · Texel · Group · Layout · Check; tab Group tên "Group & Pin" tới 15/12, tên cũ nhớ trong optionVar được `UVMP_SavedTab` đổi sang); code hỏi tab bằng tên (`UVMP_TabIs`, `UVMP_ShowTab`), tab đang mở nhớ bằng tên (optionVar `UVMP_TabName`; số `UVMP_Tab` của bản trước được đọc theo thứ tự cũ). File đặt tên `<Header>_<Tínhnăng>` (header = khung / phần trong tab, vd `AutoUnwrap_Mirror.py`, `StackPack_Unstack.py`), MEL và Python cùng thư mục.
- Python là package `UVMaxPower` (`MAX_Collections` nằm trong `sys.path`, `__init__.py` ở gốc và mỗi tab): `from UVMaxPower.Unwrap.AutoUnwrap_Unfold import _unfold`. Core reload tất cả theo thứ tự `_PARTS` (file chỉ import file đứng trước nó).
- File mới: đặt vào thư mục của tab, thêm vào `_PARTS` (+ hàm cửa trong core nếu MEL gọi) hoặc danh sách `UVMP_LoadParts` (MEL). Mọi file dán riêng vào Script Editor đều mở được tool.

| File | Vai trò |
|---|---|
| `Unwrap/Unwrap_Tab.mel` | Tab Unwrap: khung Auto Unwrap (3 check box, nút Auto Unwrap + nút info vuông `icons/info.svg` mở cửa sổ các step `UVMP_UnwrapStepsWindow`, chữ ở `UVMP_UnwrapStepsText`), khung Unwrap (hàng 1 Planar from Camera | Cut / Sew Toggle, check box Planar: snap to axis, hàng 2 Soften Inner Edges | Unfold Inside; 13/12: icon Maya + chữ 2 dòng qua `UVMP_ButtonIcon` (Maya thiếu icon thì giữ chữ), Cut / Sew dùng icon `CutSewUVTool.png` của Maya (13/12; trước là icon chéo `polyCutUV` + `polySewUV` vẽ bằng `UVMP_IconPair` / `icon_pair` trong `UVMaxPower_Core.py`, hàm vẫn còn, hiện không nút nào dùng)), khung Stack / Pack (icon `polyUnstackShell` / `polyStackSimilarShells` / `polyLayoutUVLarge`, chữ 2 dòng để vừa panel 300px; Unstack, Stack Similar: chỉ shell đang chọn, chọn object = cả mesh, `picked_uvs`; Pack Meshes: cả mesh), khung Straighten (13/12 nằm dưới Stack / Pack và gộp khung Keep Straight cũ: 2 nút Straighten grid shells, Straighten border (rectangle outline) icon `straighten-grid-border.svg`, Straighten Edges (tên cũ Straighten Locked) icon `straighten-edges.svg` + nút info `UVMP_KeepStepsWindow`, chữ ở `UVMP_KeepStepsText`; header Straighten Edges Options (luôn mở, không thu gọn; `frameLayout -cll 0` + `UVMP_Header`): list `UVMP_LockList` mỗi dòng 1 UV shell, Add / Remove, ô Corner angle `UVMP_KeepCornerIF`; icon svg trong `icons/` ghi màu trực tiếp, không CSS, để 2018 / 2019 đọc được). Mọi nút lặp bằng G |
| `Unwrap/AutoUnwrap_Run.mel` | `UVMP_AutoUnwrap` (14 bước, 1 undo), `UVMP_UnwrapMeshes`, progress `UVMP_UnwrapProgress` / `UVMP_UnwrapStep`, cửa sổ step |
| `Unwrap/Unwrap_Buttons.mel` | `UVMP_UnwrapCutSew`, `UVMP_UnwrapSoftenInner`, `UVMP_UnwrapPython("unfold|planar|border")` (optionVar `UVMP_PlanarSnap`) |
| `Unwrap/Straighten_Buttons.mel`, `StackPack_Buttons.mel`, `KeepStraight_Buttons.mel` | `UVMP_UnwrapStraighten(anyShape)`; `UVMP_UnwrapPack("unstack|stack|pack")` (đúng hàm của bước 12 / 10-11 / 13-14); `UVMP_Keep*` (Add / Remove / Select / Refresh / Straighten) |
| `Unwrap/AutoUnwrap_*.py` | `SewSoft` (`sew_soft`), `CloseSlits` (`close_slits`), `Unfold` (`unfold_meshes`, `_unfold_pinned`), `Mirror` (`mirror_uvs`), `Orient` (`orient_shells`) |
| `Unwrap/Straighten_GridShells.py`, `Straighten_Border.py` | `straighten_grids` (bước 5), `straighten_selected`; `straighten_border_rect` |
| `UVMaxPower_Similar.py` | 2 shell có cùng hình không (15/12), 1 chỗ cho mọi tool: `Shape` (face = danh sách UV id + vị trí), `match(a, b, scale)` ghép face theo lưới (mồi = face to nhất của A đặt lên face cùng số cạnh của B, 3 chỗ khớp nhất, đi qua cạnh chung, 2 chiều để bản mirror chồng khít vẫn nhận), mỗi UV đúng 1 UV (không nhập điểm như Match UV), rồi dời (+ scale đều) tốt nhất, sai lệch mọi UV <= `STACK_TOL` 1% khung; `mirror=True`: thử thêm A lật U / lật V (`Shape.flipped`) khi A như cũ không khớp, `Match.mirror` = "U" / "V". `in_place` = lệch hiện tại. Dùng bởi Stack Similar (bước 10 Auto Unwrap), Check Padding và tab Check (Overlap, Loose stack, Flipped) |
| `Unwrap/StackPack_StackSimilar.py`, `_Unstack.py`, `_PackMeshes.py` | `stack_similar(meshes, picked, scale, mirror)` (dùng `UVMaxPower_Similar.match`, mỗi UV đặt đúng lên UV cặp của nó; `scale` / `mirror` = checkbox "Stack Similar: scale to fit" / "mirrored too", optionVar `UVMP_StackScale` / `UVMP_StackMirror`, MEL `UVMP_StackArgs()` dùng chung cho nút và bước 10; `LAST` = UV các shell vừa chồng, `core.stack_selected` chỉ chạy bước 10 (không orient, 15/12: bước 11 xoay layout xếp tay) và trả thêm dòng 2 là các UV đó, `UVMP_UnwrapPack("stack")` chọn chúng bằng `UVMP_SelectAs`)
| `Unwrap/Unwrap_PlanarFromCamera.py`, `_UnfoldInside.py`, `_SoftenInnerEdges.py` | `planar_from_camera`, `unfold_inside`, `soften_inner_edges` |
| `Unwrap/KeepStraight_Straighten.py`, `KeepStraight_Solver.py` | `keep_add`, `keep_remove`, `keep_rows`, `straighten_locked`; bộ giải `arap` (Python thuần, không Maya / numpy) |
| `GroupPin/GroupPin_Tab.mel` | Tab Group (trước 15/12: Group & Pin; `UVMP_GroupPinTab`), khối list `UVMP_SetBlock` |
| `GroupPin/GroupPin_Sets.mel`, `.py` | Group / pin / lock (`Group_01`... dưới `UVMaxPower_Groups` / `UVMaxPower_Pins` / `UVMaxPower_Locks`), New / Add / Remove / Rename; `assign_shells`, `set_stats` |
| `GroupPin/GroupPin_SelectFollow.mel`, `.py` | Select UV as, bấm dòng list, chọn theo (`on_selection`, `refresh`), scriptJob |
| `GroupPin/AutoGroup_Overlapping.mel`, `.py` | `select_overlaps` |
| `GroupPin/GroupPin_Hotkey.mel` | Alt+Shift+G: `UVMP_ToggleAutoSelect` (runTimeCommand `UVMaxPower_ToggleAutoSelect`), `UVMP_HotkeySetup`; dòng Hotkey + cửa sổ Change (`UVMP_HotkeyRow`, `UVMP_HotkeyWindow`, `UVMP_HotkeyFind` / `UVMP_HotkeyPut`) |
| `UVMaxPower_Blocks.py` | Shell nào đi chung 1 khối (`picked_blocks`, `scope`, `move_blocks`), dùng cho Unstack / Align / Snap |
| `Layout/Layout_Tab.mel`, `Layout_Settings.mel` | Tab Layout (`UVMP_LayoutTab`): 2 tab con `UVMP_SubTabs` Manual (Snap and Align, Selection Info) / Auto (Layout settings, nút Layout, Layout Result), hỏi theo tên (`UVMP_LayoutPages`, `UVMP_LayoutPageIs`, `UVMP_ShowLayoutPage`, optionVar `UVMP_LayoutPage`); option (optionVar `UVMP_*`) |
| `Layout/Layout_Run.mel`, `Layout_Run.py` | Layout, Result; `run_layout`, bộ Smart / Maya (`u3dLayout`), `auto_grid`, `grid_params` (1 chỗ cho bộ MAX và Fit, 15/12); `UVMP_FitFree` |
| `Layout/Layout_FitFree.py` | Fit into Free Space (15/12, tìm kiếm 16/12): `fit_free` = khối đang chọn (`picked_blocks`) vào chỗ trống tile 0-1; vật cản = shell khác của mesh đang chọn + highlight (`_shown_meshes`). `_Shape`: vẽ dư (mọi ô tam giác chạm, nở `grow` ô) + chia thành hình chữ nhật. `_Tile`: cả tile 1 int (hàng y ở bit y*N, tường 1 ô + Tile padding), `free()` = `_spread(p, q)` (lũy thừa 2, cache theo trạng thái) dịch 4 lần mỗi hình chữ nhật; `find()`: thấp nhất, hoặc snug = lỗ chật nhất (`_tight` k = 2..33 cả 2 chiều, rồi hành lang 1 chiều, rồi góc). `_search`: thứ tự cố định × 2 luật, `_repair`, `_ruin` (gỡ 1-4 khối xếp lại), xáo thứ tự; lưới `auto_grid(..., 1024)` rồi lưới 1 px (`FINE_SHARE` thời gian). `_Board.kinds`: bỏ hướng xoay trùng hình. Dòng `Missed` (mặt của khối không vừa) để MEL chọn |
| `Layout/Layout_MaxRaster.py`, `_MaxSearch.py`, `_MaxTighten.py` | Bộ xếp MAX (numpy): vẽ lưới, tìm scale, mài mép, kéo sát, đo khe |
| `Layout/LayoutResult_Choices.mel`, `.py` | 5 kết quả `_CHOICES`, hình thu nhỏ `UVMP_choice_*.png`, `apply_choice`. Kết quả giữ vị trí mọi UV lúc Layout, nên `_CHOICES["written"]` nhớ UV vừa ghi (Layout / lần bấm trước); UV đã bị sửa sau đó (lệch > `CHANGED` 1e-5) thì bấm ảnh sẽ báo và bỏ hết kết quả, không trả UV cũ |
| `Layout/SelectionInfo_Measure.mel`, `.py` | Selection Info: Shells, Coverage, Padding, Gap, Texel, Outside (luôn hiện, "0" khi không có, 15/12); không numpy thì `_coverage_py` / `_gap_stats_py` |
| `Layout/Layout_Align.mel`, `.py` | Align lưới 3×3, 11 nút (chuyển từ MAX Collections, icon giữa `icons/AlignCenter.png`; 13/12: 4 góc `icons/AlignUpLeft|UpRight|BottomLeft|BottomRight.png`, action 2 cạnh `"minU maxV"`..., `align_blocks` tách theo khoảng trắng, UV lẻ chạy `alignUV` từng cạnh): `UVMP_Align(action)`, `align_blocks` |
| `Layout/Layout_MoveSnap.mel`, `.py` | Checkbox Move snaps to padding grid: `UVMP_MoveSnap` bật / tắt `move_snap_watch`, `UVMP_MoveSnapArgs`; Python `release` / `move_snap` |
| `Layout/Layout_SnapPadding.py` | Snap to Padding (`snap_padding`; nút `UVMP_SnapPaddingRow` và `UVMP_SnapPadding` ở `Layout_CheckPadding.mel`) |
| `Layout/Layout_CheckPadding.mel`, `.py` | Phần tính của Check Padding: `find_padding` (1 chỗ cho tab Check: UV gần, shell khác hình đè nhau, stack lệch), `check_padding` (câu báo cũ, test dùng): UV ở chỗ 2 khối cách nhau dưới Shell padding + `UVMP_PadCheck` (optionVar, mặc định 0); `sort_overlaps` chia shell đè nhau thành stack khít / stack lệch / khác hình. Nút đã sang tab Check (15/12), file MEL chỉ còn Snap to Padding |
| `Texel/Texel_Tab.mel` | Tab Texel (`UVMP_TexelTab`): nút UV Checker, khung Live Texel, Texel Density, Check (1 hàng: nút Select in Range (% of Base) + 2 ô số; Heatmap, chú thích) |
| `Texel/Texel_Transform.mel` | Texel Density (chuyển từ MAX Collections > UV > Transform): `UVMP_Tx*`; optionVar `MAX_Texel` (chung với bản cũ; Map size ở hàng chung đầu panel), `UVMP_TxSliderPct`, `UVMP_TxRatioA` / `B` |
| `Texel/Texel_Check.mel`, `Texel_Measure.py` | Dòng live (`texel_live`), Select in Range (`texel_select_range`), heatmap (`texel_heat` + `MAXUVC_HeatWork`), Get / Set (`texel_now`, `texel_set`); optionVar `UVMP_TexelLive`, `UVMP_TexelLo` / `UVMP_TexelHi` (0 / 80) |
| `Texel/Texel_Maya2018Fix.mel` | Ghi đè `texCalculateTexelDensity` khi Maya < 2020 (2018 / 2019: progress bar của Maya báo "Maximum value must be greater than minimum value"); cho nút Get của UV Toolkit và marking menu, MAX Collections cũng nạp file này |
| `UVChecker/UVChecker.mel` | UV Checker + Maya Checker (checker của UV Editor) + đổi material cho heatmap (xem 3.5) |
| `Check/Check_Tab.mel` | Tab Check (`UVMP_CheckTab`, 15/12): khung Clean Up (`UVMP_CleanRows`, `UVMP_CleanDelete`, `UVMP_CleanAll`, đếm `UVMP_CleanRefresh` khi tab mở / selection đổi qua `UVMP_CleanLater`), Check (Check All trên cùng; `UVMP_CheckRows` = key|nhãn|chú thích|chú thích Fix hoặc "-", dòng có Fix xếp trước rồi kẻ vạch; `UVMP_CheckSelect`, `UVMP_CheckFix` (1 chunk undo), cả hai qua `UVMP_CheckApply`; `UVMP_CheckAll`); dòng = `UVMP_CheckLine` (đèn `text -bgc`, nhãn, số `UVMP_OneLine`, Select, Fix; dòng không có Fix để trống chỗ Fix nên Select thẳng cột; Delete của Clean Up chiếm cả 2 chỗ), đèn `UVMP_CheckLight`; optionVar `UVMP_PadCheck`, `UVMP_CheckTiny` (2) |
| `Check/Check_Run.py` | `check_rows(keys, ...)` (Check All, đọc shell 1 lần), `check_select(key, ...)` (dòng `key\tcount\ttext`, câu báo, kiểu chọn uvs / shells / faces / edges / objects, component), `check_fix(key, ...)` (stacks / hard / zero: sửa, chọn lại selection cũ, check lại; cùng dạng trả về), `clean_sets(sets, do)`; mỗi check 1 hàm `_padding` ... `_uvset`, mỗi Fix 1 hàm `_fix_stacks` / `_fix_hard` / `_fix_zero` |

### 4.2 Auto Unwrap (14 bước)

Automatic Mapping → cắt UV ở hard edge → may soft edge theo kiểu cây (không khép thành ống / mặt kín) + Unfold → may khe cụt trong shell + Unfold lại → làm thẳng shell lưới → texel density → orient (góc gọn nhất, +Y lên +V) → unstack → mirror UV mesh đối xứng → stack similar (chỉ dời) → orient lại shell đã stack → pack từng mesh vào hình vuông → mọi mesh cùng texel, mỗi mesh một khối ô lưới.

- Block ở step 13–14 tính **theo mesh** (object): chọn nhiều mesh thì mỗi mesh một block; chọn 1 mesh (hoặc mesh đã combine) thì nó lấp cả ô 0-1, các mảnh bên trong chỉ được pack vuông ở step 12.
- Straighten (any shape): bề rộng cột / chiều cao hàng khớp log 50/50 giữa diện tích và kích thước ô (`GRID_FIT_SHAPE`); Unfold 1 chiều chỉ giữ khi giảm méo (`_grid_area_error`).
- **Bước 11 xoay theo chồng** (10/12): mỗi chồng (`_stacks`) xoay một góc, tính từ shell có tâm 3D lớn nhất theo x+y+z (`_centre_sum`, `_turn`). Xoay từng shell thì nửa mirror / bản sao xoay trong 3D có hướng lên khác, bị xoay thêm 180° hay 90°.
- **Unfold Inside** (10/12): Unfold3D và Legacy Unfold đều giữ UV đã ghim (`polyPinUV`), nên ghim viền shell (cạnh seam / viền mesh), unfold, rồi chỉ bỏ ghim những UV trước đó chưa ghim. Unfold3D lỗi thì Legacy Unfold `-pub 1`.
- **Planar from Camera** (10/12): `polyProjection` để tách thành shell riêng, rồi ghi lại toạ độ = vị trí world chiếu lên trục phải / lên của camera (snap giống View Flatten), scale theo căn diện tích UV cũ, đặt vào tâm box cũ. Face chưa có UV: lấy texel của phần còn lại của mesh, không có nữa thì lấp 0-1.
- **Straighten border** (10/12): viền shell lấy từ cạnh seam / viền mesh, nối thành vòng (`_border_loops`; điểm UV nằm 2 lần trên viền thì bỏ qua shell). Vòng ngoài = vòng có diện tích lớn nhất, quay về ngược chiều kim đồng hồ. 4 góc (`_corners`): 4 UV đang chọn nằm trên vòng, không thì 4 góc rẽ trái gắt nhất trong UV (so với điểm cách n/32), cách nhau ít nhất n/8. `_rectangle`: cạnh gần +U nhất nằm theo U, rộng / cao = trung bình 2 cạnh đối diện theo độ dài 3D, scale theo diện tích UV cũ, điểm rải theo độ dài cạnh 3D. Sau đó `_unfold_pinned` (chung với Unfold Inside).
- **Kept edges / Straighten Edges Options** (10/12 tên Keep Straight, thay Lock Edges; 13/12 thành khung con trong Straighten): mỗi dòng = 1 UV shell = set `Lock_NN` (root `UVMaxPower_Locks`, kind `lock` của `GroupPin_Sets.mel`) chứa **cạnh giữ thẳng + face của shell đó**. Cạnh seam có 2 bên UV; giữ bên có face trong set, nên không dính shell bên kia; lưu face vì id shell đổi khi Cut / Sew. Add chọn bên cho cạnh seam (`_sides`): đếm trên mọi cạnh đang chọn của mesh, (1) shell mà nhiều cạnh đang chọn chạm nhất (cạnh của A dính seam với B, liền hay rời nhiều đoạn: vào A; shell bên cạnh còn đang chọn không kéo cạnh sang; đếm theo từng đoạn liền nhau đã thử: đoạn rời nằm trên seam bị hoà, vào cả 2 bên, bỏ); hoà (chỉ chọn đúng đoạn seam chung) thì (2) shell của UV / face / vertex chọn kèm, (3) bên cạnh đã được Add; vẫn hoà thì lấy cả 2 bên và báo. Dòng sáng trong list không ảnh hưởng Add. **List theo selection** (`keep_lit`, `UVMP_KeepLight` gọi từ `UVMP_OnSelection`): dòng sáng khi 1 UV shell của nó được chọn trọn (`_whole_shells`: mọi face hoặc mọi UV của shell; kiểu chọn UV Shell của Maya lưu thành **face** của shell, cả 2018 và 2027); cạnh / vertex / vài face / vài UV / cả mesh không làm sáng dòng nào; bấm dòng chọn cạnh của nó và dòng giữ sáng tới khi selection đổi (`$gUVMP_Quiet`). Remove: cạnh ra khỏi dòng (chỉ các dòng đang sáng, nếu có); không chọn cạnh thì xoá dòng đang sáng; dòng hết cạnh tự xoá. `UVMP_Refresh` gọi `UVMP_KeepRefresh`.
- **Straighten Edges** (10/12, tên cũ Straighten Locked; tên hàm Python vẫn `straighten_locked`) làm theo selection (`straighten_locked(all_sets)`): mesh có cạnh đang chọn thì thẳng các cạnh đó luôn, không cần Add (bên của cạnh seam như Add); mesh khác có UV shell được chọn trọn (như dòng sáng) thì dùng cạnh đã Add của đúng shell đó; vertex / vài face / vài UV / cả mesh / không chọn gì thì không làm gì (báo). Relax và giữ thẳng **trong 1 lần giải** (`KeepStraight_Solver.arap`, ARAP: mỗi tam giác giữ hình 3D, chỉ được xoay). Đường thẳng nằm sẵn trong ẩn số: mọi điểm của 1 đường U chung 1 biến v, đường V chung 1 biến u (điểm giao thuộc cả 2), nên đường luôn thẳng nhưng được dời, điểm trượt dọc đường; pin của user giữ nguyên. Các bước: Unfold3D tự do (điểm bắt đầu) → xoay shell cho các đường nằm gần U / V (góc ×4, đường vuông góc không lệch nhau; shell có pin thì không xoay) → tách đường ở T / + và góc > **Corner angle** (3D; ô trong Straighten Edges Options, mặc định `CORNER` 60°, optionVar `UVMP_KeepCorner`, truyền vào `straighten_locked(all_sets, corner)`), đường đi thẳng qua điểm giao gộp 1 nhóm, nhóm vuông góc (trong `JOINT` 30°) thì 1 U 1 V → giải (local: góc xoay từng tam giác; global: 2 hệ tuyến tính u / v, conjugate gradient, dừng khi không điểm nào dịch quá `SETTLED`) → trả diện tích UV và tâm cũ của shell. Shell UV lật (tổng diện tích có dấu < 0, 12/12): lật ngang quanh tâm trước khi làm, xong lật lại, nên vẫn lật như cũ; UV pin về đúng số cũ. Cách xen kẽ Unfold3D + kéo thẳng đã thử: kéo thẳng ép nhánh chéo bẹp lại thay vì xoay đứng, bỏ. Thời gian (shell 1681 / 3721 UV): 2027 0.6 / 1.5 s, 2018 3.5 / 6.4 s.
- **Grid có tam giác lẻ** (10/12): `_grid_cells` trả (cells, extra): tam giác không ghép được thành ô và n-gon vào extra thay vì bỏ shell. Lưới = mảng ô liền nhau lớn nhất (`_cell_pieces`), cần ≥ `GRID_MIN_COVER` (0.6) diện tích 3D của shell. Rectangle: ô thiếu chấp nhận khi 4 góc đều thuộc face extra (quad chia quạt). UV ngoài lưới (`g["free"]`) unfold với lưới ghim (`_unfold_pinned`) ngay sau lần đặt lưới đầu và ở cuối; unfold 1 chiều chạy trên cả shell. Một code cho bước 5 và 2 nút.
- **Vùng face** (10/12): vùng chọn tách thành từng mảng nối nhau bằng cạnh UV (`_uv_pieces`, không vượt seam), mỗi mảng làm riêng. Grid: nhiều mảng cùng shell thì tâm mỗi mảng xoay quanh tâm shell theo góc snap trung bình (`g["turn"]`). `straighten_selected` / `straighten_border_rect` đọc face đang chọn (`_face_items`). Grid: `_straighten(region=...)` dựng lưới chỉ từ face trong vùng (`_shell_data(with_ids=True)`), `g["shell"]` = cả shell, phần ngoài vùng là `free` và được unfold với lưới ghim như tam giác lẻ. Border: `_border_loops(region=...)` lấy viền vùng (cạnh giữa face trong và ngoài vùng, seam, viền mesh), diện tích theo vùng, unfold cả shell với viền chữ nhật ghim.
- **Progress** (07/12): cửa sổ progress ghi step đang chạy, Esc huỷ giữa các step (`UVMP_UnwrapProgress` / `UVMP_UnwrapStep`). Thời gian từng step + tổng in ra Script Editor, dừng ở đâu thì warning ghi tên step đó. Không có cửa sổ trong batch (mayapy).
- **Unfold3D lỗi** (07/12): `u3dUnfold` có thể báo "Unfold3D process error" (mayapy 2018 lỗi với mọi mesh từ khoảng 700 face). Trước đây cả chuỗi dừng ở step 3. Giờ `_unfold` thử Unfold3D, lỗi thì dùng Legacy Unfold (`unfold`) cho mesh đó + warning; cả hai lỗi thì giữ mảnh như lúc project, vẫn chạy tiếp (step 3 `unfold_meshes`, step 4 `close_slits`).
- **Mesh dày** (07/12): stack similar so điểm bằng lưới ô `tol` (`_all_near`, trước là so mọi điểm với mọi điểm); đọc face bằng 2 mảng `getVertices` / `getAssignedUVs` (`_faces`) thay vì iterator `getUVIndex`; zip khe không còn `list.remove`; `apply_uvs` đọc polyTweakUV qua API và ghi theo dải `uvTweak[a:b]` (trước 1 getAttr + 1 setAttr mỗi UV), vẫn 1 bước undo. 160k face trên 2027: 210 s → 48 s, UV ra y như cũ.

### 4.3 Group, pin, Layout

- Group theo **face**, không theo id shell (id đổi khi cắt / may). 1 shell chỉ ở 1 group và 1 pin; New / Add / Remove đi qua `assign_shells()` (1 bước undo, xoá set rỗng).
- **Tab Group (16/12):** khung Auto Group Overlapping lên đầu (trên Groups / Pins); icon `info.png` (có ở 2018 và 2027) gọi `UVMP_AutoGroupInfo` (confirmDialog mô tả luật gộp).
- **Khối (12/12): 2 checkbox trên cùng panel là luật duy nhất** cho mọi chỗ liên quan group / pin / chồng shell: "Select + move whole Group / Pin" (`UVMP_AutoSelect`), "Select + move whole Auto Group Overlapping" (`UVMP_AutoSelectStack`; checkbox cũ "Overlapping shells move as one block" đã gộp vào đây, optionVar `UVMP_Auto` được chuyển rồi xoá). Dùng cho: chọn theo, nút Layout, Unstack, Align, Snap to Padding, Check Padding (chồng shell). MEL: `UVMP_KeepSets` / `UVMP_KeepStacks` / `UVMP_KeptSets` / `UVMP_BlockArgs` (`GroupPin_SelectFollow.mel`); Python: `picked_blocks`. Lệnh mới di chuyển shell thì nối `UVMP_BlockArgs()` vào, không tự đọc optionVar. Ngoại lệ: pin luôn đứng yên khi Layout (bộ MAX); Unstack luôn giữ khối đặt chồng cố ý (`picked_blocks(..., stacks=True)` + `_stacks`, 15/12) và luôn tách shell lỡ đè. **Auto Group Overlapping (15/12)** = `build_clusters(auto=True)`: gộp 2 shell khi (a) cùng hình (`UVMaxPower_Similar.match`) và `in_place` <= `STACK_TOL` khung, chỉ xét khi tam giác đè nhau; hoặc (b) box nằm trong box shell kia (dung sai `INSIDE_TOL` 1e-5) và mọi điểm của viền ngoài (`_outer_loop`: vòng viền có diện tích lớn nhất, đi theo cạnh biên) nằm trong viền ngoài shell kia (`_in_polygon`, trên viền cũng tính; lỗ nằm trong viền ngoài nên shell trong lỗ cũng tính), diện tích viền < `INSIDE_SMALLER` 95% shell kia. Gộp bắc cầu (union-find). `auto="overlap"` = luật cũ (tam giác đè nhau là gộp), cho phép đo: `find_padding` (khối `"overlap"`, trong mỗi khối đó chạy lại `auto=True`; shell của 2 khối cố ý khác nhau mà đè nhau = Overlap, `sort_overlaps` trong mỗi khối cố ý = Loose stack), Selection Info, báo của Snap to Padding, cặp mirror của Flipped. Lock pins bật: Unstack / Align / Snap bỏ qua khối có shell pin.
- **Alt+Shift+G** (12/12): tắt cả 2 checkbox, bấm lại thì bật như cũ (`UVMP_AutoSelectWas`), báo trên viewport / UV Editor. Gán 1 lần cho mỗi hotkey set khi mở panel (optionVar `UVMP_HotkeySets`); phím đã có lệnh khác hoặc set `Maya_Default` (khoá) thì chỉ báo. Không dùng Alt+Shift+A: Maya nào cũng gán sẵn `Fluids_DecrementFluidCenter`. Dòng "Toggle Select + Move: <phím>" dưới 2 checkbox (13/12): phím đọc thẳng từ hotkey set hiện tại (`UVMP_HotkeyFind`: chỗ cũ trong optionVar `UVMP_HotkeyAt` trước, không thấy thì dò chữ / số / F1–F12 × Ctrl / Alt; hỏi bằng `hotkey -q -alt -n "G"`, kiểu `-q -k` bị Maya từ chối), nên đổi trong Hotkey Editor cũng hiện đúng. Change mở cửa sổ Ctrl / Alt / Shift + phím (Shift chỉ với chữ cái: Maya ghi chữ hoa), Set gỡ phím cũ rồi gán (`UVMP_HotkeyPut`), phím đang có lệnh khác thì hỏi Replace.
- scriptJob khi panel mở (gắn `-parent UVMP_MainForm`): `SelectionChanged` → `on_selection`; lần chọn lại của panel tắt ghi undo bằng `undoInfo -stateWithoutFlush 0`. `Undo` / `Redo` chỉ đếm lại.
- **Shell padding** = khe giữa shell; **Tile padding** = khe tới mép 0-1 (px theo Map size).
- **Map size / Shell padding / Tile padding** (11/12): 1 hàng chung đầu panel (`UVMP_MapRow`, trên cùng panel, kẻ ngang rồi tới 2 checkbox Auto select; 1 `formLayout -h 42`: tiêu đề 16px sát ô 24px, 3 cột chia đều, kẻ ngang trên, 2 kẻ dọc giữa cột, không kẻ trước hàng tab), nguồn duy nhất cho mọi tab: đọc qua `UVMP_MapSize()` / `UVMP_Padding(0|1)` (`UVMaxPower_Panel.mel`), không tab nào có ô riêng. Map size: menu 512–8192 (`UVMP_MapSizes`), lưu optionVar `MAX_MapSize` (px; trước là ô của tab Texel), chưa có thì đọc index cũ `UVMP_MapSize` của tab Layout, số ngoài menu làm tròn (`UVMP_NearestMapSize`). Đổi Map size: padding = 1/256, 1/512 (`UVMP_MapPadding`), UV Toolkit nhận số, Live Texel / Selection Info đo lại. Padding lưu `UVMP_Padding` / `UVMP_Margin`.
- **Check Padding** (11/12; 15/12 phần đè nhau): mỗi UV viền của 1 khối (shell, hoặc các shell đè nhau) so với các cạnh viền của khối khác (khoảng cách điểm tới đoạn thẳng, lưới ô bằng cạnh trung vị, Python thuần), dưới ngưỡng thì chọn UV đó và 2 UV của cạnh kia. Dung sai 0.01px (UV float32). Shell đè nhau (không theo checkbox nữa, 15/12): cùng hình (`UVMaxPower_Similar.match`) và lệch <= 1% khung là stack; mọi cặp UV cách <= `ALIGNED_PX` 0.1px là khít (không báo), không thì báo "stack not exactly on each other" và chọn viền; khác hình hoặc bản sao lệch hơn 1% thì báo "partly overlap another shell" và chọn viền cả cụm; shell nằm trọn trong shell lớn hơn không báo (15/12, luật Auto Group Overlapping). Chỉ chọn UV vertex (Maya hiện 1 loại component một lúc). 400 shell khoảng 0.1s.
- **Tab Check** (15/12): mọi dòng theo `scope()` (selection; không chọn gì thì cả scene), Check All không đổi selection, Select của 1 dòng check lại rồi chọn (không thấy gì thì giữ selection). Đèn: đỏ = có, xanh = sạch, xám = chưa check / lỗi. Padding / Overlap / Loose stack = `find_padding` (chỉ xét các shell trong scope: chọn 1 mesh thì shell mesh khác đè lên không tính). Self-overlap: tam giác của 2 face khác nhau trong 1 shell đè nhau (`_tris_overlap`, chạm cạnh không tính), chọn face. Tiny UV: cạnh dài của box shell < N px. Zero UV: diện tích UV face < 0.001 px², cộng face không có UV (chỉ khi xét cả mesh). Flipped: tổng diện tích có dấu của shell < 0 (UV quấn ngược); shell lật nằm khít (<= 0.1 px, `match` + `in_place`) lên shell không lật cùng cụm là mirror stack, không báo. Outside: box ra ngoài 0-1, hoặc vắt qua mép tile (sàn của min và max khác nhau). Hard edge: cạnh `isEdgeSmooth` = False mà 2 face chung cạnh dùng cùng UV ở 2 đầu (không phải đường cắt UV), chọn edge. UV set: `polyUVSet -allUVSets` > 1 hoặc set hiện tại khác map1, chọn object. Fix: Loose stack = `match(..., mirror=True)` lên shell đầu của stack, ghi bằng `apply_uvs` (chỉ dời UV); Hard edge = `soften_inner(meshes, picked)` (lõi của nút Soften Inner Edges, tách ra 15/12; selection rỗng thì mọi mesh); Zero UV = `polyProjection -type Planar -md b` riêng các face đó (thành mảnh mới, shell quanh đứng yên), `_unfold_pinned`, thu nhỏ còn <= 0.9 ô nếu to hơn, tâm về (-0.5, 1.5) = ô U -1 V 1, trả face để chọn. Clean Up: không chọn gì thì xoá mọi set của loại đó (và set gốc `UVMaxPower_Groups` / `_Pins` / `_Locks` khi rỗng); có chọn thì set chỉ chứa mesh đang chọn bị xoá, set có cả mesh khác chỉ bỏ member của mesh đang chọn (`sets -rm`). Heatmap không có dòng Clean Up (xoá bằng Delete Heatmap ở tab Texel). Clean All hỏi `confirmDialog`, 1 chunk undo. Test sheet (`uv_layout_test.ma`) Check All khoảng 0.1 s.
- **Snap to Padding** (11/12): mỗi khối đang chọn (theo 2 checkbox: shell, cả group / pin, cả chồng shell) lấy bounding box, scale ngang và dọc riêng cho rộng / cao = bội số gần nhất của Shell padding px (ít nhất 1 bậc), rồi dời góc dưới trái tới vạch lưới gần nhất (lưới bước = Shell padding, tính từ UV 0; box mới đặt quanh tâm cũ rồi làm tròn, dời tối đa nửa padding) nên 4 cạnh nằm đúng vạch, như checker cùng bước. Box đã nằm đúng lưới (lệch < 0.001px) để nguyên. Không xoay; dời có thể làm 2 shell sát hơn padding: dòng lệnh báo số khối (12/12, `_too_close`), Check Padding chỉ ra chỗ; G lặp lại (`-rpt 1`); 1 bước undo (`undoInfo -openChunk`).
- **Fit into Free Space** (15/12; 16/12: xong chọn lại mọi khối đã đem xếp, dòng `Picked` của `fit_free`): tab Layout > Auto, dưới nút Layout, dùng Map size / padding / Rotate của Layout. Khối lớn trước, chỗ thấp nhất trước, giữ kích thước; không vừa thì đứng yên và báo trong Layout Result. Shell đặt sẵn trên shell to (nằm trọn trong) là 1 khối theo Auto Group Overlapping, nên muốn nhét shell mới thì để nó ngoài tile hoặc chỗ khác trước. Tìm trong Layout Time (thứ tự, lỗ chật nhất, gỡ ra xếp lại, lưới 1 px), khối không vừa được chọn. Xoay: checkbox Rotate + `UVMP_StepOM` của Layout settings (`UVMP_RotateStep`: số độ, "Free" = 0); Free → `free_rotate`: `FREE_STEP` 15° + góc `_min_area_angle` của từng khối và 3 góc vuông (`angles` theo từng khối); Layout với Free: Smart / Maya bước 15°. Ô Padding + của Layout settings (`UVMP_PadPlusIF`, optionVar `UVMP_PadPlus`, `UVMP_LayoutPadding` = Shell padding + nó, không dưới 0) dùng cho cả Layout và Fit. Chưa có Allow nudging. Giới hạn: xếp lại khít hoàn hảo nhiều khối (mỗi lỗ dư ~2 px) có thể sót 1 khối.
- **Align** (12/12): các khối đang chọn dóng theo khung của vùng chọn (trái, phải, trên, dưới, giữa U, giữa V, giữa cả hai), chỉ dời. Chọn cạnh / vertex / một phần UV của shell thì chạy `alignUV` của Maya như trước. G lặp lại.
- **Move snaps to padding grid** (12/12, mặc định tắt; 13/12 chỉ bám lúc thả): kéo tự do, lúc thả chuột (`move_snap`) góc của khung bao gần điểm lưới nhất (1 trong 4) được đưa lên lưới bước Shell padding tính từ UV 0; group / chồng shell theo 2 checkbox, vài UV lẻ thì khung của chúng. Không dùng Step Snap của `texMoveContext`: nó đếm từ chỗ shell đứng (shell lệch lưới vẫn lệch), còn kiểu tuyệt đối (`-snapComponentsRelative 0`) bóp từng UV về điểm lưới. Bản 12/12 có đặt Step Snap: số cũ trong optionVar `UVMP_MoveSnapOld` được trả lại 1 lần rồi xoá. Maya không phát `DragRelease` cho UV Editor, nên biết kéo xong nhờ tên undo `polyEditUV -u .. -v ..` (QTimer 100ms `move_snap_watch`, chỉ chạy khi checkbox bật, chuột đã nhả). 1 bước undo: `release()` (Python, không lồng trong lệnh MEL, vì Maya từ chối `undo` khi đang chạy lệnh: "Undo is temporarily unavailable") lấy vị trí sau kéo, `cmds.undo()` cú kéo, rồi ghi thẳng tới chỗ đã bám lưới (`apply_uvs`, chunk "UV Max Power move snap"). Đã nằm đúng lưới thì không làm gì, cú kéo giữ nguyên.
- **4 bộ xếp:** MAX (exact, khít nhất, giữ ghim, cần numpy), MAX (size tiers), Smart, Maya (1 lượt `u3dLayout`). Chỉ bộ MAX giữ được ghim.
- Layout theo vùng chọn: chọn object thì xếp mọi shell; chọn UV / face / shell thì chỉ các khối chạm tới. Group giữ bằng mesh tạm nối cầu mỏng, `u3dLayout`, rồi áp phép biến đổi lên UV thật; tự kiểm đè nhau, khối lỗi xếp lại bằng bao lồi (tối đa 3 lượt).
- `u3dLayout -res` là độ phân giải lưới tính, không phải cỡ texture. Không truyền `-ls`.
- Lưới bộ MAX (`auto_grid`): ô ≥ 1px, khoảng 512 ô, tối đa 1024. Mask nở hình vuông (`_dilate`).
- Coverage (Result và Info): `SelectionInfo_Measure.coverage()`, lưới 2048, chỗ đè tính 1 lần (không numpy: lưới 512, các hàng ô phủ dạng đoạn).
- 2 checkbox "Select + move whole ..." xám (`-en 0`) khi đang ở tab Unwrap (`UVMP_TopBoxesEnable`, gọi trong `UVMP_TabChanged` và lúc dựng panel), giá trị giữ nguyên; tab Unwrap vốn không chọn theo group (`UVMP_TabIs("Unwrap")` trong SelectFollow). 15/12.
- Heatmap: nút **Delete Heatmap** (`UVMP_TexelHeatHide` → `MAXUVC_HeatRemoveWork`): face về shading group cũ (`MAXUVC_PutBack`), rồi `MAXUVC_HeatWholeAgain` gán lại cả object cho mesh mà mọi face về 1 group (không instance). KHÔNG xoá `groupId` / `groupParts`: đã thử (15/12), groupId còn đang dùng bị xoá thì mesh mất shader, và xoá xong Ctrl+Z / Ctrl+Y làm crash Maya 2018 / 2027. Kiểm group đang dùng groupId qua `.message` (→ `groupNodes` của set), không phải `.groupId` (→ mesh).
- **Dòng kết quả** (Layout Result / Selection Info / Live Texel, 11/12): dòng cố định `UVMP_SlotRows` dựng 1 lần cùng tab (tên luôn hiện; slot `"Tên|Nhãn|Nhãn"` gom các dòng Python có nhãn đó, ví dụ Details, Notes), `UVMP_ShowRows` chỉ đổi chữ (`UVMP_RowText`, test được không cần UI). Không xoá / tạo lại control: trước đây xoá rồi tạo lại mỗi lần chọn, Maya tính chiều cao khung khi dòng cũ chưa mất hẳn nên khung giữ chiều cao lần trước (dư khoảng trắng hoặc dòng bị khung dưới che). Thumbnail Result: `UVMP_ChoicesFL` dựng sẵn, ẩn bằng `-manage 0`. Mỗi dòng 1 hàng cao 18, không đo gì. **Không dùng `-ww 1`** cho các dòng này: đo trong Maya 2027 thấy ô chữ tự xuống dòng báo chiều cao cần ở bề ngang nhỏ nhất (`-w 60`: 30–45px cho dòng 18px) và layout của Maya làm khung cao theo đó (khung 151px cho 78px chữ). Thay bằng `UVMP_OneLine` → `core.one_line_labels`: tắt xuống dòng, chính sách bề ngang Ignored (chữ dài bị cắt ở mép, không làm panel rộng), đặt 1 lần lúc tạo, không đo lại khi kéo panel. Áp cho giá trị các dòng, chú thích màu, dòng mô tả Selection Info. Layout của Maya đặt chiều cao control cố định, không hỏi Qt chữ xuống dòng cần cao bao nhiêu; bản trước đo bằng Qt mỗi lần đổi bề ngang (`fit_rows`, đã xoá) nên dòng nhảy, chữ màu (HTML) đo sai thành khoảng trống lớn. Giờ Python viết giá trị ngắn (khoảng 30 ký tự), giá trị vẫn `-ww 1` để không bao giờ làm panel rộng ra (chữ không xuống dòng làm tab cuộn ngang), chữ đủ ở tooltip. `Error` không hiện trong dòng: nút bấm báo warning ở dòng lệnh; `Note` chữ xám ngắn; `Warning` tên màu cam.
- Đổi heuristic bộ MAX: `orders()` / `_mutate` (search), `_place` (raster), `auto_grid()`, hằng `STEPS`, `POLISH_*`, `VARIANT_SHARE`, `TOGETHER`. `Layout_MaxRaster.DEBUG = True` để in từng lượt.

### 4.4 Texel (11/12)

- Texel = sqrt(diện tích UV / diện tích 3D world) × Map Size, px/cm (đơn vị trong của Maya), tính trên **cả shell** selection chạm tới (object: mọi shell), giống Selection Info, và giống Get của Maya khi chọn trọn shell.
- `_Mesh` đọc mỗi mesh 1 lần (`getVertices`, `getAssignedUVs`, `getUvShellsIds`), diện tích từng face theo quạt tam giác; có numpy (2022+) thì tính theo mảng, 2018 / 2019 vòng lặp Python (2 cách ra cùng số). Đo khi Maya rảnh (`UVMP_TexelLater`, như Selection Info), chỉ khi tab Texel đang mở. Thời gian: 53k face 0.26 s (2018) / 0.13 s (2027); 200k face 0.9 / 0.6 s. Quá `LIVE_MAX_FACES` (100k không numpy, 300k có numpy) thì chờ bấm Measure.
- 13 dải màu theo % của Base (`_bucket`, 12/12: mốc 10% nằm giữa dải): 0 = dưới 5% (đen, 13/12), 1 = 5–15% (màu 10%, tím) ... 9 = 85–95% (màu 90%) ... 11 = 105–115%, 12 = từ 115% (đỏ); đúng x5 thì tính lên trên. Một bảng màu duy nhất `MAXUVC_HeatHex` (UVChecker.mel): shader heat (đổi sang linear khi bật color management, để viewport ra đúng màu bảng), chú thích `UVMP_TexelLegend` (13/12: `formLayout` 13 cột chia đều `UVMP_Row`, hàng trên ô màu `text -bgc` cao 12, hàng dưới số % font `smallPlainLabelFont` cao 14, `UVMP_OneLine` để không làm panel rộng; panel 300px mỗi cột khoảng 20px, "115+" cần 22px nên có thể hụt 1px mép phải) và số Texel / vs Base (Python đọc qua `mel.eval`). Live Texel: Texel, vs Base, Size, Range cuối (từ 2 shell). Select in Range vẫn theo đúng số gõ.
- Equalize đã bỏ (11/12). Set / Scale / Ratio Scale gói chung 1 undo với lần tô lại heatmap (`UVMP_TexelAfter`). Biên dải màu và 2 đầu Range nới `PCT_EPS` = 0,001% vì UV của Maya là float32 (scale đúng 85% đo ra 84,9999%).
- **Texel Density** (gọn lại 12/12): Base Texel + Get (đo rồi lưu luôn; gõ số cũng tự lưu), lưới 2 cột 10–50% / 60–100% mỗi dòng Set + Scale, 1 hàng slider 5–200% bước 5 (ô bên cạnh gõ tay được). Get / Scale đo trên face đang chọn (`texel_now`), Set scale từng shell quanh tâm box của nó (`texel_set`); không gọi `texGet` / `texSetTexelDensity` của Maya (progress bar lỗi ở 2018 / 2019; 2027 tính theo đơn vị scene). Scale / Ratio Scale: `UVMP_TxScaleBy` = `polyEditUV -pu -pv -su -sv` trên UV của vùng chọn, đúng lệnh Scale của UV Toolkit, nhưng không ghi vào ô nào của Toolkit và không cần mở UV Editor (11/12); tâm = pivot của tool UV move / rotate / scale nếu đang bật, không thì tâm khung UV của cả vùng chọn (mọi object 1 khối).
- Đọc Map size bằng số thứ tự item (`optionMenu -q -sl`), không ép chữ thành số: `(int)"2048"` in warning mỗi lần đọc (12/12).

## 5. HS Tool (code của team)

- Không sửa trên server được. Lấy bản mới về `maya_YEAR\scripts\` rồi cài, sau đó chạy `Fix HS tool.bat`:
  - bấm đúp: vá mọi `<maya>\<năm>\scripts` có `HardSurface_Tool`;
  - kéo thả một thư mục `scripts` vào: vá thư mục đó. Maya mở vẫn chạy được.
- `Fix HS tool.ps1`: mỗi chỗ vá là 1 quy tắc; vá rồi thì bỏ qua, không thấy code gốc thì báo và bỏ qua. File đổi được backup vào `<năm>\_install_backup\<ngày_giờ>\scripts`, `.pyc` cũ bị xoá.
- Các chỗ vá:
  - đường dẫn `expanduser("~") + "/maya/..."` → `cmds.internalVar` (8 file);
  - `current_user` bằng `getpass`;
  - `_maxfix_server_ok` (helper v2): gõ thử cổng 445 của server trong luồng riêng, chờ tối đa 2 s (Windows tự chờ 20–43 s mới báo đường mạng thiếu; ở nhà `virtuosgames.com` trỏ tới 6 địa chỉ web công cộng). Kết quả cất trong `sys` nên `HSTool_Run.py` reload module vẫn nhớ, cả phiên Maya chỉ chờ 1 lần. Bản cũ (v1) được nâng lên; bản HS đã sửa tay (có sẵn try / except) được gắn thêm dòng kiểm nhanh trước file version và file setting;
  - không có server: bỏ qua kiểm version, file setting dùng màu mặc định; Update / Document / Change user command / Library / Help Image Camera thì báo rồi bỏ qua;
  - Update All Maya chép vào các thư mục năm đang có.
- Lỗi đã biết trong HS Tool (không sửa code server): Average báo `More than one object matches name` khi scene có object trùng tên; Unbevel (All Edge), Bevel + / − và Average xoá history của cả scene. Dùng bản tách ở MAX Collections > Model > Tools (mục 3.6) thì không bị.

## 6. Dữ liệu và server

| Loại | Chỗ lưu |
|---|---|
| Màu giao diện | Viết trong `MAX_Collections_Theme.mel` (không còn optionVar `MAX_FrameColor*`) |
| Texture prefix / suffix | optionVar `MAX_Prefix*`, `MAX_Suffix*`, `MAX_RemoveName` |
| Sub tab đang mở | optionVar `MAX_SubTab_<tên>` |
| Nhóm thu gọn đang đóng | optionVar `MAX_ModelCollapsed_*`, `MAX_ToolsAriCollapsed`, `MAX_UVCollapsed_*`, `MAX_BakeCollapsed_*` |
| Map Size, Texel | optionVar `MAX_MapSize` (hàng chung đầu UV Max Power), `MAX_Texel` (UV Max Power > Texel) |
| Cỡ ảnh Screenshot | optionVar `MAX_imagePreset` |
| Path theo scene | `maya/scripts/FileInformation/ServerPath_<scene>.txt`, `GHOST_<scene>.txt` (`key=value`, đọc như dữ liệu) |
| Backup scene | `<thư mục scene>/_mayaBakeup/<scene>_(0001).ma`, tối đa 9999 |
| Ảnh | `<scene>/_screenshot/`, `RD_<scene>_NN.png`, `<scene>.png` |
| FBX | `<scene>/BakeFBX/`, `<scene>/Export/` |
| HS Tool | `%TEMP%/HardSurfaceTool_Setting.json`, `HardSurfaceTool_ImportExportFile.json` |

**Global MEL:** prefix `$gMAX_` (dùng chung với `SwapTool`, `AssignTexture`, `Max_ScreenshotSetUpTool`), chỉ khai báo kiểu ở một file. Ngoại lệ giữ tên: `$gSysCopyResult`, `$gMainProgressBar`.

| Server | Dùng cho |
|---|---|
| `U:/minhtran/MAX_Collections/MayaTools` | Nguồn update và đích backup của MAX Collections |
| `U:/minhtran/MAX_Collections/Projects/...` | Scale_Ref, colorID table, metrics |
| `//virtuosgames.com/geh/TOOLS/...` | HS Tool, Python env của Respawn và Ghost Story |

Không có mạng công ty: MAX Collections bỏ qua update (chỉ chậm lần mở đầu), HS Tool dùng màu mặc định, nút cần server báo riêng, tool vẫn mở.

## 7. Quy tắc khi sửa

- Quy tắc code: `D:\Installer\Rules for AI\_RULE-maya-mel.md`.
- Lib chỉ chứa proc, cộng dòng nạp ở cuối. File con chỉ chứa proc, cộng dòng chạy riêng ở cuối. Code chạy ngay khi source thì để ở launcher hoặc script cho nút.
- Tên file: `<Tool>_<Phần>.mel`; UV Max Power: `<Header>_<Tínhnăng>.mel` / `.py` trong thư mục tab. Launcher và Lib giữ tên (shelf, installer, layout dock gọi đúng tên). File con mới thì thêm vào `MAX_LoadPartsCMD` / `UVMP_LoadParts` (Python: `_PARTS` trong `UVMaxPower_Core.py`).
- Sửa giao diện tab → `<Tab>UI.mel`; sửa lệnh nút → `<Tab>Cmd.mel` (UV Max Power: `<Tab>_Tab.mel`, `<Header>_Buttons.mel`).
- Không tự tăng `SYS_Version.mel`.
- **Ghi docs:**
  - CHANGELOG: dưới `## [Unreleased]` → `### <ngày>` → `#### <thay đổi>`, 1–3 dòng: sửa gì, vì sao.
  - TEST-CHECKLIST: thêm ô vào đúng mục tính năng, kèm ngày `(30/11)`.
  - README: sửa đúng mục; lịch sử để ở CHANGELOG.
- Phải test trong Maya trước khi bấm Backup (Backup mirror lên U:, máy khác nhận đúng bản đó).
- Đóng gói `Maya Tools.zip`: tạo zip mới, không dùng update archive (giữ cả file đã xoá), không bật "xoá file sau khi nén".
