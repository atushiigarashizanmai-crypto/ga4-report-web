"""
Railway CLI を使ったデプロイスクリプト
Thonny でこのファイルを開いて実行してください。

事前準備: Railway にブラウザでログイン済みであること
"""
import subprocess
import sys
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

def run(cmd, check=True, input_text=None):
    print(f"\n  $ {cmd}")
    result = subprocess.run(
        cmd, shell=True, capture_output=True, text=True,
        cwd=str(HERE), input=input_text
    )
    if result.stdout:
        print(result.stdout.strip())
    if result.stderr and result.returncode != 0:
        print(result.stderr.strip())
    return result

def check_npm():
    r = run("npm --version", check=False)
    return r.returncode == 0

def check_railway():
    r = run("railway --version", check=False)
    return r.returncode == 0

def install_railway():
    print("\n📦 Railway CLI をインストールします...")
    # npm でインストール
    r = run("npm install -g @railway/cli", check=False)
    if r.returncode == 0:
        return True
    # npm がなければ brew を試す
    print("  npm が使えないため brew を試します...")
    r = run("brew install railway", check=False)
    return r.returncode == 0

def main():
    print("=" * 55)
    print("  GA4 Report AI — Railway デプロイ")
    print("=" * 55)

    # Step 1: Railway CLI の確認・インストール
    print("\n【Step 1】Railway CLI の確認")
    if check_railway():
        r = run("railway --version")
        print("✅ Railway CLI が使えます")
    elif check_npm():
        print("  npm は使えます。Railway CLI をインストールします...")
        if install_railway():
            print("✅ Railway CLI のインストール完了")
        else:
            print("❌ インストール失敗")
            return
    else:
        print("❌ npm も Railway CLI も見つかりません")
        print("\n以下のいずれかを実行してください：")
        print("  1. https://nodejs.org からNode.jsをインストールしてnpmを使えるようにする")
        print("  2. https://brew.sh からHomebrewをインストールして「brew install railway」を実行")
        print("\nインストール後、このスクリプトを再実行してください。")
        return

    # Step 2: Railway にログイン
    print("\n【Step 2】Railway ログイン確認")
    r = run("railway whoami", check=False)
    if r.returncode != 0:
        print("  ブラウザでログインします...")
        print("  ブラウザが開いたら Railway にログインしてください")
        subprocess.run("railway login", shell=True, cwd=str(HERE))
    else:
        print(f"✅ ログイン済み: {r.stdout.strip()}")

    # Step 3: プロジェクトをリンク
    print("\n【Step 3】Railway プロジェクトへのリンク")
    r = run("railway status", check=False)
    if "Project" in r.stdout and "virtuous" in r.stdout.lower():
        print("✅ すでにプロジェクトにリンクされています")
    else:
        print("  プロジェクトを選択します...")
        # railway link は対話型なので subprocess で実行
        subprocess.run("railway link", shell=True, cwd=str(HERE))

    # Step 4: 環境変数の設定
    print("\n【Step 4】環境変数の設定")
    print("  ※ OPENAI_API_KEY は別途入力が必要です")

    openai_key = input("\nOpenAI API キー (sk-...) を入力してください: ").strip()

    env_vars = {
        "FLASK_ENV": "production",
        "FLASK_SECRET_KEY": "ga4report2026xK9mPqZvNwRjLbTsHyAeD8cF3",
        "ADMIN_USERNAME": "admin",
        "ADMIN_PASSWORD": "zanmai2026!",
    }

    if openai_key:
        env_vars["OPENAI_API_KEY"] = openai_key

    print("\n  環境変数を設定中...")
    for key, value in env_vars.items():
        r = run(f'railway variables set {key}="{value}"', check=False)
        if r.returncode == 0:
            print(f"  ✅ {key}")
        else:
            print(f"  ❌ {key}: {r.stderr.strip()[:50]}")

    # Step 5: PostgreSQL の確認・追加
    print("\n【Step 5】PostgreSQL の確認")
    r = run("railway variables", check=False)
    if "DATABASE_URL" in r.stdout:
        print("✅ PostgreSQL はすでに接続されています")
    else:
        print("  PostgreSQL を追加します...")
        r = run("railway add --plugin postgresql", check=False)
        if r.returncode == 0:
            print("✅ PostgreSQL を追加しました")
        else:
            print("⚠️  CLIでの追加に失敗しました。ブラウザで手動追加してください")

    # Step 6: デプロイ
    print("\n【Step 6】デプロイ")
    print("  デプロイを開始します（数分かかります）...")
    r = run("railway up --detach", check=False)

    if r.returncode == 0:
        print("\n✅ デプロイが開始されました！")
        # URL を取得
        r2 = run("railway domain", check=False)
        if r2.returncode == 0:
            domain = r2.stdout.strip()
            print(f"\n🌐 アプリのURL: https://{domain}")
        else:
            # Generate domain
            run("railway domain generate", check=False)
            r3 = run("railway domain", check=False)
            if r3.returncode == 0:
                print(f"\n🌐 アプリのURL: https://{r3.stdout.strip()}")
    else:
        print("\n⚠️  デプロイでエラーが発生しました")
        print("ブラウザの Railway ダッシュボードでログを確認してください")

    print("\n" + "=" * 55)
    print("デプロイ完了！Railwayダッシュボードを確認してください")
    print("https://railway.app/dashboard")
    print("=" * 55)

if __name__ == "__main__":
    main()
