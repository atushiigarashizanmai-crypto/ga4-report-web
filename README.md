# GA4 レポート AI システム — Web版

GA4アクセス解析レポートの管理・AI要約生成をブラウザから行えるWebアプリケーションです。

## ローカルで動かす

```bash
# 1. リポジトリをクローン
cd ga4-report-web

# 2. 仮想環境を作成
python3 -m venv .venv
source .venv/bin/activate   # Macの場合

# 3. パッケージインストール
pip install -r requirements.txt

# 4. 環境変数を設定
cp .env.example .env
# .env を開いて FLASK_SECRET_KEY と ADMIN_PASSWORD を設定

# 5. 起動
python run.py
# → http://localhost:5000 にアクセス
# → ユーザー名: admin / パスワード: .envで設定した値
```

## Railwayにデプロイする

### 手順

1. **GitHubにリポジトリを作成してpush**
   ```bash
   git init
   git add .
   git commit -m "初回コミット"
   git remote add origin https://github.com/あなたのユーザー名/ga4-report-web.git
   git push -u origin main
   ```

2. **Railwayアカウント作成**
   - https://railway.app にアクセス
   - GitHubアカウントでサインアップ

3. **新規プロジェクト作成**
   - 「New Project」→「Deploy from GitHub repo」
   - 先ほどのリポジトリを選択

4. **PostgreSQLを追加**
   - プロジェクト画面で「+ New」→「Database」→「PostgreSQL」
   - DATABASE_URL が自動設定される

5. **環境変数を設定**
   - Webサービスの「Variables」タブで以下を設定:
     - `FLASK_SECRET_KEY` = ランダムな文字列（32文字以上推奨）
     - `FLASK_ENV` = `production`
     - `ADMIN_USERNAME` = 管理者ユーザー名
     - `ADMIN_PASSWORD` = 管理者パスワード
     - `OPENAI_API_KEY` = OpenAIのAPIキー

6. **デプロイ確認**
   - 数分で自動デプロイされる
   - 「Settings」→「Domains」で公開URLを設定
   - URLにアクセスしてログイン画面が表示されればOK

### 月額費用の目安
- Railway: 無料枠あり（月$5のHobbyプラン推奨）
- PostgreSQL: Railwayの無料枠に含まれる
- OpenAI API: 使用量に応じて（月数百円程度）

## 機能一覧

| ページ | URL | 機能 |
|--------|-----|------|
| ダッシュボード | / | 顧客一覧・概要表示 |
| 顧客設定 | /clients/{id}/setup | 基本情報・KPI・SEO設定 |
| 月次レポート | /clients/{id}/monthly | PDF取込→抽出→レポート生成 |
| グラフ | /clients/{id}/graph | 指標の推移グラフ |
| SEO | /clients/{id}/seo | Search Console CSV取込 |
| 打ち合わせ | /clients/{id}/meetings | 打ち合わせ記録管理 |
| 施策 | /clients/{id}/actions | 改善施策の管理 |
| 管理 | /admin/backups | バックアップ・API確認 |

## 技術スタック

- **バックエンド:** Flask + SQLAlchemy
- **フロントエンド:** Jinja2 + Tailwind CSS + Alpine.js + Chart.js
- **データベース:** SQLite（開発） / PostgreSQL（本番）
- **AI:** OpenAI API
- **PDF処理:** pdfplumber
