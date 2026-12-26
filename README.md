# 東陵中 PTAバレー分析ダッシュボード

PTAバレーのメンバーが、LINEで共有したURLからスマホ・PCで **各校の成績・得点コース・ミス傾向** を確認し、夏の大会の狙い目を把握するための分析Webアプリです。
元データは Excel(`東陵中PTAバレー分析レポート2027.xlsx`)で、**Excel → JSON → Webアプリ** の流れで表示します。

- 画面: 全体分析 / 自チーム分析 / 他校分析(学校はドロップダウンで切替)
- 技術: React 18 + Vite + Recharts(グラフ)/ Python 3 + openpyxl(Excel→JSON変換)
- 公開: GitHub Pages(ログイン不要の閲覧のみ、GitHub Actionsで自動デプロイ)
- 学校名・数値はすべて `public/data/*.json` にあり、プログラムには書いていません。**学校が増えてもJSONを更新するだけ**で画面に反映されます。

---

## 1. 最短で動かす(ローカル)

```bash
# 前提: Node.js 18以上 / (データ更新時のみ) Python 3.9以上
npm install
npm run dev          # http://localhost:5173 を開く
```

初期データ(`public/data/`)は同梱済みなので、Pythonなしでもそのまま表示できます。

```bash
npm run build        # 本番用ビルド(dist/ に出力)
npm run preview      # ビルド結果の確認
```

## 2. データ更新手順(Excelを更新したとき)

開始前に `main` ブランチで作業ツリーがクリーンであることを確認します。未コミットの変更があれば、先に整理してください。

1. Excelに新しい試合データを取り込み、**Excelで開いて上書き保存**する(計算結果がファイルに保存されている必要があります)。
2. Excelを `data-source/` に置く(例: `data-source/東陵中PTAバレー分析レポート2027.xlsx`)。
3. VS CodeのCopilotチャットから、Excelの構成確認と変換を個別に依頼する。変換コマンドは次のとおりです。
   ```bash
   pip install openpyxl          # 初回のみ
   python scripts/excel_to_json/convert.py data-source/東陵中PTAバレー分析レポート2027.xlsx
   ```
4. Copilotチャットで変換結果とExcelとの照合結果を確認する。
   - `照合件数 N / 不一致 0` → Excelの数値とJSONが一致しています。**不一致があるとエラー終了**します。
   - `[注意]` → データ整合性の警告(内訳が空のラリー、セットスコア不一致など)。Excelを直して再実行してください。
   - `scripts/excel_to_json/out/memo_review.txt` → **公開前に傾向メモを必ず目視確認**(人名らしい表現は★で表示)。
5. Gitの変更一覧と差分を確認し、元Excelや個人情報、今回の更新と無関係な変更が含まれていないことを確認する。元ExcelはGitHubへ登録しません。
6. Copilotチャットで対象となる変更済みJSONだけをステージし、ステージ済み差分を確認する。コミットとプッシュはそれぞれ明示的に依頼し、確認を分けて行います。
7. `main` ブランチへプッシュすると、GitHub Actionsが自動でビルド・公開します(数分かかる場合があります)。

**安全確認**: 変換後の変更に `public/data/` 内のJSON以外や予期しない差分があれば、ステージせず原因を確認してください。ステージ済みファイルも今回変更したJSONだけであることを確認します。

初回のみ、GitHubリポジトリの **Settings → Pages → Build and deployment → Source** で **GitHub Actions** を選択してください。公開URLは `https://<GitHubユーザー名>.github.io/pta-volley-dashboard/` です。

詳しくは [docs/UPDATE_GUIDE.md](docs/UPDATE_GUIDE.md)、JSONの構造は [docs/DATA_SCHEMA.md](docs/DATA_SCHEMA.md) を参照してください。

## 3. フォルダ構成

```
├─ public/
│   ├─ data/                 公開データ(JSON): meta / overall / team / schools / matches
│   └─ ogp.png               LINE共有用の画像(1200x630)
├─ scripts/
│   ├─ excel_to_json/convert.py   Excel→JSON変換(+Excelとの照合・整合性チェック)
│   ├─ make_ogp.py                OGP画像の生成
│   └─ qa/                        ブラウザでの動作確認スクリプト(任意)
├─ src/
│   ├─ App.jsx, main.jsx          画面の切替・データ読込
│   ├─ pages/                     OverallPage(全体分析) / TeamPage(自チーム分析) / SchoolPage(他校分析)
│   ├─ components/                Card, StatCard, CourtHeatmap(コート型), TopRanks, MemoCard, SchoolSelect, Delta, Layout …
│   ├─ charts/                    RadarChartCard, RankBarChart, TrendLineChart, theme(配色)
│   ├─ hooks/                     useDashboardData(JSON読込), useHashRoute(URL #/overall など)
│   ├─ utils/                     format(数値表示), colors(ヒートマップ色), labels(レーダー項目名の改行)
│   └─ styles/app.css             デザイン(ホワイト基調 + ネイビー/ブルー/オレンジ)
├─ docs/                          DATA_SCHEMA / UPDATE_GUIDE
├─ data-source/                   元のExcelを置く場所(GitHubには上げない: .gitignore済み)
├─ index.html                     タイトル・OGP設定
└─ .github/workflows/deploy.yml   GitHub Pagesへの自動デプロイ設定
```

## 4. 画面とデータの対応

| 画面 | 使うJSON | Excelの元シート |
|---|---|---|
| 全体分析 | `overall.json`, `meta.json` | 全体 / 全校累計 |
| 自チーム分析 | `team.json`, `meta.json` | 自チーム |
| 他校分析 | `schools.json`, `matches.json`, `meta.json` | 各学校別シート |

URLは `#/overall`、`#/team`、`#/school/有松中` の形式です(`#/school/学校名` でその学校を直接開けます。LINEでの共有に便利です)。

## 5. Excelの集計ロジック(変更しないこと)

Webアプリの数値は **Excelと同じ定義** です。勝手に変えないでください。

- **勝率** = 勝ち ÷ 試合数(**引き分けも試合数に含む**)。試合数0なら「—」。
- **勝敗** = 各セットの得点の大小でセット数を比較(○/×/△)。目標点やデュースは判定しない。
- **コース構成比** = そのコースの件数 ÷ **コース名が記録された得点(または失点)の合計**。通算得点の総数ではない。
- **ランキング** = 件数の多い順。**同数のときは一覧の上にある項目を上位**(コースはExcelの表順、ミスは ドリ→打ち込み→…の順)。件数0のコースはランキングに出さない。
- **自チームのミス**: 直近3試合平均 = 最新から遡って最大3試合の平均 / 前試合比 = 最新試合 − その1つ前(いずれも**取込順**基準)。
- **ヒートマップ配置**はExcelの「全校累計」シートと同じ(ネットは下側)。`meta.json` の `masters.courses` の `row/col/span` で定義。
- **他校分析では失点コースのヒートマップは表示しない**(データは `lossCourses` として保持。相手アタックの「レーダーチャート」には使用)。
- **データが無い場合は0と表示しない**(「—」または「データなし」)。

## 6. 品質確認(任意・自動テスト)

```bash
pip install playwright && playwright install chromium   # 初回のみ
npm run build
# 画面の数値とExcelの照合(全10校のヒートマップ・凡ミス・メモ・自チーム指標など)
bash scripts/qa/with_server.sh python3 scripts/qa/check_numbers.py data-source/東陵中PTAバレー分析レポート2027.xlsx
# データ無しの表示・学校追加・スマホ幅(360px)で横にはみ出さないか
bash scripts/qa/with_server.sh python3 scripts/qa/check_edge.py
# スクリーンショット(スマホ/PC)
bash scripts/qa/with_server.sh python3 scripts/qa/shots.py /tmp/shots
```

## 7. 公開前チェック(個人情報)

- 公開JSONには**ラリー単位の生データは含みません**(集計結果と、学校別の傾向メモのみ)。
- 傾向メモに児童の呼び名・特徴などが含まれる場合があります。`memo_review.txt` で必ず確認し、不要なら `--exclude-memos` オプションでメモ抜きのJSONを作れます。
- 元のExcel(ラリー単位データ・メンバー表を含む)は `.gitignore` によりGitHubへ上がりません。
- `index.html` に `noindex` を設定しています(検索エンジンに出さない)。URLを知っている人だけが閲覧できる方式で、パスワード認証ではありません。

## 8. 未確定事項(引き継ぎメモ)

- OGP画像の絶対URLはGitHub Actionsのビルド時にGitHub Pagesの公開URLへ設定されます。
- 「相手アタッカーへの注意点」はExcelに専用欄がなく、**失点傾向メモ**の内容として表示しています(カード下に注記あり)。専用欄が増えた場合は変換プログラムと `SchoolPage.jsx` を拡張してください。
- 全校累計の傾向メモ(Excel `全校累計!B39` / `H39`)は現在空欄のため「未登録」と表示されます。
- 自チームシートのExcelは60試合分の列までですが、JSON/Webアプリに試合数の上限はありません(Excel照合は60試合まで)。
- 引き分け(△)は、Excelの判定どおり「セット数が同じ」試合です(例: 神の倉中戦はセット②が未取込のため△)。

GitHub Copilotで開発を続ける場合は [.github/copilot-instructions.md](.github/copilot-instructions.md) も読み込まれます。
