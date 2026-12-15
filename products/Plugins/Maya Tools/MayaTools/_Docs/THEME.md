# Màu của MayaTools (token)

Toàn bộ màu giao diện lấy từ một chỗ duy nhất: `MAX_Collections/MAX_Collections_Theme.mel` → `MAX_ThemeInitCMD()`. Tên biến đặt theo `D:/Installer/Rules for AI/theme.css`, dạng `$gMAX_<token>`.

> **Ngoại lệ đã duyệt (27/11/2026):** bảng màu 7 sắc cộng màu active là của riêng MayaTools, không lấy theo `--c-*` của theme.css. MayaTools cũng không dùng `accent-primary` / `accent-subtle`: nút bấm dùng thẳng các màu trong bảng.

## Cách dùng
```mel
global proc MyToolUI(){
    eval("source \"" + `internalVar -uad` + "scripts/MayaTools/MAX_Collections/MAX_Collections_Theme.mel\""); MAX_ThemeInitCMD();
    global float $gMAX_cOrange[];
    iconTextButton -l "Do it" -bgc $gMAX_cOrange[0] $gMAX_cOrange[1] $gMAX_cOrange[2];
}
```
- Proc nào có thể được mở riêng (cửa sổ tool, UI chính) thì phải source file theme và gọi `MAX_ThemeInitCMD()` trước. Proc nào chạy sau khi UI đã mở thì chỉ cần khai báo `global float`.
- Tool chạy riêng được (Mirror Helper, Pivot & Transform, Swap Tool, Rename, Assign Textures, Screenshot Set Up Tool, UV MaxPower) chỉ source theme khi file có (`filetest -f`), rồi `if (size($gMAX_x) < 3) $gMAX_x = {...};` (08/12). Đổi giá trị token nào thì sửa luôn số dự phòng trong các tool đó, và `_token('x', ...)` của Loop Rebuild / Mirror Helper, `token('x', ...)` của Shortcut Master.
- Proc nào dùng token thì proc đó phải khai báo `global float $gMAX_<token>[];`.
- **Cấm viết số `-bgc` thẳng vào code**, trừ các màu dữ liệu ở mục cuối.

## Token

| Token | Hex | MEL | Nguồn | Dùng cho |
|---|---|---|---|---|
| `bgPrimary` | #191919 | 0.098 0.098 0.098 | theme.css | Ô path, text box, helpLine |
| `bgSecondary` | #222222 | 0.133 0.133 0.133 | theme.css | Nền vùng phụ (Setup Mesh, Settings...) |
| `bgTertiary` | #343434 | 0.204 0.204 0.204 | theme.css | Header nhóm (Working Unit, Camera...), header frame HowToUse / Screenshot Set Up, nhãn Maps / Prefix / Suffix của Assign Textures |
| `bgControl` | #5d5d5d | 0.365 0.365 0.365 | MayaTools | Nút thường (màu nút mặc định của Maya, nên nút không set `-bgc` cũng cùng màu) |
| `repeatLast` | #505050 | 0.314 0.314 0.314 | MayaTools | Nền nút có `-rpt 1` (sáng hơn nền panel, tối hơn nút thường), kèm icon repeat-last góc dưới trái. Trong panel do `maxMarkRepeatButtons` tô |
| `cRed` | #e9595c | 0.914 0.349 0.361 | MayaTools | Lỗi, OFF, xoá (Auto Save OFF, Undo OFF, Errors found, Delete), nút Save & Bakeup khi quá 10 phút chưa bakeup; UV Max Power tab Check: đèn đỏ (còn / có lỗi); nút Clean All xanh như Check All từ 16/12 |
| `cRedOrange` | #d6806d | 0.839 0.502 0.427 | MayaTools | Tool FX (để sẵn, chưa có nút nào dùng) |
| `cOrange` | #db9456 | 0.859 0.580 0.337 | MayaTools | Tool Model (nút Store/Get của SwapTool) |
| `cYellow` | #bfb23a | 0.749 0.698 0.227 | MayaTools | Cảnh báo |
| `cGreen` | #5fad88 | 0.373 0.678 0.533 | MayaTools | Tool UV (Get/Scale texel, nút Assign Textures; UV Toolkit, UV Max Power ở tab UV không còn nền màu từ 13/12), trạng thái OK/ON, **trục Y** (nút Axis) |
| `cCyan` | #48aab5 | 0.282 0.667 0.710 | MayaTools | Tool chung: HS Tool, Checking Tool |
| `cBlue` | #7895cf | 0.471 0.584 0.812 | MayaTools | Thông tin, nút Capture, suffix (AssignTexture), **trục Z** (nút Axis) |
| `cPurple` | #ae9dd9 | 0.682 0.616 0.851 | MayaTools | Màu phụ |
| `cActive` | #5285a6 | 0.322 0.522 0.651 | MayaTools | Đang chọn / đang bật: Working Unit đang dùng, toggle ON ở Attribute Editor, Main Obj, view đang chọn, chế độ Background Color đang chọn, Layout Result đang dùng (UV Max Power) |
| `c*Bg` | | xem `MAX_Collections_Theme.mel` | MayaTools | Màu trộn 20% vào nền panel #464646 (giống `--c-*-bg`): `cRedBg` OFF / path không tìm thấy, `cGreenBg` / `cBlueBg` radio Y / Z của Bake Pivot, `cCyanBg` toggle tuỳ chọn, `cYellowBg` ô gợi ý (ghi chú Pivot & Transform); `cRedBg` / `cGreenBg` / `cBlueBg` cũng là nút trục X / Y / Z của Mirror Helper, Pivot & Transform; `cGreenBg` / `cBlueBg` ô prefix / suffix của Assign Textures |
| `headerSetup` | #505661 | = `cBlueBg` (13/12, trước = `bgTertiary` #343434; thanh màu dưới tab Setup = `cBlue`) | MayaTools | Header nhóm tab Setup; khung cửa sổ Screenshot |
| `headerModel` | | = `cOrangeBg` | MayaTools | Header nhóm tab Model (Advance Setting); khung cửa sổ Rename, Mirror Helper, Pivot & Transform, Swap Tool |
| `headerBake` | | = `cRedOrangeBg` | MayaTools | Header nhóm tab Bake (Tools, LNB) |
| `headerUV` | | = `cGreenBg` | MayaTools | Header nhóm tab UV (Tools, Select by Type, Unfold, Align and Snap); khung cửa sổ Assign Textures |
| `headerProj` | | = `cPurpleBg` | MayaTools | Header nhóm tab Proj (Color ID Table) |
| `repeatCorner` | #999999 | 0.6 0.6 0.6 | MayaTools | Tam giác góc **dưới trái** của nút Repeat Last (`maxIconTextButton -repeatCorner`). Nút lặp có màu riêng (trục X / Y / Z) giữ màu, chỉ thêm icon góc: `maxMarkRepeatCorners($window)` |
| `folder` | #9e7c2e | 0.620 0.486 0.180 | giữ nguyên | Nút mở thư mục |
| `colorMgmtOn` / `colorMgmtOff` | | 0.282 0.667 0.710 / 0.741 ×3 | giữ nguyên | Nút Color Management |

## Nền panel
Panel giữ nền mặc định của Maya (#444). Ngày 27/11 đã thử đổi toàn bộ nền theo bộ bg (nền #191919, card #222 cho mỗi nhóm), nhưng nhìn lởm chởm nên đã gỡ bỏ. Phần thanh tab, menu, thanh cuộn không đổi màu được bằng MEL, nên đặt cạnh nền tối không khớp.

## Đổi từ biến cũ (27/11/2026)

| Cũ | Mới |
|---|---|
| `$gMAX_coNor` | `bgControl` |
| `$gMAX_coFol` | `folder` |
| `$gMAX_coAct` | `cActive` |
| `$gMAX_coGre` | Tab UV: `cGreen`. Checking Tool (Proj, Ghost): `cCyan` |
| `$gMAX_RepLastButColor` | `repeatLast` (cùng màu 0.6 như cũ) |
| `$gMAX_FrameColor` | `bgTertiary` (không còn đọc optionVar `MAX_FrameColor*`) |
| `$gMAX_coRed` | Đã xoá |

## Màu giữ nguyên số (dữ liệu, không phải màu giao diện)
- Các ô màu nền viewport và preset gradient (tab Setup > Background Color: `SETUP_BGMayaColors`, `SETUP_BGGradientPreset` trong `MAX_Collections_SetupCmd.mel`), nền mặc định của Maya.
- Nút **Change BG color**, **Top**, **Bot**: mang màu nền viewport hiện tại (`SETUP_BGShowCMD`). Nút chế độ đang dùng (Maya Default / Solid / Gradient) nền `cGreen`, 2 nút kia `bgControl`.
- Bảng **Color ID** của Amazon (cloth / leather / metal / wood / tbdA / tbdB).
- Màu nằm trong chuỗi lệnh callback (`-c "... -bgc ..."`), ví dụ các ô vị trí `+` trong cửa sổ Screenshot. Chuỗi chạy ở global scope nên không dùng biến được. Còn lại `.5 .8 .5` / `.1 .1 .1` trong `Screenshot.mel`.
