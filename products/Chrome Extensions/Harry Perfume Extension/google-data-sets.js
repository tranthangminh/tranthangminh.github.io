// ==========================================================================
// GOOGLE-DATA-SETS.JS - Apps Script của file Data Sets, tab "Master Data" (danh mục Nước Hoa + Văn mẫu),
// deploy làm Web App (PRODUCTS_API_URL)
// HÀM DOGET() ÁNH XẠ THEO TÊN CỘT CHUẨN TỪ HÀNG TIÊU ĐỀ (HÀNG 2; hàng 1 là nhóm cột / ghi chú, dữ liệu từ hàng 3)
// Tên trường trả về cho extension giữ nguyên (vd cột "brand_n_name" -> trường "name")
// Xuân / Hạ / Thu / Đông / Ngày / Đêm lấy từ cột tag (mùa_Xuân, ngày_Đêm...), không đọc cột riêng
// BỔ SUNG CỘT GIÁ VỐN: giavonfull1..10, giavontest1..10, giavon5ml, giavon10ml, giavon20ml
// BỔ SUNG 3 CỘT ĐĂNG WEB: tag, SKU, ALT
// 10 Ô FULLBOX / TESTER: dungtich + giafull + tonkhofull + giavonfull + giatester + giavontest 1..10 (sheet chưa có cột thì trả về "")
// ==========================================================================

var SHEET_NAME = "Master Data";
var HEADER_ROW = 2;

// Tên tiêu đề so khớp: bỏ khoảng trắng thừa, không phân biệt hoa thường, chuẩn hóa dấu tiếng Việt (NFC)
function headerKey_(v) {
  return String(v || "").normalize("NFC").replace(/\s+/g, " ").trim().toLowerCase();
}

// Mùa / thời điểm trong cột tag: "..., mùa_Đông, ngày_Đêm" -> { dong: "Đông", dem: "Đêm" } (thiếu thì "")
var SEASON_TAGS = {
  "mùa_xuân": ["xuan", "Xuân"],
  "mùa_hạ":   ["ha",   "Hạ"],
  "mùa_thu":  ["thu",  "Thu"],
  "mùa_đông": ["dong", "Đông"],
  "ngày_ngày": ["ngay", "Ngày"],
  "ngày_đêm": ["dem",  "Đêm"]
};

function seasonsFromTag_(tag) {
  var out = { xuan: "", ha: "", thu: "", dong: "", ngay: "", dem: "" };
  var parts = String(tag || "").split(/[,;\n]/);
  for (var i = 0; i < parts.length; i++) {
    var hit = SEASON_TAGS[headerKey_(parts[i]).replace(/\s+/g, "")];
    if (hit) out[hit[0]] = hit[1];
  }
  return out;
}

function doGet(e) {
  try {
    var sheet = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(SHEET_NAME);
    if (!sheet) {
      return ContentService.createTextOutput(JSON.stringify({ error: "Không tìm thấy tab " + SHEET_NAME }))
             .setMimeType(ContentService.MimeType.JSON);
    }
    
    var lastRow = sheet.getLastRow();
    var lastCol = sheet.getLastColumn();
    if (lastRow <= HEADER_ROW || lastCol < 1) {
      return ContentService.createTextOutput(JSON.stringify([]))
             .setMimeType(ContentService.MimeType.JSON);
    }
    
    // 1. Đọc Hàng Tiêu Đề (hàng 2) để tạo bản đồ tên cột (không phân biệt hoa thường). Trùng tên thì lấy cột đầu tiên
    var headers = sheet.getRange(HEADER_ROW, 1, 1, lastCol).getDisplayValues()[0];
    var colMap = {};
    for (var c = 0; c < headers.length; c++) {
      var hName = headerKey_(headers[c]);
      if (hName && colMap[hName] === undefined) {
        colMap[hName] = c;
      }
    }
    
    // 2. Bảng khớp nối Key Extension -> Tên Tiêu Đề Cột chuẩn trên Google Sheet
    //    (tên tiêu đề không phân biệt hoa thường; sheet chưa có cột thì trả về "")
    var FIELD_MAP = {
      // Tin nhanh
      nhom:            "nhom",
      tieu_de:         "tieu_de",
      anh:             "anh",
      noi_dung:        "noi_dung",

      // Sản phẩm Nước hoa (tên đầy đủ "Hãng - Tên nồng độ" ở cột brand_n_name, trường trả về vẫn là "name")
      name:            "brand_n_name",
      img:             "img",
      sex:             "sex",
      quocgia:         "quocgia",
      namramat:        "namramat",
      tenrutgon:       "tenrutgon",
      doluuhuong:      "doluuhuong",
      dotoahuong:      "dotoahuong",
      muituongtu:      "muituongtu",
      huongchinh:      "huongchinh",
      huongdau:        "huongdau",
      huonggiua:       "huonggiua",
      huongcuoi:       "huongcuoi",

      // Dữ liệu Fragrantica (Mini Tool .Tìm ID Fragrantica hiện ở hàng trên mỗi ô). Tiêu đề sheet dạng snake_case.
      // namramat đọc ở phần Sản phẩm Nước hoa
      fragrantica_id:     "fragrantica_id",
      main_accords:       "main_accords",
      collections:        "collections",
      love:               "love",
      like:               "like",
      ok:                 "ok",
      dislike:            "dislike",
      hate:               "hate",
      winter:             "winter",
      spring:             "spring",
      summer:             "summer",
      fall:               "fall",
      day:                "day",
      night:              "night",
      very_weak:          "very_weak",
      weak:               "weak",
      moderate_longevity: "moderate_longevity",
      long_lasting:       "long_lasting",
      eternal:            "eternal",
      intimate:           "intimate",
      moderate_sillage:   "moderate_sillage",
      strong:             "strong",
      enormous:           "enormous",
      top_notes_en:       "top_notes_en",
      middle_notes_en:    "middle_notes_en",
      base_notes_en:      "base_notes_en",
      main_note_en:       "main_note_en",

      // Thông tin đăng web (Mini Tool "Cập nhật thông tin Sản phẩm"): Tags, Mã SKU (dùng chung cho Mã vạch), Chú thích ảnh
      tag:             "tag",
      sku:             "SKU",
      alt:             "ALT",

      // Mẫu văn bản tư vấn & Khuyến mãi
      text_mau_tu_van: "text_mau_tu_van",
      text_freeship:   "text_freeship",
      text_tang5ml:    "text_tang5ml",

      // Chương trình Khuyến mãi Đơn hàng
      sales_promotion: "sales_promotion",
      discount_rate:   "discount_rate",
      sale_type:       "sale_type",
      
      // Fullbox 1..10
      dungtich1:       "dungtich1",
      dungtich2:       "dungtich2",
      dungtich3:       "dungtich3",
      dungtich4:       "dungtich4",
      dungtich5:       "dungtich5",
      dungtich6:       "dungtich6",
      dungtich7:       "dungtich7",
      dungtich8:       "dungtich8",
      dungtich9:       "dungtich9",
      dungtich10:      "dungtich10",

      giafull1:        "giafull1",
      giafull2:        "giafull2",
      giafull3:        "giafull3",
      giafull4:        "giafull4",
      giafull5:        "giafull5",
      giafull6:        "giafull6",
      giafull7:        "giafull7",
      giafull8:        "giafull8",
      giafull9:        "giafull9",
      giafull10:       "giafull10",

      // Giá vốn Fullbox 1..10
      giavonfull1:     "giavonfull1",
      giavonfull2:     "giavonfull2",
      giavonfull3:     "giavonfull3",
      giavonfull4:     "giavonfull4",
      giavonfull5:     "giavonfull5",
      giavonfull6:     "giavonfull6",
      giavonfull7:     "giavonfull7",
      giavonfull8:     "giavonfull8",
      giavonfull9:     "giavonfull9",
      giavonfull10:    "giavonfull10",
      
      tonkhofull1:     "tonkhofull1",
      tonkhofull2:     "tonkhofull2",
      tonkhofull3:     "tonkhofull3",
      tonkhofull4:     "tonkhofull4",
      tonkhofull5:     "tonkhofull5",
      tonkhofull6:     "tonkhofull6",
      tonkhofull7:     "tonkhofull7",
      tonkhofull8:     "tonkhofull8",
      tonkhofull9:     "tonkhofull9",
      tonkhofull10:    "tonkhofull10",

      // Tester 1..10
      giatester1:      "giatester1",
      giatester2:      "giatester2",
      giatester3:      "giatester3",
      giatester4:      "giatester4",
      giatester5:      "giatester5",
      giatester6:      "giatester6",
      giatester7:      "giatester7",
      giatester8:      "giatester8",
      giatester9:      "giatester9",
      giatester10:     "giatester10",

      // Giá vốn Tester 1..10
      giavontest1:     "giavontest1",
      giavontest2:     "giavontest2",
      giavontest3:     "giavontest3",
      giavontest4:     "giavontest4",
      giavontest5:     "giavontest5",
      giavontest6:     "giavontest6",
      giavontest7:     "giavontest7",
      giavontest8:     "giavontest8",
      giavontest9:     "giavontest9",
      giavontest10:    "giavontest10",
      
      // Chiết
      gia5ml:          "gia5ml",
      gia10ml:         "gia10ml",
      gia20ml:         "gia20ml",

      // Giá vốn Chiết
      giavon5ml:       "giavon5ml",
      giavon10ml:      "giavon10ml",
      giavon20ml:      "giavon20ml",
      
      // Gốc 1..5
      dungtichgoc1:    "dungtichgoc1",
      dungtichgoc2:    "dungtichgoc2",
      dungtichgoc3:    "dungtichgoc3",
      dungtichgoc4:    "dungtichgoc4",
      dungtichgoc5:    "dungtichgoc5",

      giagoc1:         "giagoc1",
      giagoc2:         "giagoc2",
      giagoc3:         "giagoc3",
      giagoc4:         "giagoc4",
      giagoc5:         "giagoc5",

      tonkhogoc1:      "tonkhogoc1",
      tonkhogoc2:      "tonkhogoc2",
      tonkhogoc3:      "tonkhogoc3",
      tonkhogoc4:      "tonkhogoc4",
      tonkhogoc5:      "tonkhogoc5"

      // Xuân / Hạ / Thu / Đông / Ngày / Đêm: lấy từ cột tag (seasonsFromTag_), xem bước 3
    };

    // Vị trí cột của từng trường
    var fieldIdx = {};
    for (var key in FIELD_MAP) {
      var names = [].concat(FIELD_MAP[key]);
      fieldIdx[key] = undefined;
      for (var n = 0; n < names.length; n++) {
        var found = colMap[headerKey_(names[n])];
        if (found !== undefined) { fieldIdx[key] = found; break; }
      }
    }
    var cellOf = function (row, key) {
      var idx = fieldIdx[key];
      return (idx !== undefined && idx < row.length) ? row[idx] : "";
    };
    
    // 3. Đọc dữ liệu từ hàng 3 (ngay dưới tiêu đề) đến hết
    var dataValues = sheet.getRange(HEADER_ROW + 1, 1, lastRow - HEADER_ROW, lastCol).getDisplayValues();
    var result = [];
    
    for (var j = 0; j < dataValues.length; j++) {
      var row = dataValues[j];
      
      // Tên nước hoa hoặc tieu_de / noi_dung (Tin nhanh). Tên không có chữ cái nào (vd "?!?") coi như trống
      var nameVal = String(cellOf(row, "name")).trim();
      if (!/\p{L}/u.test(nameVal)) nameVal = "";
      var titleVal = String(cellOf(row, "tieu_de")).trim();
      var contentVal = String(cellOf(row, "noi_dung")).trim();
      
      // Bỏ qua dòng nếu rỗng cả Tên nước hoa lẫn Tiêu đề/Nội dung Tin nhanh
      if (!nameVal && !titleVal && !contentVal) continue;
      
      var item = {};
      for (var k in FIELD_MAP) {
        item[k] = cellOf(row, k);
      }
      item.name = nameVal;
      var seasons = seasonsFromTag_(item.tag);
      for (var s in seasons) {
        item[s] = seasons[s];
      }
      result.push(item);
    }
    
    return ContentService.createTextOutput(JSON.stringify(result))
           .setMimeType(ContentService.MimeType.JSON);
           
  } catch (err) {
    return ContentService.createTextOutput(JSON.stringify({ error: err.toString() }))
           .setMimeType(ContentService.MimeType.JSON);
  }
}
