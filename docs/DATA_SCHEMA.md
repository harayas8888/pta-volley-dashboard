# JSONデータ構造の説明書

`public/data/` の5ファイル。すべて `convert.py` が自動生成します(手で編集しない)。数値は割合を **0〜1の小数**(例: 27.4% → 0.274)で持ち、画面側で % に整形します。
**値が無い場合は `null`**(0にはしません)。

## 共通ルール
- 学校の `id` は学校名そのもの(例 `"有松中"`)。学校別シートの校名(B3)と一致します。
- コースID・ミスIDはASCII固定(下表)。表示名は `name`。
- 日付は `YYYY-MM-DD`。試合IDは Excelの試合ID(`yyyymmdd_校名`)。
- ランキングの同数は **一覧の上にある項目が上位**。

| コース名 | id | | ミス種別 | id |
|---|---|---|---|---|
| ライトコーナー | right_corner | | ドリ | dori |
| バックバック | back_back | | 打ち込み | uchikomi |
| レフトコーナー | left_corner | | アウト | out |
| ライトアタッカー越え | right_over | | お見合い | omiai |
| ライト三角 | right_triangle | | サーブミス | serve_miss |
| バクセン前 | baksen_front | | レシーブミス | receive_miss |
| レフト三角 | left_triangle | | パスミス | pass_miss |
| レフトアタッカー越え | left_over | | | |
| ライトアタッカー前 | right_front | | | |
| レフトアタッカー前 | left_front | | | |
| セッター前 | setter_front | | | |

## meta.json(全体の設定・マスタ)
| キー | 内容 |
|---|---|
| `title`, `teamName` | 画面タイトル、自チーム名(Excel `全体!A1` の【全体】以降) |
| `generatedAt`, `sourceFile`, `latestMatchDate` | 生成日時、元Excel名、最新試合日 |
| `counts` | `matches`(試合数)/`schools`/`sets` |
| `masters.courses[]` | `id, name, order, row, col, span` ヒートマップ配置(row 0〜2、col 0〜4、span=横の結合幅。Excel全校累計シートから自動取得) |
| `masters.mistakes[]` | `id, name, order`(Excelの表示順) |
| `definitions` | 勝率・構成比・同数順位の定義文 |
| `checks` | 変換時の照合件数 `verified` / `mismatches` / `warnings` |

## overall.json(全体データ + 全校累計データ)
- `record`: `matches, wins, losses, draws, winRate, setsWon, setsLost, setRate, pointsFor, pointsAgainst, pointDiff, myMistakes, opponentMistakes`
- `schoolRecords[]`: 学校別の `id, name, matches, wins, losses, draws, winRate …`(全体分析の対戦成績表)
- `scoreCourses` / `lossCourses`: 全校累計のコース集計(下の「コースブロック」)
- `opponentMistakes`: 全校累計の相手校の凡ミス(下の「ミスブロック」)
- `memos`: `score`(得点傾向メモ)/`loss`(失点傾向メモ)。未記入は `null`

**コースブロック**: `{ total, items[], rankedIds[], top3[] }`
- `total`: コース名が記録された件数の合計(構成比の母数)
- `items[]`: マスタ順の `{ id, name, count, ratio }`(`ratio = count/total`、total=0なら `null`)
- `rankedIds`: 件数1以上のコースを件数降順(同数はマスタ順)に並べたid
- `top3`: その上位3件

**ミスブロック**: `{ total, perMatchTotal, items[] }` / `items[]`: `{ id, name, count, ratio, perMatch }`。相手ミスの `perMatch` は既存キー名を維持し、Excelの「1セット平均」と同じ `count ÷ セット数` を格納します。

## team.json(自チームデータ)
- `matches[]`(試合順=取込順): `id, order, date, school, result(win|loss|draw), scoreText, pointsFor, pointsAgainst, mistakes{ミスid:件数}, mistakeTotal, opponentMistakes{…}, opponentMistakeTotal`
  → **試合を追加すると行が増えるだけで、推移グラフに自動反映**されます。
- `mistakes[]`: Excelと同じ集計。`id, name, total, perMatch, perSet, recent3Avg, diffFromPrev, rank, ratio`
  - `perMatch`: 1試合あたりの平均 / `perSet`: 1セットあたりの平均(総ミス件数 ÷ 総セット数。総セット数0なら `null`)
  - `recent3Avg`: 直近最大3試合のミス合計 ÷ その期間のセット数 / `diffFromPrev`: 最新試合とその1つ前の「1セット平均」の差(2試合未満または対象試合にセットがない場合は `null`) / `rank`: 重複しない1〜7位
- `rankedIds[]`: 件数降順のミスid(同数はExcelの表順)
- `recentMatchIds[]`: 直近3試合の試合ID
- `totals`: `mistakes, mistakesPerMatch, mistakesPerSet, pointsFor, pointsAgainst`
  - `mistakesPerMatch`: 総ミス数 ÷ 試合数 / `mistakesPerSet`: 総ミス数 ÷ 総セット数(総セット数0なら `null`)
- `opponentMistakeTotal`: 相手チームのミス総数(参考。画面では自チームのミスと混同しないよう非表示)

## schools.json(学校別データ)
`{ "schools": [ … ] }`。各学校:
- `id, name, order`(順序はExcel `リスト` の取込順。ドロップダウンの並び)
- `record`: 全体と同じ形式(対戦数・勝・負・引分・勝率・得失点など)
- `scoreCourses`: **自チームの得点コース**(ヒートマップ・ランキング・レーダー)
- `lossCourses`: 失点コース(相手アタックのコース)。画面ではレーダーのみ使用、ヒートマップは非表示(将来拡張用に保持)
- `opponentMistakes`: 相手校の凡ミス(レーダー・表)
- `matchIds[]`: この学校との試合ID
- `memos`: `{ score, loss }`(Excel学校別シートの B39 / H39。未記入は `null`)

## matches.json(試合データ)
`matches[]`: `id, order, date, school, sets[{set,my,opp}], mySets, oppSets, result, scoreText`。
`result` は Excelの ○/×/△ に対応(win/loss/draw)。`scoreText` はExcelの「①11-14 ②15-11 …」と同じ表記。

## 学校が追加されたとき
Excelに学校別シート(雛形をコピーして校名B3を入力)を追加し、変換を実行するだけです。管理用シート(全体・全校累計・自チーム・相手校テンプレ・セット取込・整形データ・リスト)は **学校別シートとして誤認しません**(`ADMIN_SHEETS` で除外し、さらに「B9が『ヒートマップ…』かつ A3が『校名』」という構造で判定)。
試合データがあるのにシートが無い学校は、整形データから集計してJSONに出力し(メモは空)、変換時に警告します。
