"""画面に表示されている数値を読み取り、Excelの保存済み計算結果と照合する(ブラウザ操作テスト)。
使い方: bash scripts/qa/with_server.sh python3 scripts/qa/check_numbers.py <Excelファイル>"""
import re, sys, warnings
warnings.filterwarnings("ignore")
from openpyxl import load_workbook
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:4173/"
wb = load_workbook(sys.argv[1], data_only=True)
fails, checks = [], 0

def eq(label, shown, expected):
    global checks
    checks += 1
    if str(shown).strip() != str(expected).strip():
        fails.append(f"{label}: 画面={shown!r} / Excel={expected!r}")

from decimal import Decimal, ROUND_HALF_UP

def half_up(x, d):
    return str(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))

def signed_avg(x):
    if x in (None, "", "-"): return "—"
    x = float(x)
    if x == 0: return "±0"
    value = half_up(abs(x),1).removesuffix(".0")
    return ("+" if x > 0 else "−") + value

def pct(v, d=1):
    return "—" if v in (None, "", "-") else f"{half_up(Decimal(repr(float(v))) * 100, d)}%"

def txt(loc):
    return loc.inner_text().replace("\n", " ").strip()

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={"width": 1280, "height": 900}).new_page()

    # --- 全体分析
    pg.goto(BASE); pg.wait_for_selector(".stat")
    W = wb["全体"]
    stats = {txt(s.locator(".stat-label")): txt(s.locator(".stat-value")) for s in pg.locator(".stat").all()}
    eq("全体 通算試合数", re.sub(r"\D", "", stats["通算試合数"]), W["B37"].value)
    eq("全体 勝ち", re.sub(r"\D", "", stats["勝ち"]), W["C37"].value)
    eq("全体 負け", re.sub(r"\D", "", stats["負け"]), W["D37"].value)
    eq("全体 勝率", stats["勝率"], pct(W["E37"].value))
    eq("全体 得失点差", stats["得失点差"].replace("−", "-"), f"{W['E45'].value:+d}")
    rows = pg.locator(".st-row").all()
    eq("学校表の行数", len(rows), sum(1 for r in range(7, 37) if W.cell(r, 1).value))
    for r in range(7, 37):
        name = W.cell(r, 1).value
        if not name: continue
        row = next(x for x in rows if txt(x.locator(".st-name")).startswith(name))
        cells = [txt(c) for c in row.locator(":scope > span").all()]
        eq(f"{name} 試合", cells[1], W.cell(r, 2).value); eq(f"{name} 勝", cells[2], W.cell(r, 3).value); eq(f"{name} 負", cells[3], W.cell(r, 4).value)
        eq(f"{name} 勝率", cells[5][-len(pct(W.cell(r,5).value,0)):], pct(W.cell(r, 5).value, 0))
    Z = wb["全校累計"]
    # 全校累計ヒートマップ(コース名→構成比)
    for i in range(11):
        name = Z.cell(21 + i, 2).value
        cell = pg.locator(f'.court-cell[data-course="{name}"]').first
        eq(f"全校累計 ヒートマップ {name}", txt(cell.locator(".court-ratio")), pct(Z.cell(21 + i, 4).value))
        eq(f"全校累計 件数 {name}", txt(cell.locator(".court-count")), f"{Z.cell(21+i,5).value}件")
    for k in range(3):
        m = re.match(r"^(.*)\(([\d.]+)%\)$", Z.cell(34 + k, 3).value)
        item = pg.locator(".top-rank").nth(k)
        eq(f"全校累計 {k+1}位 名称", txt(item.locator(".rank-name")), m.group(1))
        eq(f"全校累計 {k+1}位 構成比", txt(item.locator(".rank-ratio")), m.group(2) + "%")

    # --- 他校分析(全校を切り替えて照合)
    def school_check(name, ws):
        pg.goto(BASE + "#/school/" + name); pg.wait_for_selector(".school-hero h2")
        eq(f"{name} 見出し", txt(pg.locator(".school-hero h2")), name)
        st = {txt(s.locator(".stat-label")): txt(s.locator(".stat-value")) for s in pg.locator(".school-hero .stat").all()}
        eq(f"{name} 対戦数", re.sub(r"\D", "", st["対戦数"]), ws["B4"].value)
        eq(f"{name} 勝ち", re.sub(r"\D", "", st["勝ち"]), ws["B5"].value)
        eq(f"{name} 負け", re.sub(r"\D", "", st["負け"]), ws["B6"].value)
        eq(f"{name} 勝率", st["勝率"], pct(ws["B7"].value))
        for i in range(11):
            cname = ws.cell(21 + i, 2).value
            cell = pg.locator(f'.court-cell[data-course="{cname}"]').first
            ratio = ws.cell(21 + i, 4).value if ws["E32"].value else None
            eq(f"{name} ヒートマップ {cname}", txt(cell.locator(".court-ratio")), pct(ratio))
            eq(f"{name} 件数 {cname}", txt(cell.locator(".court-count")), f"{ws.cell(21+i,5).value}件")
        trs = pg.locator(".mini-table tbody tr").all()
        eq(f"{name} 凡ミス平均ラベル", txt(pg.locator(".mini-table thead th").nth(3)), "1セット平均")
        for i in range(7):
            tds = [txt(c) for c in trs[i].locator("th,td").all()]
            eq(f"{name} 凡ミス名 {i}", tds[0], ws.cell(48 + i, 2).value)
            eq(f"{name} 凡ミス件数 {tds[0]}", tds[1], ws.cell(48 + i, 5).value)
            eq(f"{name} 凡ミス構成比 {tds[0]}", tds[2], pct(ws.cell(48 + i, 4).value))
            eq(f"{name} 凡ミス1セット平均 {tds[0]}", tds[3], half_up(ws.cell(48+i,6).value,1))
        memo_s, memo_l = ws["B39"].value, ws["H39"].value
        memos = pg.locator(".memo-grid .memo-text").all_inner_texts()
        want = [m for m in (memo_s, memo_l) if m]
        eq(f"{name} メモ(原文一致)", [x.strip() for x in memos], [str(m).strip() for m in want])
        # 失点ヒートマップは表示しない
        eq(f"{name} ヒートマップは得点のみ(1枚)", pg.locator(".court").count(), 1)

    school_names = [pg.locator(".st-name").nth(i).inner_text().replace("›", "").strip() for i in range(pg.locator(".st-name").count())]
    for n in school_names:
        school_check(n, wb[n])
    # --- ドロップダウンで切り替え
    pg.goto(BASE + "#/school"); pg.wait_for_selector(".select")
    eq("初期表示の学校", pg.locator(".select").input_value(), "有松中")
    opts = pg.locator(".select option").all_inner_texts()
    eq("ドロップダウン件数", len(opts), len(school_names))
    pg.select_option(".select", "桃山小"); pg.wait_for_timeout(300)
    eq("ドロップダウン切替 見出し", txt(pg.locator(".school-hero h2")), "桃山小")
    eq("ドロップダウン切替 URL", pg.evaluate("location.hash"), "#/school/%E6%A1%83%E5%B1%B1%E5%B0%8F")

    # --- 自チーム
    pg.goto(BASE + "#/team"); pg.wait_for_selector(".mistake-card")
    T = wb["自チーム"]
    summary_card = pg.locator(".stat-average")
    eq("自チーム 総ミス平均カード ラベル", txt(summary_card.locator(".stat-label")), "総ミス数（1セット平均）")
    eq("自チーム 総ミス1セット平均", txt(summary_card.locator(".stat-value")), half_up(T["C15"].value,1) + "回")
    eq("自チーム 総ミス累計 補足", txt(summary_card.locator(".stat-sub")), f"累計 {T['B15'].value}回")
    cards = {txt(c.locator("h3")): c for c in pg.locator(".mistake-card").all()}
    for k in range(7):
        r = 8 + k; nm = T.cell(r, 1).value; c = cards[nm]
        eq(f"自チーム {nm} 累計", re.sub(r"\D", "", txt(c.locator(".mistake-total"))), T.cell(r, 2).value)
        dds = [txt(x) for x in c.locator("dd").all()]
        eq(f"自チーム {nm} 平均の表示ラベル", txt(c.locator("dt").nth(0)), "1セット平均")
        eq(f"自チーム {nm} 1セット平均", dds[0], half_up(T.cell(r,3).value,1))
        eq(f"自チーム {nm} 直近3試合ラベル", txt(c.locator("dt").nth(1)), "直近3試合の1セット平均")
        eq(f"自チーム {nm} 直近3試合の1セット平均", dds[1], half_up(T.cell(r,4).value,1))
        eq(f"自チーム {nm} 前試合比ラベル", txt(c.locator("dt").nth(2)), "前試合比増減（1セット平均）")
        d = T.cell(r, 5).value
        actual_delta = "±0" if d == 0 else dds[2].replace("▲", "").replace("▼", "").replace(" ", "").replace("－", "−")
        eq(f"自チーム {nm} 前試合比増減(1セット平均)", actual_delta, signed_avg(d))
    # 推移グラフの系列数(試合数が増えても自動反映される構造:折れ線7本)
    eq("推移グラフの折れ線数", pg.locator(".recharts-line").count(), 7)
    b.close()

print(f"画面とExcelの照合: {checks} 件 / 不一致 {len(fails)} 件")
for f in fails[:40]: print("  NG", f)
sys.exit(1 if fails else 0)
