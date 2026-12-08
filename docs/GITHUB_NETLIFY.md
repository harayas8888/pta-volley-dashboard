# GitHubへの登録・Netlifyでの公開手順

## 1. GitHubに登録する(初回のみ)
1. GitHubで新しいリポジトリを作成する(例 `pta-volley-dashboard`)。**Private推奨**。
2. プロジェクトのフォルダで:
   ```bash
   git init
   git add .
   git commit -m "初回登録"
   git branch -M main
   git remote add origin https://github.com/<ユーザー名>/pta-volley-dashboard.git
   git push -u origin main
   ```
3. `git status` で `*.xlsx` や `scripts/excel_to_json/out/` が **含まれていない** ことを確認する(`.gitignore`済み。Excelにはラリー単位データ・メンバー表が含まれるため上げない)。

## 2. Netlifyで公開する(初回のみ)
1. [Netlify](https://www.netlify.com/) にログインし、「Add new site」→「Import an existing project」→ GitHubのリポジトリを選ぶ。
2. 設定は `netlify.toml` から読み込まれます(Build command: `npm run build` / Publish directory: `dist`)。
3. 「Site configuration」→「Environment variables」に追加:
   - `VITE_SITE_URL` = 公開URL(例 `https://toryo-volley.netlify.app`)※末尾スラッシュなし
   - LINEで共有したときのOGP画像(絶対URL)に使われます。設定後に再デプロイしてください。
4. 公開URLをLINEに貼って、タイトル・説明・画像が出るか確認する。表示が古い場合は [LINE Developers の Page Cache](https://developers.line.biz/) 等でキャッシュを更新するか、URLの末尾に `?v=2` を付けて共有する。

## 3. 更新を反映する(毎回)
`public/data/` のJSONをコミットして `git push` するだけで、Netlifyが自動でビルドして公開します。
データJSONは `no-cache` 設定のため、メンバーの画面にもすぐ反映されます。

## 4. 補足
- ログイン不要の閲覧方式です。**URLを知っている人は誰でも閲覧できます**(`noindex` 設定で検索には出にくくしています)。より厳密に制限したい場合は、Netlifyのパスワード保護(有料プラン)等を検討してください。
- URLの `#/school/有松中` のようにハッシュ付きで共有すると、特定の学校の画面を直接開けます。
- 独自ドメインや公開範囲の変更はNetlifyの設定画面から行えます。
