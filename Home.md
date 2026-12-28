---
cssclasses:
  - j-dashboard
---

```dataviewjs
// ===== 快速记一笔（工作 / 个人 / 随手）=====
const card = dv.el("div", "", { cls: "jd-capture" });
const ta = card.createEl("textarea", { cls: "jd-input", attr: { placeholder: "记一笔…", rows: "3" } });
const bar = card.createEl("div", { cls: "jd-capture-bar" });
// 文件夹名与按钮文字一致；改文件夹名时同步改这里，否则会新建一个同名裸文件夹
const modes = [["💼 工作", "💼 工作"], ["👤 个人", "👤 个人"], ["✏️ 随手", "✏️ 随手"]];
let mode = "💼 工作";
const btns = {};
for (const [label, m] of modes) {
  const b = bar.createEl("button", { text: label, cls: "jd-tool" + (m === mode ? " jd-tool-on" : "") });
  b.onclick = () => { mode = m; for (const k in btns) btns[k].toggleClass("jd-tool-on", k === m); };
  btns[m] = b;
}
const send = bar.createEl("button", { text: "➤", cls: "jd-send" });
send.onclick = async () => {
  const text = ta.value.trim();
  if (!text) return;
  const stamp = window.moment().format("MM-DD");
  const firstLine = text.split("\n")[0].replace(/[#\[\]\/\\:*?"<>|]/g, "").slice(0, 24) || stamp;
  const now = window.moment();
  const folder = mode === "💼 工作" ? `💼 工作/${now.format("YYYY")}/${now.format("MM")}` : mode;
  let cur = "";
  for (const p of folder.split("/")) { cur = cur ? `${cur}/${p}` : p; if (!app.vault.getAbstractFileByPath(cur)) await app.vault.createFolder(cur); }
  await app.vault.create(`${folder}/${stamp} ${firstLine}.md`, text + "\n");
  ta.value = "";
  new Notice("记好了 ✓");
  app.commands.executeCommandById("dataview:dataview-force-refresh-views");
};

// ===== 快捷入口（Links 点开展开）=====
const wallet = dv.el("div", "", { cls: "jd-wallet" });
function passCard(grad, logoText, titleText, wm) {
  const card = wallet.createEl("div", { cls: "jd-pass" });
  card.style.background = grad;
  const top = card.createEl("div", { cls: "jd-pass-top" });
  top.createEl("div", { text: logoText, cls: "jd-pass-logo" });
  top.createEl("div", { text: titleText, cls: "jd-pass-name" });
  card.createEl("div", { text: wm, cls: "jd-pass-wm" });
  return card;
}
// Links 卡（在上，点开展开 4 个链接）
{
  const card = passCard("linear-gradient(150deg,#5b6b82,#2e3a4a)", "L", "Links", "L");
  card.addClass("jd-links-card");
  const grid = card.createEl("div", { cls: "jd-pass-grid jd-links-grid" });
  // 快捷链接：改成你自己的（label, 显示名, 打开的网址）
  const links = [
    ["LINK 1", "示例链接 1", () => window.open("https://example.com")],
    ["LINK 2", "示例链接 2", () => window.open("https://example.org")],
    ["LINK 3", "示例链接 3", () => window.open("https://example.net")],
    ["LINK 4", "示例链接 4", () => window.open("https://example.edu")],
  ];
  links.forEach(([label, value, fn]) => {
    const f = grid.createEl("div", { cls: "jd-pass-field jd-pass-field-btn" });
    f.createEl("div", { text: label, cls: "jd-pass-label" });
    f.createEl("div", { text: value, cls: "jd-pass-value" });
    f.onclick = (e) => { e.stopPropagation(); fn(); };
  });
  card.onclick = () => card.classList.toggle("jd-links-open");
}
// ===== 每月日历（当月，周一起始，今天高亮，节假日标记；日期不关联笔记）=====
{
const cal = dv.el("div", "", { cls: "jd-cal" });
cal.style.cssText = "position:relative;overflow:hidden;margin-top:18px;padding:16px 14px 12px;border:1.5px solid #8B7CF6;border-radius:20px;background:var(--background-primary)";
const now = window.moment();
const titleRow = cal.createEl("div", "");
titleRow.style.cssText = "display:flex;flex-direction:row;align-items:baseline;justify-content:space-between;margin:0 4px 10px";
const title = titleRow.createEl("div", { text: now.format("YYYY 年 M 月") });
title.style.cssText = "font-size:17px;font-weight:700;color:var(--text-normal);flex:0 0 auto";
const weather = titleRow.createEl("div", "");
weather.style.cssText = "font-size:12px;color:var(--text-muted);text-align:right;flex:1 1 auto;padding-left:8px";
// 天气（open-meteo 免 key；无网/失败静默，只显示日历）
// 改成你自己的城市：名称 + 经纬度（示例为北京）
const CITY_NAME = "北京";
const CITY_LAT = 39.9042;
const CITY_LON = 116.4074;
(async () => {
try {
const ctrl = new AbortController();
setTimeout(() => ctrl.abort(), 6000);
const url = "https://api.open-meteo.com/v1/forecast?latitude=" + CITY_LAT + "&longitude=" + CITY_LON + "&current=temperature_2m,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=3";
const r = await fetch(url, { signal: ctrl.signal });
if (!r.ok) return;
const j = await r.json();
const desc = (c) => c === 0 ? "晴" : c <= 2 ? "多云" : c === 3 ? "阴" : (c === 45 || c === 48) ? "雾" : (c >= 51 && c <= 57) ? "毛毛雨" : (c >= 61 && c <= 67) ? "雨" : (c >= 71 && c <= 77) ? "雪" : (c >= 80 && c <= 82) ? "阵雨" : (c === 85 || c === 86) ? "阵雪" : c >= 95 ? "雷雨" : "";
const cur = Math.round(j.current.temperature_2m);
const d = j.daily;
let txt = CITY_NAME + " " + desc(j.current.weather_code) + " " + cur + "°";
if (d && d.temperature_2m_max && d.temperature_2m_max.length > 1) {
txt += " · 明 " + desc(d.weather_code[1]) + " " + Math.round(d.temperature_2m_min[1]) + "~" + Math.round(d.temperature_2m_max[1]) + "°";
}
weather.textContent = txt;
} catch (e) { /* 静默降级 */ }
})();
// 法定节假日（国务院办公厅通知：2026 国办发明电〔2025〕7号；2027 国办发明电〔2026〕10号）
const holidayRanges = [
["2026-01-01","2026-01-03","元旦"],["2026-02-15","2026-02-23","春节"],["2026-04-04","2026-04-06","清明节"],
["2026-05-01","2026-05-05","劳动节"],["2026-06-19","2026-06-21","端午节"],["2026-09-25","2026-09-27","中秋节"],
["2026-10-01","2026-10-07","国庆节"],
["2027-01-01","2027-01-03","元旦"],["2027-02-05","2027-02-13","春节"],["2027-04-03","2027-04-05","清明节"],
["2027-05-01","2027-05-05","劳动节"],["2027-06-09","2027-06-09","端午节"],["2027-09-15","2027-09-15","中秋节"],
["2027-10-01","2027-10-07","国庆节"]
];
const workDays = ["2026-01-04","2026-02-14","2026-02-28","2026-05-09","2026-09-20","2026-10-10",
"2027-01-31","2027-02-14","2027-05-08","2027-09-26","2027-10-09"];
const holidayByDay = {};
for (const [a, b, name] of holidayRanges) {
let d = window.moment(a);
const end = window.moment(b);
while (d.isSameOrBefore(end, "day")) { holidayByDay[d.format("YYYY-MM-DD")] = name; d = d.clone().add(1, "day"); }
}
const planByDay = {};
const cellByDate = {};
const dotByDate = {};
function refreshDot(dateStr) {
const num = cellByDate[dateStr];
if (!num) return;
if (planByDay[dateStr] && !dotByDate[dateStr]) {
const dot = num.createEl("div", "");
dot.style.cssText = "position:absolute;left:50%;bottom:-1px;transform:translateX(-50%);width:4px;height:4px;border-radius:50%;background:#8B7CF6";
dotByDate[dateStr] = dot;
} else if (!planByDay[dateStr] && dotByDate[dateStr]) {
dotByDate[dateStr].remove();
delete dotByDate[dateStr];
}
}
function showDay(dateStr) {
const hol = holidayByDay[dateStr];
const isWork = workDays.includes(dateStr);
const plan = planByDay[dateStr] || "";
let headText = dateStr;
if (hol) headText += " · " + hol + "（休）";
if (isWork) headText += " · 调休上班（班）";
const mask = document.body.createEl("div");
mask.style.cssText = "position:fixed;inset:0;background:rgba(0,0,0,.38);z-index:9999;display:flex;align-items:flex-start;justify-content:center;padding:calc(env(safe-area-inset-top, 0px) + 56px) 14px 14px;box-sizing:border-box;touch-action:none;overscroll-behavior:none";
// 锁死页面：编辑期间不让键盘把主页上拉/滚动，关闭后恢复
const scrollers = [];
for (let el = cal; el; el = el.parentElement) {
if (el.scrollHeight > el.clientHeight + 4) scrollers.push(el);
}
if (document.scrollingElement && !scrollers.includes(document.scrollingElement)) scrollers.push(document.scrollingElement);
const savedScroll = scrollers.map((e) => ({ e, top: e.scrollTop, overflow: e.style.overflow, overscroll: e.style.overscrollBehavior }));
const pinScroll = () => { for (const s of savedScroll) { if (s.e.scrollTop !== s.top) s.e.scrollTop = s.top; } };
for (const s of savedScroll) { s.e.style.overflow = "hidden"; s.e.style.overscrollBehavior = "none"; s.e.addEventListener("scroll", pinScroll); }
const pinTimer = setInterval(pinScroll, 50);
const onViewport = () => { pinScroll(); setTimeout(pinScroll, 60); setTimeout(pinScroll, 200); };
if (window.visualViewport) { window.visualViewport.addEventListener("resize", onViewport); window.visualViewport.addEventListener("scroll", onViewport); }
mask.addEventListener("touchmove", (e) => { if (e.target !== editor) e.preventDefault(); }, { passive: false });
let closed = false;
const closeMask = () => {
if (closed) return;
closed = true;
clearInterval(pinTimer);
if (window.visualViewport) { window.visualViewport.removeEventListener("resize", onViewport); window.visualViewport.removeEventListener("scroll", onViewport); }
for (const s of savedScroll) { s.e.removeEventListener("scroll", pinScroll); s.e.style.overflow = s.overflow; s.e.style.overscrollBehavior = s.overscroll; s.e.scrollTop = s.top; }
mask.remove();
};
const sheet = mask.createEl("div");
sheet.style.cssText = "width:100%;max-width:560px;background:var(--background-primary);border:1.5px solid #8B7CF6;border-radius:16px;padding:12px;box-shadow:0 10px 32px rgba(0,0,0,.3);box-sizing:border-box";
sheet.onclick = (e) => e.stopPropagation();
const head = sheet.createEl("div", { text: headText });
head.style.cssText = "font-size:15px;font-weight:700;color:var(--text-normal);margin:0 2px 8px";
const editor = sheet.createEl("textarea", { attr: { placeholder: "这天的工作计划…", rows: "2" } });
editor.value = plan;
editor.style.cssText = "display:block;width:100%;box-sizing:border-box;padding:10px 12px;border:1.5px solid #8B7CF6;border-radius:14px;background:var(--background-primary);color:var(--text-normal);font-size:16px;line-height:1.5;resize:none;outline:none;font-family:inherit";
const saveRow = sheet.createEl("div", "");
saveRow.style.cssText = "display:flex;flex-direction:row;align-items:center;justify-content:flex-end;gap:8px;margin-top:10px";
const saveHint = saveRow.createEl("div", { text: "" });
saveHint.style.cssText = "font-size:12px;color:var(--text-muted);margin-right:auto";
const cancelBtn = saveRow.createEl("button", { text: "取消" });
cancelBtn.style.cssText = "padding:8px 18px;border:1px solid var(--background-modifier-border);border-radius:999px;background:transparent;color:var(--text-muted);font-size:14px";
cancelBtn.onclick = () => closeMask();
mask.onclick = () => closeMask();
const saveBtn = saveRow.createEl("button", { text: "保存" });
saveBtn.style.cssText = "padding:8px 22px;border:none;border-radius:999px;background:#8B7CF6;color:#fff;font-size:14px;font-weight:600";
saveBtn.onclick = async () => {
const content = editor.value.replace(/\s*\n\s*/g, " ").trim();
editor.value = content;
saveBtn.disabled = true;
saveHint.textContent = "保存中…";
try {
let md = "";
try { md = await app.vault.adapter.read(".feishu/工作计划.md"); } catch (e) { md = "# 工作计划\n\n> 与飞书多维表格双向同步。改下面日期行的内容会自动写回飞书。\n\n"; }
const lines = md.split("\n");
const lineRe = new RegExp("^-\\s*" + dateStr + "(\\s|$)");
const newLine = content ? "- " + dateStr + " " + content : "- " + dateStr;
let found = false;
for (let i = 0; i < lines.length; i++) {
if (lineRe.test(lines[i].trim())) { lines[i] = newLine; found = true; break; }
}
if (!found) {
let insertAt = lines.length;
for (let i = 0; i < lines.length; i++) {
const m = lines[i].trim().match(/^-\s*(\d{4}-\d{2}-\d{2})/);
if (m && m[1] > dateStr) { insertAt = i; break; }
}
lines.splice(insertAt, 0, newLine);
}
await app.vault.adapter.write(".feishu/工作计划.md", lines.join("\n"));
if (content) planByDay[dateStr] = content; else delete planByDay[dateStr];
refreshDot(dateStr);
new Notice("工作计划已保存，5 分钟内同步飞书 ✓");
closeMask();
} catch (e) {
saveHint.textContent = "保存失败，再试一次";
new Notice("保存失败");
saveBtn.disabled = false;
}
};
setTimeout(() => { try { editor.focus({ preventScroll: true }); } catch (e) { editor.focus(); } pinScroll(); }, 50);
}
function makeRow() {
const r = cal.createEl("div", "");
r.style.cssText = "display:flex;flex-direction:row";
return r;
}
function makeCell(row, text) {
const c = row.createEl("div", { text: text });
c.style.cssText = "flex:1 1 0;text-align:center;box-sizing:border-box";
return c;
}
const headRow = makeRow();
["一", "二", "三", "四", "五", "六", "日"].forEach((w, i) => {
const c = makeCell(headRow, w);
c.style.cssText += ";font-size:13px;padding:4px 0 8px;color:var(--text-muted)";
if (i >= 5) c.style.cssText += ";color:#8B7CF6;font-weight:700";
});
const first = now.clone().startOf("month");
const blanks = first.isoWeekday() - 1;
const total = blanks + now.daysInMonth();
const weeks = Math.ceil(total / 7);
for (let wk = 0; wk < weeks; wk++) {
const row = makeRow();
for (let wd = 0; wd < 7; wd++) {
const idx = wk * 7 + wd;
const day = idx - blanks + 1;
if (day < 1 || day > now.daysInMonth()) {
makeCell(row, "");
continue;
}
const dateStr = now.format("YYYY-MM") + "-" + String(day).padStart(2, "0");
const isToday = day === now.date();
const c = makeCell(row, "");
c.style.cssText += ";padding:3px 0";
const num = c.createEl("div", { text: String(day) });
num.style.cssText = "width:34px;height:34px;line-height:34px;margin:0 auto;border-radius:50%;font-size:15px;position:relative;color:var(--text-normal)";
if (wd >= 5) num.style.cssText += ";color:#8B7CF6;font-weight:700";
if (isToday) num.style.cssText += ";background:#8B7CF6;color:#fff;font-weight:700";
const hol = holidayByDay[dateStr];
const isWork = workDays.includes(dateStr);
if (hol || isWork) {
const badge = num.createEl("div", { text: hol ? "休" : "班" });
badge.style.cssText = "position:absolute;top:-3px;right:-8px;font-size:8px;line-height:12px;padding:0 2px;border-radius:4px;" +
(hol ? "background:#8B7CF6;color:#fff" : "background:var(--background-modifier-border);color:var(--text-muted)");
if (hol && !isToday) num.style.color = "#8B7CF6";
}
cellByDate[dateStr] = num;
c.style.cursor = "pointer";
c.onclick = () => showDay(dateStr);
}
}

// 工作计划（飞书多维表格同步写入 工作计划.json；有计划的日期带小紫点，点开看内容）
(async () => {
try {
const raw = await app.vault.adapter.read(".feishu/工作计划.json");
const data = JSON.parse(raw);
for (const k in data) planByDay[k] = data[k];
for (const dateStr in cellByDate) refreshDot(dateStr);
} catch (e) { /* 无计划文件时静默 */ }
})();
}
```
