"""品質確認: (1) データ無しを0と表示しない (2) 学校追加が自動反映 (3) スマホ幅で横にはみ出さない"""
import json, sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:4173/"
fails = []
def ok(label, cond, detail=""):
    if not cond: fails.append(f"{label} {detail}")

def new_school():
    base = json.load(open("public/data/schools.json", encoding="utf8"))["schools"][0]
    courses = {"total": 0, "rankedIds": [], "top3": [], "items": [{**i, "count": 0, "ratio": None} for i in base["scoreCourses"]["items"]]}
    opp = {"total": 0, "perMatchTotal": None, "items": [{**i, "count": 0, "ratio": None, "perMatch": None} for i in base["opponentMistakes"]["items"]]}
    return {"id": "新規テスト校", "name": "新規テスト校", "order": 99,
            "record": {"matches": 0, "wins": 0, "losses": 0, "draws": 0, "winRate": None, "setsWon": 0, "setsLost": 0, "setRate": None,
                       "pointsFor": 0, "pointsAgainst": 0, "pointDiff": 0, "myMistakes": 0, "opponentMistakes": 0},
            "scoreCourses": courses, "lossCourses": courses, "opponentMistakes": opp, "matchIds": [], "memos": {"score": None, "loss": None}}

with sync_playwright() as p:
    b = p.chromium.launch()
    # (1)(2) 新しい学校をJSONに追加した状態を再現(ファイルは変更しない)
    ctx = b.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    def patch_schools(route):
        d = route.fetch().json(); d["schools"].append(new_school()); route.fulfill(json=d)
    def patch_overall(route):
        d = route.fetch().json(); s = new_school()
        d["schoolRecords"].append({"id": s["id"], "name": s["name"], **s["record"]}); route.fulfill(json=d)
    pg.route("**/data/schools.json", patch_schools); pg.route("**/data/overall.json", patch_overall)
    pg.goto(BASE + "#/school"); pg.wait_for_selector(".select")
    ok("学校追加がドロップダウンに出る", "新規テスト校" in pg.locator(".select option").all_inner_texts())
    pg.select_option(".select", "新規テスト校"); pg.wait_for_timeout(300)
    vals = pg.locator(".school-hero .stat-value").all_inner_texts()
    ok("試合0の学校は数値を『—』で表示(0にしない)", all(v.strip() == "—" for v in vals), str(vals))
    ok("試合データなしの案内", "試合データはまだありません" in pg.locator(".page").inner_text())
    pg.goto(BASE); pg.wait_for_selector(".st-row")
    row = [r for r in pg.locator(".st-row").all() if "新規テスト校" in r.inner_text()]
    ok("全体の学校表に追加校が出る", len(row) == 1)
    ok("追加校の勝率は『—』", row and "—" in row[0].inner_text())
    ctx.close()

    # (3) スマホ幅(360px)で横スクロールが出ないか。全ページ・全学校
    ctx = b.new_context(viewport={"width": 360, "height": 740})
    pg = ctx.new_page()
    schools = [s["id"] for s in json.load(open("public/data/schools.json", encoding="utf8"))["schools"]]
    for route in ["", "#/team"] + [f"#/school/{s}" for s in schools]:
        pg.goto(BASE + route); pg.wait_for_selector(".page"); pg.wait_for_timeout(400)
        w = pg.evaluate("[document.documentElement.scrollWidth, window.innerWidth]")
        ok(f"横はみ出しなし {route or '全体'}", w[0] <= w[1], str(w))
    ctx.close()
    b.close()

print("エッジケース/レイアウト確認: 不一致", len(fails), "件")
for f in fails: print("  NG", f)
sys.exit(1 if fails else 0)
