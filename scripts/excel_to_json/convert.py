#!/usr/bin/env python3
"""
PTAバレー分析レポート Excel → JSON 変換プログラム

使い方:
    python scripts/excel_to_json/convert.py data-source/東陵中PTAバレー分析レポート2027.xlsx

やること:
  1. 「整形データ」シート(1ラリー=1行)を唯一の元データとして読み込み、Excelと同じ定義で再集計する
  2. 全体 / 全校累計 / 自チーム / 学校別 / 試合 の5種類のJSONを public/data に出力する
  3. Excelの計算結果(保存済みの値)とJSONの数値を突き合わせて照合する
  4. データ整合性チェック(内訳の入力漏れ、セットスコア不一致など)と、傾向メモの確認用ファイルを出力する

重要:
  - Excelは「Excelで開いて保存したもの」を渡すこと(計算結果がファイルに保存されている必要があります)。
  - 公開用JSONにはラリー単位の生データを含めません(集計結果のみ)。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

import warnings
from openpyxl import load_workbook

warnings.filterwarnings("ignore", message="Data Validation extension")

# ----------------------------------------------------------------------------
# 定数
# ----------------------------------------------------------------------------
# 学校別シートではない「管理用・集計用シート」。これ以外のシートは学校別シート候補として判定する。
ADMIN_SHEETS = {"全体", "全校累計", "自チーム", "相手校テンプレ", "セット取込", "整形データ", "リスト"}

# JSON上のIDはASCIIで固定(日本語名を変更しても画面側のロジックが壊れないようにする)
MISTAKE_IDS = {
    "ドリ": "dori", "打ち込み": "uchikomi", "アウト": "out", "お見合い": "omiai",
    "サーブミス": "serve_miss", "レシーブミス": "receive_miss", "パスミス": "pass_miss",
}
COURSE_IDS = {
    "ライトコーナー": "right_corner", "バックバック": "back_back", "レフトコーナー": "left_corner",
    "ライトアタッカー越え": "right_over", "ライト三角": "right_triangle", "バクセン前": "baksen_front",
    "レフト三角": "left_triangle", "レフトアタッカー越え": "left_over",
    "ライトアタッカー前": "right_front", "レフトアタッカー前": "left_front", "セッター前": "setter_front",
}
SET_NUM = {"①": 1, "②": 2, "③": 3, "④": 4, "⑤": 5}

# 整形データの列(0始まり)
C_ID, C_DATE, C_SCHOOL, C_SET, C_RALLY, C_SIDE, C_MYMISS, C_OPPMISS, C_SCORECOURSE, C_LOSSCOURSE, C_SLOT, C_CHECK, C_MATCHNO, C_SCHOOLNO = 0, 1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14


class Report:
    def __init__(self):
        self.lines: list[str] = []
        self.checks = 0
        self.mismatches = 0
        self.warnings: list[str] = []

    def log(self, msg: str = ""):
        self.lines.append(msg)
        print(msg)

    def warn(self, msg: str):
        self.warnings.append(msg)
        self.log(f"  [注意] {msg}")

    def check(self, label: str, excel, mine, tol: float = 1e-9):
        self.checks += 1
        ok = _same(excel, mine, tol)
        if not ok:
            self.mismatches += 1
            self.log(f"  [不一致] {label}: Excel={excel!r} / JSON={mine!r}")
        return ok


def _same(a, b, tol):
    a = None if a == "" else a
    b = None if b == "" else b
    if a == "-":
        a = None
    if b == "-":
        b = None
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return math.isclose(float(a), float(b), rel_tol=0, abs_tol=tol)
    return a == b


# ----------------------------------------------------------------------------
# Excel読み込み
# ----------------------------------------------------------------------------
def read_masters(wb):
    ws = wb["リスト"]
    mistakes = [ws.cell(r, 1).value for r in range(2, 40) if ws.cell(r, 1).value]
    courses = [ws.cell(r, 3).value for r in range(2, 40) if ws.cell(r, 3).value]
    return mistakes, courses


def read_court_layout(wb, course_names):
    """全校累計シートのヒートマップ配置(ラベル行12/14/16、B〜F列)を読み取る。Excelの配置をそのまま再現するため。"""
    ws = wb["全校累計"]
    merged = {}
    for rng in ws.merged_cells.ranges:
        if rng.min_row == rng.max_row:
            merged[(rng.min_row, rng.min_col)] = rng.max_col - rng.min_col + 1
    layout = {}
    for r in (12, 14, 16):
        for c in range(2, 7):  # B..F
            v = ws.cell(r, c).value
            if v in course_names:
                layout[v] = {"row": (r - 12) // 2, "col": c - 2, "span": merged.get((r, c), 1)}
    missing = [n for n in course_names if n not in layout]
    if missing:
        raise SystemExit(f"全校累計シートのヒートマップ配置を読み取れないコースがあります: {missing}")
    return layout


def read_rallies(wb):
    ws = wb["整形データ"]
    rallies = []
    for row in ws.iter_rows(min_row=2, max_col=15, values_only=True):
        if row[C_ID] in (None, ""):
            continue
        d = row[C_DATE]
        rallies.append({
            "match_id": row[C_ID],
            "date": d.date().isoformat() if isinstance(d, (dt.datetime, dt.date)) else None,
            "school": row[C_SCHOOL],
            "set": SET_NUM.get(row[C_SET]),
            "set_label": row[C_SET],
            "rally": row[C_RALLY],
            "side": row[C_SIDE],            # 自 / 相
            "my_miss": row[C_MYMISS] or None,
            "opp_miss": row[C_OPPMISS] or None,
            "score_course": row[C_SCORECOURSE] or None,
            "loss_course": row[C_LOSSCOURSE] or None,
            "check": row[C_CHECK] or None,
        })
    return rallies


def detect_school_sheets(wb, rep: Report):
    """学校別シートを自動検出する(管理用シートは除外し、構造で判定)。"""
    found = OrderedDict()
    for ws in wb.worksheets:
        if ws.title in ADMIN_SHEETS:
            continue
        name = ws["B3"].value
        is_school_layout = isinstance(ws["B9"].value, str) and ws["B9"].value.startswith("ヒートマップ") and ws["A3"].value == "校名"
        if not is_school_layout:
            rep.warn(f"シート「{ws.title}」は学校別シートの構造ではないため無視しました。")
            continue
        if not name:
            rep.log(f"  (雛形シート「{ws.title}」は校名が空のため対象外)")
            continue
        if name != ws.title:
            rep.warn(f"シート名「{ws.title}」と校名B3「{name}」が違います。校名B3を採用します。")
        found[str(name)] = ws
    return found


# ----------------------------------------------------------------------------
# 集計(Excelと同じ定義)
# ----------------------------------------------------------------------------
def build_matches(rallies):
    order, sets, meta = [], defaultdict(lambda: defaultdict(lambda: {"my": 0, "opp": 0})), {}
    for r in rallies:
        mid = r["match_id"]
        if mid not in meta:
            meta[mid] = {"date": r["date"], "school": r["school"]}
            order.append(mid)
        sets[mid][r["set"]]["my" if r["side"] == "自" else "opp"] += 1
    matches = []
    for i, mid in enumerate(order, 1):
        ss = [{"set": k, "my": v["my"], "opp": v["opp"]} for k, v in sorted(sets[mid].items()) if v["my"] + v["opp"] > 0]
        my_sets = sum(1 for s in ss if s["my"] > s["opp"])
        opp_sets = sum(1 for s in ss if s["my"] < s["opp"])
        result = "win" if my_sets > opp_sets else "loss" if my_sets < opp_sets else "draw"
        circled = {v: k for k, v in SET_NUM.items()}
        matches.append({
            "id": mid, "order": i, "date": meta[mid]["date"], "school": meta[mid]["school"],
            "sets": ss, "mySets": my_sets, "oppSets": opp_sets, "result": result,
            "scoreText": " ".join(f"{circled[s['set']]}{s['my']}-{s['opp']}" for s in ss),
        })
    return matches


def ratio(n, total):
    return None if not total else n / total


def mean(xs):
    return sum(xs) / len(xs) if xs else None


def course_block(rallies, key, course_names, matches_n=None):
    counts = {n: 0 for n in course_names}
    for r in rallies:
        if r[key] in counts:
            counts[r[key]] += 1
    total = sum(counts.values())
    items = [{"id": COURSE_IDS.get(n, n), "name": n, "count": counts[n], "ratio": ratio(counts[n], total)} for n in course_names]
    # 同数のときは表(リスト)の上にある方を上位にする(Excelの「並替用」列と同じ)
    ranked = sorted((i for i in range(len(items)) if items[i]["count"] >= 1), key=lambda i: (-items[i]["count"], i))
    return {"total": total, "items": items, "rankedIds": [items[i]["id"] for i in ranked], "top3": [items[i]["id"] for i in ranked[:3]]}


def mistake_block(rallies, key, mistake_names, sets_n):
    counts = {n: 0 for n in mistake_names}
    for r in rallies:
        if r[key] in counts:
            counts[r[key]] += 1
    total = sum(counts.values())
    items = [{"id": MISTAKE_IDS.get(n, n), "name": n, "count": counts[n], "ratio": ratio(counts[n], total),
              "perMatch": (counts[n] / sets_n) if sets_n else None} for n in mistake_names]
    return {"total": total, "perMatchTotal": (total / sets_n) if sets_n else None, "items": items}


def record_block(matches, rallies):
    n = len(matches)
    wins = sum(m["result"] == "win" for m in matches)
    losses = sum(m["result"] == "loss" for m in matches)
    draws = sum(m["result"] == "draw" for m in matches)
    pf = sum(1 for r in rallies if r["side"] == "自")
    pa = sum(1 for r in rallies if r["side"] == "相")
    sw = sum(m["mySets"] for m in matches)
    sl = sum(m["oppSets"] for m in matches)
    return {
        "matches": n, "wins": wins, "losses": losses, "draws": draws,
        "winRate": (wins / n) if n else None,          # Excel: 勝ち ÷ 試合数(引き分けも試合数に含む)
        "setsWon": sw, "setsLost": sl, "setRate": ratio(sw, sw + sl),
        "pointsFor": pf, "pointsAgainst": pa, "pointDiff": pf - pa,
        "myMistakes": sum(1 for r in rallies if r["my_miss"]),
        "opponentMistakes": sum(1 for r in rallies if r["opp_miss"]),
    }


def build_team(matches, rallies, mistake_names):
    per = []
    by_match = defaultdict(list)
    for r in rallies:
        by_match[r["match_id"]].append(r)
    for m in matches:
        rs = by_match[m["id"]]
        my = {MISTAKE_IDS.get(n, n): sum(1 for r in rs if r["my_miss"] == n) for n in mistake_names}
        opp = {MISTAKE_IDS.get(n, n): sum(1 for r in rs if r["opp_miss"] == n) for n in mistake_names}
        per.append({
            "id": m["id"], "order": m["order"], "date": m["date"], "school": m["school"], "result": m["result"],
            "scoreText": m["scoreText"],
            "pointsFor": sum(1 for r in rs if r["side"] == "自"), "pointsAgainst": sum(1 for r in rs if r["side"] == "相"),
            "mistakes": my, "mistakeTotal": sum(my.values()),
            "opponentMistakes": opp, "opponentMistakeTotal": sum(opp.values()),
        })
    n = len(per)
    set_count = sum(len(m["sets"]) for m in matches)
    recent_matches = matches[-3:]
    recent_set_count = sum(len(m["sets"]) for m in recent_matches)
    summary = []
    for name in mistake_names:
        mid = MISTAKE_IDS.get(name, name)
        series = [p["mistakes"][mid] for p in per]
        total = sum(series)
        recent3_avg = sum(series[-3:]) / recent_set_count if recent_set_count else None
        diff_from_prev = None
        if n >= 2:
            previous_sets = len(matches[-2]["sets"])
            latest_sets = len(matches[-1]["sets"])
            if previous_sets and latest_sets:
                diff_from_prev = series[-1] / latest_sets - series[-2] / previous_sets
        summary.append({
            "id": mid, "name": name, "total": total, "perMatch": mean(series),
            "perSet": (total / set_count) if set_count else None,
            "recent3Avg": recent3_avg,
            "diffFromPrev": diff_from_prev,
        })
    # 順位: 件数の多い順。同数は表の上にある方を上位(重複順位は作らない)
    order = sorted(range(len(summary)), key=lambda i: (-summary[i]["total"], i))
    for rank, i in enumerate(order, 1):
        summary[i]["rank"] = rank
    grand = sum(s["total"] for s in summary)
    for s in summary:
        s["ratio"] = ratio(s["total"], grand)
    return {
        "matches": per,
        "mistakes": summary,
        "rankedIds": [summary[i]["id"] for i in order],
        "recentMatchIds": [p["id"] for p in per[-3:]],
        "totals": {"mistakes": grand, "mistakesPerMatch": (grand / n) if n else None,
                   "mistakesPerSet": (grand / set_count) if set_count else None,
                   "pointsFor": sum(p["pointsFor"] for p in per), "pointsAgainst": sum(p["pointsAgainst"] for p in per)},
        "opponentMistakeTotal": sum(p["opponentMistakeTotal"] for p in per),
    }


# ----------------------------------------------------------------------------
# Excelとの照合
# ----------------------------------------------------------------------------
def verify(wb, rep, matches, rallies, overall, team, schools, school_sheets, mistake_names, course_names):
    rep.log("\n■ Excelの計算結果との照合")
    W = wb["全体"]
    rec = overall["record"]
    rep.check("全体 通算試合数 B37", W["B37"].value, rec["matches"])
    rep.check("全体 勝ち C37", W["C37"].value, rec["wins"])
    rep.check("全体 負け D37", W["D37"].value, rec["losses"])
    rep.check("全体 勝率 E37", W["E37"].value, rec["winRate"])
    rep.check("全体 取得セット B46", W["B46"].value, rec["setsWon"])
    rep.check("全体 失セット B47", W["B47"].value, rec["setsLost"])
    rep.check("全体 セット取得率 E42", W["E42"].value, rec["setRate"])
    rep.check("全体 通算得点 E43", W["E43"].value, rec["pointsFor"])
    rep.check("全体 通算失点 E44", W["E44"].value, rec["pointsAgainst"])
    rep.check("全体 得失点差 E45", W["E45"].value, rec["pointDiff"])
    rep.check("全体 自チーム総ミス E46", W["E46"].value, rec["myMistakes"])
    rep.check("全体 相手の総ミス E47", W["E47"].value, rec["opponentMistakes"])
    # 学校別成績表
    sch_by_name = {s["name"]: s for s in schools}
    for r in range(7, 37):
        name = W.cell(r, 1).value
        if not name:
            continue
        s = sch_by_name.get(name)
        if not s:
            rep.check(f"全体 学校表 {name} がJSONにある", True, False)
            continue
        rr = s["record"]
        rep.check(f"全体 {name} 試合数", W.cell(r, 2).value, rr["matches"])
        rep.check(f"全体 {name} 勝ち", W.cell(r, 3).value, rr["wins"])
        rep.check(f"全体 {name} 負け", W.cell(r, 4).value, rr["losses"])
        rep.check(f"全体 {name} 勝率", W.cell(r, 5).value, rr["winRate"])
    # 試合一覧
    for i, m in enumerate(matches):
        r = 52 + i
        rep.check(f"全体 試合{i+1} 試合ID", W.cell(r, 2).value, m["id"])
        rep.check(f"全体 試合{i+1} セットスコア", W.cell(r, 4).value, m["scoreText"])
        mark = {"win": "○", "loss": "×", "draw": "△"}[m["result"]]
        rep.check(f"全体 試合{i+1} 勝敗", W.cell(r, 8).value, mark)
    rep.check("全体 試合一覧の次の行が空", W.cell(52 + len(matches), 2).value if 52 + len(matches) <= 131 else "", "")

    # 自チーム
    T = wb["自チーム"]
    rep.check("自チーム 試合数 C4", T["C4"].value, len(team["matches"]))
    for j, m in enumerate(team["matches"]):
        col = 8 + j
        if col > 67:
            rep.warn("自チームシートの列(第60戦)を超える試合はExcel側と照合できません。")
            break
        rep.check(f"自チーム 第{j+1}戦 試合ID", T.cell(4, col).value, m["id"])
        for k, name in enumerate(mistake_names):
            rep.check(f"自チーム 第{j+1}戦 {name}", T.cell(8 + k, col).value, m["mistakes"][MISTAKE_IDS.get(name, name)])
            rep.check(f"自チーム 第{j+1}戦 相手の{name}", T.cell(86 + k, col).value, m["opponentMistakes"][MISTAKE_IDS.get(name, name)])
        rep.check(f"自チーム 第{j+1}戦 総ミス", T.cell(15, col).value, m["mistakeTotal"])
        rep.check(f"自チーム 第{j+1}戦 得点", T.cell(16, col).value, m["pointsFor"])
        rep.check(f"自チーム 第{j+1}戦 失点", T.cell(17, col).value, m["pointsAgainst"])
    for k, s in enumerate(team["mistakes"]):
        r = 8 + k
        rep.check(f"自チーム {s['name']} 累計", T.cell(r, 2).value, s["total"])
        rep.check(f"自チーム {s['name']} 1セット平均", T.cell(r, 3).value, s["perSet"])
        rep.check(f"自チーム {s['name']} 直近3試合の1セット平均", T.cell(r, 4).value, s["recent3Avg"])
        rep.check(f"自チーム {s['name']} 前試合比増減(1セット平均)", T.cell(r, 5).value, s["diffFromPrev"])
    rep.check("自チーム 総ミス累計", T["B15"].value, team["totals"]["mistakes"])
    rep.check("自チーム 総ミス1セット平均 C15", T["C15"].value, team["totals"]["mistakesPerSet"])
    ranked = team["rankedIds"]
    name_of = {s["id"]: s for s in team["mistakes"]}
    for i in range(len(ranked)):
        rep.check(f"自チーム ランキング{i+1}位 名称", T.cell(21 + i, 2).value, name_of[ranked[i]]["name"])
        rep.check(f"自チーム ランキング{i+1}位 件数", T.cell(21 + i, 3).value, name_of[ranked[i]]["total"])
    ranks_in_excel = [T.cell(8 + k, 6).value for k in range(len(mistake_names))]
    if len(set(ranks_in_excel)) == len(ranks_in_excel):
        for k, s in enumerate(team["mistakes"]):
            rep.check(f"自チーム {s['name']} 順位", ranks_in_excel[k], s["rank"])
    else:
        rep.log("  (自チームF列の順位に同順位があるため、順位の照合はランキング表(21〜27行)で行いました)")

    # 全校累計・学校別
    def verify_sheet(ws, label, rec_, scores, losses, opp):
        rep.check(f"{label} 対戦数", ws["B4"].value, rec_["matches"])
        rep.check(f"{label} 勝ち", ws["B5"].value, rec_["wins"])
        rep.check(f"{label} 負け", ws["B6"].value, rec_["losses"])
        rep.check(f"{label} 勝率", ws["B7"].value, rec_["winRate"])
        for i, it in enumerate(scores["items"]):
            rep.check(f"{label} 得点コース名 {it['name']}", ws.cell(21 + i, 2).value, it["name"])
            rep.check(f"{label} 得点コース件数 {it['name']}", ws.cell(21 + i, 5).value, it["count"])
            rep.check(f"{label} 得点コース構成比 {it['name']}", ws.cell(21 + i, 4).value if scores["total"] else 0, it["ratio"] if scores["total"] else 0)
        for i, it in enumerate(losses["items"]):
            rep.check(f"{label} 失点コース件数 {it['name']}", ws.cell(21 + i, 11).value, it["count"])
            rep.check(f"{label} 失点コース構成比 {it['name']}", ws.cell(21 + i, 10).value if losses["total"] else 0, it["ratio"] if losses["total"] else 0)
        rep.check(f"{label} 得点コース母数", ws["E32"].value, scores["total"])
        rep.check(f"{label} 失点コース母数", ws["K32"].value, losses["total"])
        for i, it in enumerate(opp["items"]):
            rep.check(f"{label} 相手ミス件数 {it['name']}", ws.cell(48 + i, 5).value, it["count"])
            rep.check(f"{label} 相手ミス構成比 {it['name']}", ws.cell(48 + i, 4).value if opp["total"] else 0, it["ratio"] if opp["total"] else 0)
            rep.check(f"{label} 相手ミス1セット平均 {it['name']}", ws.cell(48 + i, 6).value, it["perMatch"])
        rep.check(f"{label} 相手ミス母数", ws["E55"].value, opp["total"])
        # 最多コース1〜3位(Excelは「名称(0.0%)」の文字列)
        for blk, col, nm in ((scores, 3, "得点"), (losses, 9, "失点")):
            for k in range(3):
                cell = ws.cell(34 + k, col).value
                if k < len(blk["top3"]):
                    it = next(x for x in blk["items"] if x["id"] == blk["top3"][k])
                    mt = re.match(r"^(.*)\(([\d.]+)%\)$", str(cell or ""))
                    ok = bool(mt) and mt.group(1) == it["name"] and abs(float(mt.group(2)) - it["ratio"] * 100) <= 0.051
                    rep.check(f"{label} {nm}コース {k+1}位", True, ok)
                else:
                    rep.check(f"{label} {nm}コース {k+1}位(該当なし)", "-", cell)

    verify_sheet(wb["全校累計"], "全校累計", rec, overall["scoreCourses"], overall["lossCourses"], overall["opponentMistakes"])
    for s in schools:
        ws = school_sheets.get(s["name"])
        if ws is None:
            rep.warn(f"学校「{s['name']}」の学校別シートがありません(JSONは整形データから作成。メモは空になります)。")
            continue
        verify_sheet(ws, s["name"], s["record"], s["scoreCourses"], s["lossCourses"], s["opponentMistakes"])
    rep.log(f"  照合件数 {rep.checks} / 不一致 {rep.mismatches}")


# ----------------------------------------------------------------------------
# データ整合性チェック
# ----------------------------------------------------------------------------
def integrity(wb, rep, rallies, matches, school_names_in_list, school_sheets):
    rep.log("\n■ データ整合性チェック")
    n0 = len(rep.warnings)
    for r in rallies:
        if not (r["my_miss"] or r["opp_miss"] or r["score_course"] or r["loss_course"]):
            rep.warn(f"内訳(ミス・コース)が空のラリー: {r['match_id']} セット{r['set_label']} ラリー{r['rally']} ({r['side']}の得点)")
        if r["check"]:
            rep.warn(f"整形データの確認列: {r['match_id']} セット{r['set_label']} ラリー{r['rally']} → {r['check']}")
        if r["set"] is None:
            rep.warn(f"セットを判別できないラリー: {r['match_id']} ({r['set_label']})")
        if r["date"] is None:
            rep.warn(f"試合日が未入力: {r['match_id']}")
    # セット取込の枠一覧(最終スコア)と整形データのラリー数の突き合わせ
    S = wb["セット取込"]
    counts = defaultdict(int)
    for r in rallies:
        counts[(r["match_id"], r["set_label"])] += 1
    for row in range(12, 172):
        school, setl, date, my, opp, status = (S.cell(row, c).value for c in (19, 20, 21, 23, 24, 25))
        if status in (None, "空き", "OK"):
            pass
        else:
            rep.warn(f"セット取込 枠{row-11}: 状態が「{status}」です")
        if status == "OK" and isinstance(date, (dt.datetime, dt.date)):
            key = (f"{date:%Y%m%d}_{school}", setl)
            if counts.get(key, 0) != (my or 0) + (opp or 0):
                rep.warn(f"セットスコア不一致: {school} {date:%Y/%m/%d} {setl} 入力側の最終スコア {my}-{opp} / 記録行数 {counts.get(key, 0)}")
    if S["L3"].value:
        rep.warn(f"凡ミス不一致の枠が {S['L3'].value} 件あります(セット取込L3)")
    # 学校
    in_matches = list(OrderedDict.fromkeys(m["school"] for m in matches))
    for name in in_matches:
        if name not in school_sheets:
            rep.warn(f"試合データのある学校「{name}」に学校別シートがありません(傾向メモなし)。")
    for name in school_sheets:
        if name not in in_matches:
            rep.log(f"  (学校別シート「{name}」はまだ試合データがありません。ドロップダウンには表示されます)")
    # 日付順
    dates = [m["date"] for m in matches if m["date"]]
    if dates != sorted(dates):
        rep.warn("試合が日付順に並んでいません。自チームの「前試合比」「直近3試合」は取込順基準です。")
    for m in matches:
        if m["result"] == "draw":
            rep.log(f"  (情報) 引き分け(△): {m['id']} {m['scoreText']} ※セットが未取込の可能性も含め、Excelの判定どおり引き分けとして扱います")
    if len(rep.warnings) == n0:
        rep.log("  問題は見つかりませんでした。")


NAME_PATTERN = re.compile(r"[぀-ヿ一-鿿ー]{1,6}(さん|くん|君|ちゃん|先生|選手)")


def memo_review(schools, overall_memos, path: Path):
    lines = ["傾向メモ確認用ファイル(公開前に個人を特定できる記述がないか確認してください)",
             "※「★」は人名らしい表現を自動検出した行です(見落としもあり得ます。必ず目視で確認してください)", ""]
    flagged = 0
    for label, memos in [("【全校累計】", overall_memos)] + [(f"【{s['name']}】", s["memos"]) for s in schools]:
        for key, title in (("score", "得点傾向メモ"), ("loss", "失点傾向メモ")):
            text = memos.get(key)
            lines.append(f"{label} {title}")
            if not text:
                lines.append("   (なし)")
                continue
            for ln in str(text).splitlines():
                hit = NAME_PATTERN.search(ln)
                flagged += 1 if hit else 0
                lines.append(f"  {'★' if hit else '  '} {ln}")
        lines.append("")
    lines.insert(2, f"自動検出: {flagged} 行")
    path.write_text("\n".join(lines), encoding="utf-8")
    return flagged


# ----------------------------------------------------------------------------
# メイン
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="PTAバレー分析レポート Excel → JSON")
    ap.add_argument("xlsx", help="Excelファイル(Excelで保存済みのもの)")
    ap.add_argument("--out", default="public/data", help="JSON出力先(既定: public/data)")
    ap.add_argument("--report-dir", default="scripts/excel_to_json/out", help="レポート出力先")
    ap.add_argument("--no-strict", action="store_true", help="照合で不一致があってもエラー終了しない")
    ap.add_argument("--exclude-memos", action="store_true", help="傾向メモを公開JSONに含めない")
    a = ap.parse_args()

    rep = Report()
    rep.log(f"■ 読み込み: {a.xlsx}")
    wb = load_workbook(a.xlsx, data_only=True)
    missing = [s for s in ("全体", "全校累計", "自チーム", "セット取込", "整形データ", "リスト") if s not in wb.sheetnames]
    if missing:
        raise SystemExit(f"必要なシートがありません: {missing}")
    if wb["セット取込"]["F3"].value is None or wb["全体"]["B37"].value is None:
        raise SystemExit("Excelに計算結果が保存されていません。Excelで開いて上書き保存してから、もう一度実行してください。")

    mistake_names, course_names = read_masters(wb)
    layout = read_court_layout(wb, course_names)
    rallies = read_rallies(wb)
    if not rallies:
        raise SystemExit("整形データにラリーがありません。")
    matches = build_matches(rallies)
    school_sheets = detect_school_sheets(wb, rep)

    # 学校の並び: リスト!E列(取込順)。シートだけある学校は後ろに追加
    list_ws = wb["リスト"]
    list_schools = [list_ws.cell(r, 5).value for r in range(2, 40) if list_ws.cell(r, 5).value]
    school_names = list(OrderedDict.fromkeys(list_schools + list(school_sheets.keys())))

    team_name_m = re.search(r"【全体】(.+)$", str(wb["全体"]["A1"].value or ""))
    team_name = team_name_m.group(1).strip() if team_name_m else "自チーム"

    def sheet_memo(name, cell):
        ws = school_sheets.get(name)
        v = ws[cell].value if ws is not None else None
        return None if (a.exclude_memos or v in (None, "")) else str(v)

    schools = []
    for i, name in enumerate(school_names, 1):
        ms = [m for m in matches if m["school"] == name]
        rs = [r for r in rallies if r["school"] == name]
        sets_n = sum(len(m["sets"]) for m in ms)
        schools.append({
            "id": name, "name": name, "order": i,
            "record": record_block(ms, rs),
            "scoreCourses": course_block(rs, "score_course", course_names),
            "lossCourses": course_block(rs, "loss_course", course_names),     # 画面では未使用(将来拡張用に保持)
            "opponentMistakes": mistake_block(rs, "opp_miss", mistake_names, sets_n),
            "matchIds": [m["id"] for m in ms],
            "memos": {"score": sheet_memo(name, "B39"), "loss": sheet_memo(name, "H39")},
        })

    overall_memos = {"score": None, "loss": None}
    if not a.exclude_memos:
        ws = wb["全校累計"]
        overall_memos = {"score": ws["B39"].value or None, "loss": ws["H39"].value or None}

    overall = {
        "teamName": team_name,
        "record": record_block(matches, rallies),
        "schoolRecords": [{"id": s["id"], "name": s["name"], **s["record"]} for s in schools],
        "scoreCourses": course_block(rallies, "score_course", course_names),
        "lossCourses": course_block(rallies, "loss_course", course_names),
        "opponentMistakes": mistake_block(rallies, "opp_miss", mistake_names, sum(len(m["sets"]) for m in matches)),
        "memos": overall_memos,
    }
    team = build_team(matches, rallies, mistake_names)

    meta = {
        "title": f"{team_name} PTAバレー分析レポート",
        "teamName": team_name,
        "generatedAt": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "sourceFile": Path(a.xlsx).name,
        "counts": {"matches": len(matches), "schools": len(schools), "sets": sum(len(m["sets"]) for m in matches)},
        "latestMatchDate": max((m["date"] for m in matches if m["date"]), default=None),
        "masters": {
            "courses": [{"id": COURSE_IDS.get(n, n), "name": n, "order": i, **layout[n]} for i, n in enumerate(course_names)],
            "mistakes": [{"id": MISTAKE_IDS.get(n, n), "name": n, "order": i} for i, n in enumerate(mistake_names)],
            "resultLabels": {"win": "勝ち", "loss": "負け", "draw": "引き分け"},
        },
        "definitions": {
            "winRate": "勝ち ÷ 試合数(引き分けも試合数に含む)",
            "courseRatio": "コース名が記録された得点(または失点)の中での割合",
            "rankTie": "同数のときは一覧の上にある項目を上位とする",
        },
    }

    verify(wb, rep, matches, rallies, overall, team, schools, school_sheets, mistake_names, course_names)
    integrity(wb, rep, rallies, matches, list_schools, school_sheets)

    meta["checks"] = {"verified": rep.checks, "mismatches": rep.mismatches, "warnings": len(rep.warnings)}

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rd = Path(a.report_dir)
    rd.mkdir(parents=True, exist_ok=True)

    def dump(name, obj):
        (out / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    dump("meta.json", meta)
    dump("overall.json", overall)
    dump("team.json", team)
    dump("schools.json", {"schools": schools})
    dump("matches.json", {"matches": matches})
    flagged = memo_review(schools, overall_memos, rd / "memo_review.txt")
    rep.log(f"\n■ 出力: {out}/ (meta, overall, team, schools, matches)")
    rep.log(f"■ 傾向メモ確認用: {rd / 'memo_review.txt'} (人名らしい表現 {flagged} 行)")
    (rd / "convert_report.txt").write_text("\n".join(rep.lines) + "\n", encoding="utf-8")

    if rep.mismatches and not a.no_strict:
        print(f"\n照合で {rep.mismatches} 件の不一致があります。JSONは出力しましたが、公開前に必ず原因を確認してください。", file=sys.stderr)
        sys.exit(1)
    print("\n完了しました。")


if __name__ == "__main__":
    main()
