"""
GitHub へのコードアップロード（初回セットアップ）
Thonny でこのファイルを開いて実行してください。
"""
import subprocess
import sys
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent

def run(cmd, check=True):
    """コマンドを実行して結果を返す"""
    print(f"  実行: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(HERE))
    if result.stdout:
        print(result.stdout.strip())
    if result.stderr:
        print(result.stderr.strip())
    if check and result.returncode != 0:
        print(f"  ❌ エラー（コード {result.returncode}）")
        return False
    return True

def check_git():
    """git がインストールされているか確認"""
    result = subprocess.run("git --version", shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✅ git が使えます: {result.stdout.strip()}")
        return True
    else:
        print("❌ git が見つかりません")
        print("   → https://git-scm.com/download/mac からインストールしてください")
        print("   → または Xcode Command Line Tools: xcode-select --install")
        return False

def check_git_config():
    """git ユーザー設定を確認"""
    name = subprocess.run("git config --global user.name", shell=True, capture_output=True, text=True)
    email = subprocess.run("git config --global user.email", shell=True, capture_output=True, text=True)

    if not name.stdout.strip():
        github_user = input("\nGitHub のユーザー名を入力してください: ").strip()
        github_email = input("GitHub に登録したメールアドレスを入力してください: ").strip()
        run(f'git config --global user.name "{github_user}"')
        run(f'git config --global user.email "{github_email}"')
    else:
        print(f"✅ git ユーザー: {name.stdout.strip()} <{email.stdout.strip()}>")

def init_repo():
    """git リポジトリを初期化してコミット"""
    git_dir = HERE / ".git"

    if git_dir.exists():
        print("✅ すでに git リポジトリが存在します")
    else:
        print("\n📁 git リポジトリを初期化します...")
        run("git init")
        run("git branch -M main")

    print("\n📝 ファイルをステージングしてコミットします...")
    run("git add .")

    # コミット済みか確認
    status = subprocess.run("git status --short", shell=True, capture_output=True, text=True, cwd=str(HERE))
    if status.stdout.strip():
        run('git commit -m "GA4 Report AI - Flask web app"')
    else:
        print("✅ コミット済みです（変更なし）")

def add_remote(github_url):
    """GitHub リモートを設定してプッシュ"""
    # 既存リモートを確認
    existing = subprocess.run("git remote", shell=True, capture_output=True, text=True, cwd=str(HERE))

    if "origin" in existing.stdout:
        run(f"git remote set-url origin {github_url}")
    else:
        run(f"git remote add origin {github_url}")

    print(f"\n🚀 GitHub にプッシュします...")
    result = run("git push -u origin main", check=False)
    if not result:
        print("\n💡 プッシュできない場合は、GitHub でリポジトリが作成済みか確認してください")
        print("   また、GitHub Desktop を使う方法もあります")

def main():
    print("=" * 55)
    print("  GA4 Report AI — GitHub セットアップ")
    print("=" * 55)
    print(f"\nプロジェクトフォルダ: {HERE}\n")

    # Step 1: git 確認
    print("【Step 1】git の確認")
    if not check_git():
        return

    # Step 2: git ユーザー設定
    print("\n【Step 2】git ユーザー設定")
    check_git_config()

    # Step 3: リポジトリ初期化
    print("\n【Step 3】リポジトリの初期化")
    init_repo()

    # Step 4: GitHub URL を入力
    print("\n【Step 4】GitHub リポジトリの URL を入力")
    print("\n以下の手順で GitHub にリポジトリを作成してください：")
    print("  1. https://github.com/new を開く")
    print("  2. Repository name: ga4-report-web")
    print("  3. Private（プライベート）を選択")
    print("  4. README, .gitignore は追加しない（そのまま）")
    print("  5. 「Create repository」をクリック")
    print("  6. 表示される HTTPS URL をコピー")
    print("     例: https://github.com/あなたのユーザー名/ga4-report-web.git")

    github_url = input("\nGitHub の URL を貼り付けてください: ").strip()

    if not github_url:
        print("❌ URL が入力されませんでした")
        return

    # Step 5: プッシュ
    add_remote(github_url)

    print("\n" + "=" * 55)
    print("✅ GitHub へのアップロードが完了しました！")
    print("\n次のステップ：")
    print("  1. https://railway.app にアクセス")
    print("  2. 「Start a New Project」→「Deploy from GitHub repo」")
    print("  3. ga4-report-web を選択")
    print("  4. PostgreSQL を追加")
    print("  5. 環境変数を設定（後述）")
    print("=" * 55)

if __name__ == "__main__":
    main()
