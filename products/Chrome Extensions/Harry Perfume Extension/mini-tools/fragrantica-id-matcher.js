/**
 * FRAGRANTICA-ID-MATCHER.JS - Tool TẠM ".Tìm ID Fragrantica" (sẽ xóa): tách tên + chọn kết quả tìm kiếm khớp nhất
 * Không dùng dữ liệu nào của extension. Chỉ là hàm thuần (không DOM, không storage) để test riêng được.
 * - Tên dán vào dạng "Hãng - Tên Nồng độ" (vd "Afnan - 9pm EDP"); không có " - " thì cả dòng là tên
 * - Hãng viết tắt -> tên đầy đủ trên Fragrantica (CK -> Calvin Klein...), dùng cho câu tìm kiếm và so hãng
 * - Nồng độ cuối tên (EDP / EDT / EDC / Parfum / Extrait) tách riêng: câu tìm kiếm không có nồng độ,
 *   nồng độ chỉ dùng để chọn giữa các phiên bản (Sauvage vs Sauvage Eau de Parfum)
 * - Năm + giới tính của dòng trong sheet (nếu có): chọn giữa các bản cùng tên, lệch hẳn thì không tự chọn
 * - Kết quả: { status: "ok" | "review" | "none", options (đã xếp, tốt nhất trước), chosenId, note }
 */
const FragranticaIdMatcher = (function () {
  // Hãng trong sheet -> các tên có thể có trên Fragrantica (so không dấu, bỏ ký tự đặc biệt)
  const BRAND_ALIASES = {
    "bdk": ["BDK Parfums"],
    "bvl": ["Bvlgari"],
    "ch": ["Carolina Herrera"],
    "ck": ["Calvin Klein"],
    "d&g": ["Dolce&Gabbana"],
    "jpg": ["Jean Paul Gaultier"],
    "mfk": ["Maison Francis Kurkdjian"],
    "ysl": ["Yves Saint Laurent"],
    "narciso": ["Narciso Rodriguez"],
    "roja": ["Roja Dove", "Roja Parfums"],
    "attar": ["Attar Collection"],
    "kilian": ["By Kilian", "Kilian Paris", "Kilian"],
    "armani": ["Giorgio Armani", "Armani"],
    "rabanne": ["Rabanne", "Paco Rabanne"],
    "ferragamo": ["Salvatore Ferragamo", "Ferragamo"],
    "frederic malle": ["Frederic Malle", "Editions de Parfums Frederic Malle"],
    "sospiro": ["Sospiro Perfumes", "Sospiro"],
    "montblanc": ["Montblanc", "Mont Blanc"],
    "mugler": ["Mugler", "Thierry Mugler"],
    "hugo boss": ["Hugo Boss"],
    "lancôme": ["Lancome"],
    "hermès": ["Hermes"]
  };

  // Nồng độ ở cuối tên trong sheet
  const OUR_CONC = [
    // "Coco Mademoiselle EDP Intense" -> tên "Coco Mademoiselle Intense", nồng độ EDP
    { re: /\s+(?:edp|eau\s+de\s+parfum)\s+intense$/i, conc: "edp", suffix: "Intense" },
    { re: /\s+extrait\s+de\s+parfum$/i, conc: "extrait" },
    { re: /\s+edp$/i, conc: "edp" },
    { re: /\s+edt$/i, conc: "edt" },
    { re: /\s+edc$/i, conc: "edc" },
    { re: /\s+eau\s+de\s+parfum$/i, conc: "edp" },
    { re: /\s+eau\s+de\s+toilette$/i, conc: "edt" },
    { re: /\s+eau\s+de\s+cologne$/i, conc: "edc" },
    { re: /\s+extrait$/i, conc: "extrait" },
    { re: /\s+parfum$/i, conc: "parfum" }
  ];
  // Nồng độ ở cuối tên trên Fragrantica
  const CAND_CONC = [
    { re: /\s+extrait\s+de\s+parfum$/i, conc: "extrait" },
    { re: /\s+eau\s+de\s+parfum(\s+intense)?$/i, conc: "edp" },
    { re: /\s+eau\s+de\s+toilette$/i, conc: "edt" },
    { re: /\s+eau\s+de\s+cologne$/i, conc: "edc" },
    { re: /\s+edp$/i, conc: "edp" },
    { re: /\s+edt$/i, conc: "edt" },
    { re: /\s+extrait$/i, conc: "extrait" },
    { re: /\s+parfum$/i, conc: "parfum" }
  ];
  const CONC_LABEL = { edp: "EDP", edt: "EDT", edc: "EDC", parfum: "Parfum", extrait: "Extrait", "": "không ghi" };
  // Chữ phụ hay có / không tùy nơi ghi (sheet "Red Wood Pour Femme", Fragrantica "Red Wood"): khác nhau chỉ ở các chữ này
  // vẫn coi là gần khớp (vàng, cần xem lại), không bao giờ tự chọn chắc
  const OPTIONAL_WORDS = new Set(["pour", "femme", "homme", "for", "men", "women", "man", "woman", "him", "her",
    "limited", "edition", "with", "coffret", "perfume"]);

  // Không dấu, chữ thường, & -> "and", bỏ dấu nháy, ký tự khác chữ/số thành khoảng trắng
  function words(text) {
    return String(text || "").normalize("NFD").replace(/[̀-ͯ]/g, "")
      .replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase()
      .replace(/&/g, " and ").replace(/['’`]/g, "")
      .replace(/[^a-z0-9]+/g, " ").trim();
  }
  // Khóa so sánh: bỏ hết khoảng trắng ("9 PM" = "9pm")
  function key(text) {
    return words(text).replace(/\s+/g, "");
  }
  function brandKey(text) {
    return key(String(text || "").replace(/&/g, " "));
  }

  function splitConc(name, rules) {
    let core = String(name || "").replace(/\s+/g, " ").trim();
    for (const r of rules) {
      if (r.re.test(core)) return { core: (core.replace(r.re, "") + (r.suffix ? " " + r.suffix : "")).trim(), conc: r.conc };
    }
    return { core, conc: "" };
  }

  // "Hãng - Tên Nồng độ" -> { brand, brandNames, core, conc, query }
  function parseName(raw) {
    let text = String(raw || "").replace(/\s+/g, " ").trim();
    // Bỏ phần trong ngoặc và dung tích chai mini (vd "10ml", "7.5ml") ở cuối
    text = text.replace(/\s*[([][^)\]]*[)\]]\s*$/g, "").replace(/\s+\d+(?:[.,]\d+)?\s*ml$/i, "").trim();
    let brand = "";
    let name = text;
    const sep = text.indexOf(" - ");
    if (sep > 0) {
      brand = text.slice(0, sep).trim();
      name = text.slice(sep + 3).trim();
    }
    let { core, conc } = splitConc(name, OUR_CONC);
    // Bỏ chữ "Parfum" / "Extrait" (có thể là 1 phần tên) mà tên còn quá ngắn ("Le Parfum" -> "Le") thì tìm bằng cả tên.
    // EDP / EDT / EDC không bao giờ có trong tên Fragrantica nên luôn bỏ ("CK - Be EDT" -> "Calvin Klein Be")
    const queryName = (conc === "parfum" || conc === "extrait") && key(core).length < 3 ? name : core;
    if (!core) core = name;
    const aliases = BRAND_ALIASES[brand.toLowerCase()];
    const brandNames = brand ? (aliases || [brand]) : [];
    const query = [brandNames[0] || "", queryName].join(" ").replace(/\s+/g, " ").trim();
    // Câu tìm lần 2 (khi lần 1 chưa khớp chắc): bỏ chữ phụ (Pour Homme, Limited Edition, With Coffret...)
    const looseName = words(queryName).split(" ").filter(w => !OPTIONAL_WORDS.has(w)).join(" ");
    const looseQuery = looseName && key(looseName) !== key(queryName) ? [brandNames[0] || "", looseName].join(" ").trim() : "";
    return { brand, brandNames, core, conc, query, looseQuery };
  }

  function bigrams(s) {
    const out = [];
    for (let i = 0; i < s.length - 1; i++) out.push(s.slice(i, i + 2));
    return out;
  }
  // Độ giống 0..1 (Dice trên cặp ký tự)
  function similarity(a, b) {
    if (!a || !b) return 0;
    if (a === b) return 1;
    const A = bigrams(a);
    const B = bigrams(b);
    if (!A.length || !B.length) return 0;
    const counts = new Map();
    A.forEach(x => counts.set(x, (counts.get(x) || 0) + 1));
    let hit = 0;
    B.forEach(x => {
      const n = counts.get(x) || 0;
      if (n > 0) { hit++; counts.set(x, n - 1); }
    });
    return (2 * hit) / (A.length + B.length);
  }

  // Năm ở cuối tên hoặc trong ngoặc: "Miss Dior Eau de Parfum (2017)" -> { text: "Miss Dior Eau de Parfum", year: "2017" }
  function splitYear(text) {
    let s = String(text || "");
    let year = "";
    const paren = s.match(/\s*\(((?:19|20)\d\d)\)/);
    if (paren) {
      year = paren[1];
      s = s.replace(paren[0], " ");
    } else {
      const tail = s.match(/\s+((?:19|20)\d\d)\s*$/);
      if (tail) {
        year = tail[1];
        s = s.slice(0, tail.index);
      }
    }
    return { text: s.replace(/\s+/g, " ").trim(), year };
  }

  // Tập từ của tên, bỏ từ thuộc tên hãng và chữ "by" (so không theo thứ tự: "Intenso Pour Homme" = "Pour Homme Intenso").
  // loose: bỏ thêm chữ phụ OPTIONAL_WORDS
  function tokenSet(text, brandWords, loose) {
    return words(text).split(" ").filter(w => w && w !== "by" && !brandWords.has(w) && !(loose && OPTIONAL_WORDS.has(w))).sort().join(" ");
  }

  // Giới tính: sheet "Nam" / "Nữ" / "Unisex", Fragrantica "male" / "female" / "unisex" -> "male" | "female" | "unisex" | ""
  function normGender(v) {
    const k = words(v);
    if (k === "nam" || k === "male" || k === "men") return "male";
    if (k === "nu" || k === "female" || k === "women") return "female";
    if (k === "unisex") return "unisex";
    return "";
  }
  // +1 trùng, -1 lệch hẳn (Nam <-> Nữ), 0 không rõ. Unisex với Nam / Nữ tính 0 (shop và Fragrantica hay xếp khác nhau)
  function genderScore(ours, cand) {
    if (!ours || !cand) return 0;
    if (ours === cand) return 1;
    return ours === "unisex" || cand === "unisex" ? 0 : -1;
  }
  // +1 cùng năm, 0 không rõ / lệch 1 năm, -1 lệch từ 2 năm
  function yearScore(ours, cand) {
    const a = Number(ours);
    const b = Number(cand);
    if (!a || !b) return 0;
    if (a === b) return 1;
    return Math.abs(a - b) <= 1 ? 0 : -1;
  }

  function brandMatches(parsed, candBrand) {
    if (!parsed.brandNames.length) return true;
    const ck = brandKey(candBrand);
    if (!ck) return false;
    return parsed.brandNames.some(b => {
      const bk = brandKey(b);
      return bk === ck || (bk.length >= 4 && ck.includes(bk)) || (ck.length >= 4 && bk.includes(ck));
    });
  }

  // Chấm 1 kết quả: level 3 = trùng tên + trùng nồng độ; 2 = trùng tên, Fragrantica không ghi nồng độ;
  // 1 = trùng tên nhưng khác nồng độ / chỉ khác năm; 0 = khác tên
  // Năm: tên mình có năm thì kết quả phải cùng năm (trong tên hoặc năm ra mắt); tên mình không có năm mà kết quả
  // có năm trong tên (bản tái phát hành) thì hạ 1 bậc. Sai năm -> level 0 (chỉ còn xếp theo độ giống)
  function scoreCandidate(parsed, hit) {
    const brandOk = brandMatches(parsed, hit.brand);
    const ours = splitYear(parsed.core);
    const candY = splitYear(hit.name);
    const cand = splitConc(candY.text, CAND_CONC);
    const brandList = [hit.brand, parsed.brand, ...parsed.brandNames].filter(Boolean);
    const brandWords = new Set(brandList.flatMap(b => words(b).split(" ")));
    // Fragrantica hay ghi tên kèm tiền tố hãng ("CK One", "Dior Homme 2020", "Boss Bottled Night"):
    // tên mình so được cả dạng có tiền tố hãng (viết tắt lẫn tên đầy đủ)
    const ourKeys = new Set([key(ours.text)]);
    [parsed.brand, ...parsed.brandNames].filter(Boolean).forEach(b => ourKeys.add(key(`${b} ${ours.text}`)));
    // Bỏ "by <hãng>" trong tên Fragrantica ("K by Dolce & Gabbana", "Joy by Dior Intense")
    let candKey = key(cand.core);
    brandList.forEach(b => { candKey = candKey.replace(`by${key(b)}`, ""); });
    // Tên Fragrantica kèm bản dịch sau " - " ("Chợ Gạo - Rice Market"): so thêm phần trước dấu
    const candAlt = cand.core.includes(" - ") ? cand.core.split(" - ")[0] : "";
    const ourSet = tokenSet(ours.text, brandWords);
    const sameSet = (a, b) => a !== "" && a === b;
    const nameEq = ourKeys.has(candKey) || sameSet(ourSet, tokenSet(cand.core, brandWords)) ||
      Boolean(candAlt && (ourKeys.has(key(candAlt)) || sameSet(ourSet, tokenSet(candAlt, brandWords))));
    const looseEq = !nameEq && sameSet(tokenSet(ours.text, brandWords, true), tokenSet(candAlt || cand.core, brandWords, true));
    let level = 0;
    if (nameEq && cand.conc === parsed.conc) level = 3;
    else if (nameEq && cand.conc === "") level = 2;
    else if (nameEq) level = 1;
    else if (looseEq) level = 0.5;
    let yearNote = "";
    if (level > 0) {
      if (ours.year) {
        if (candY.year !== ours.year && String(hit.year || "") !== ours.year) { level = 0; yearNote = "khác năm"; }
      } else if (candY.year && level >= 1) {
        level = Math.max(1, level - 1);
        yearNote = `bản ${candY.year}`;
      }
    }
    const sim = Math.max(...[...ourKeys].map(k => similarity(k, candKey)));
    return { level, brandOk, sim, candConc: cand.conc, yearNote };
  }

  // hits: [{ id, name, brand, year, votes, img, href, gender }] theo thứ tự Fragrantica trả về
  // extra: { sex, year } của dòng trong sheet (có thể trống) - dùng để chọn giữa các bản cùng tên và để bắt lệch
  function pick(raw, hits, extra = {}) {
    const parsed = parseName(raw);
    const ourGender = normGender(extra.sex);
    const ourYear = String(extra.year || "").trim();
    const scored = (hits || []).map((h, i) => {
      const s = { ...h, ...scoreCandidate(parsed, h), rank: i };
      s.gScore = genderScore(ourGender, normGender(h.gender));
      s.yScore = yearScore(ourYear, h.year);
      s.evid = s.gScore + s.yScore;
      return s;
    });
    // Cùng hãng > cùng tên (level) > khớp năm + giới tính > giống tên > nhiều vote > thứ tự Fragrantica
    scored.sort((a, b) =>
      (b.brandOk - a.brandOk) || (b.level - a.level) || (b.evid - a.evid) || (b.sim - a.sim) ||
      ((Number(b.votes) || 0) - (Number(a.votes) || 0)) || (a.rank - b.rank));
    const options = scored.slice(0, 10).map(s => ({
      id: s.id, name: s.name, brand: s.brand, year: s.year, votes: s.votes, img: s.img, href: s.href, gender: normGender(s.gender),
      level: s.brandOk ? s.level : 0, sim: Math.round(s.sim * 100) / 100, gScore: s.gScore, yScore: s.yScore
    }));
    const best = scored[0];
    if (!best) return { status: "none", options, chosenId: "", note: "Fragrantica không có kết quả" };

    const top = scored.filter(s => s.brandOk && s.level === best.level);
    if (best.brandOk && best.level >= 2) {
      // Nhiều bản cùng tên: chỉ tự chọn khi đúng 1 bản khớp năm / giới tính hơn hẳn các bản còn lại
      const leaders = top.filter(s => s.evid === best.evid);
      const byEvidence = top.length > 1 && leaders.length === 1 && best.evid > 0;
      // Có bản cùng nồng độ chỉ khác chữ phụ (vd mình "The One EDP": "The One" (nữ) và "The One for Men Eau de Parfum" (nam)):
      // chỉ tự chọn khi năm / giới tính phân biệt được
      const twin = parsed.conc ? scored.find(s => s !== best && s.brandOk && s.level === 0.5 && s.candConc === parsed.conc) : null;
      // Bản chỉ khác chữ phụ lại khớp năm / giới tính hơn (mình "The One EDP" Nam 2015: "The One" Nữ 2006 lệch cả 2,
      // "The One for Men Eau de Parfum" Nam 2015 khớp cả 2): chọn bản đó; khớp đủ năm + giới tính và bản kia lệch -> xanh
      if (twin && twin.evid > best.evid) {
        const sure = twin.evid >= 2 && best.evid < 0;
        return {
          status: sure ? "ok" : "review", options, chosenId: twin.id,
          note: sure ? `Khớp năm + giới tính ("${twin.name}", tên chỉ khác chữ phụ)` : `Bản chỉ khác chữ phụ ("${twin.name}") khớp năm / giới tính hơn: kiểm tra lại`
        };
      }
      const twinBlocks = twin && !(best.evid > 0 && best.evid > twin.evid);
      if ((top.length === 1 || byEvidence) && !twinBlocks) {
        const clash = [best.gScore < 0 ? "giới tính" : "", best.yScore < 0 ? "năm" : ""].filter(Boolean).join(" + ");
        if (clash) return { status: "review", options, chosenId: best.id, note: `Trùng tên nhưng lệch ${clash} với sheet: kiểm tra lại` };
        const base = best.level === 3 ? "Khớp tên + nồng độ" : `Khớp tên (Fragrantica không ghi nồng độ, mình là ${CONC_LABEL[parsed.conc]})`;
        return { status: "ok", options, chosenId: best.id, note: byEvidence || twin ? `${base}, chọn theo năm / giới tính` : base };
      }
      if (twinBlocks) {
        return { status: "review", options, chosenId: best.id, note: `Có bản cùng nồng độ chỉ khác chữ phụ ("${twin.name}"): chọn tay` };
      }
    }
    if (best.brandOk && best.level === 0.5) {
      return { status: "review", options, chosenId: best.id, note: "Chỉ khác chữ phụ (Pour Homme / Limited Edition...): kiểm tra lại" };
    }
    if (best.brandOk && best.level >= 1) {
      const note = top.length > 1 ? `${top.length} kết quả trùng tên: chọn tay` :
        (best.yearNote ? `Trùng tên nhưng là ${best.yearNote}: kiểm tra lại` :
          `Trùng tên nhưng khác nồng độ (Fragrantica: ${CONC_LABEL[best.candConc]}, mình: ${CONC_LABEL[parsed.conc]}): kiểm tra lại`);
      return { status: "review", options, chosenId: best.id, note };
    }
    if (best.brandOk && best.sim >= 0.6) {
      return { status: "review", options, chosenId: best.id, note: "Chỉ gần giống tên: kiểm tra lại" };
    }
    return { status: "none", options, chosenId: "", note: best.brandOk ? "Không có tên khớp: chọn tay nếu có" : "Không có kết quả đúng hãng" };
  }

  // ID trong link trang nước hoa: /perfume/Hang/Ten-148474.html -> "148474"
  function idFromHref(href) {
    const m = String(href || "").match(/-(\d+)\.html(?:[?#].*)?$/);
    return m ? m[1] : "";
  }

  // Tên có Set / Gift Set / Giftset, Sữa tắm / Shower Gel, Xịt body / Body Mist: không phải chai nước hoa, bỏ qua không tìm
  const SKIP_REGEX = /\b(?:gift\s*)?set\b|giftset|s[ữu]a\s*t[ắa]m|shower\s*gel|x[ịi]t\s*body|body\s*mist/i;
  function skipReason(raw) {
    const m = String(raw || "").normalize("NFC").match(SKIP_REGEX);
    return m ? m[0] : "";
  }

  return { parseName, pick, idFromHref, key, similarity, normGender, skipReason, CONC_LABEL };
})();

if (typeof module !== "undefined") module.exports = FragranticaIdMatcher;
