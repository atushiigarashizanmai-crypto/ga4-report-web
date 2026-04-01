"""
新しい GitHub アカウントにコードを再プッシュするスクリプト
Thonny でこのファイルを開いて実行してください。

【実行前に確認】
GitHub で以下のリポジトリを作成しておいてください：
  アカウント: atushiigarashizanmai-crypto
  リポジトリ名: ga4-report-web
  公開設定: Public（公開）
"""
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEW_REMOTE_URL = "https://github.com/atushiigarashizanmai-crypto/ga4-report-web.git"

def run(cmd):
    print(f"  $ {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=str(HERE))
    if result.stdout:
        print(result.stdout.strip())
    if result.stderr:
        print(result.stderr.strip())
    return result

def main():
    print("=" * 55)
    print("  GitHub リモートを更新して再プッシュ")
    print("=" * 55)

    # Step 1: 現在のリモートを確認
    print("\n【Step 1】現在のリモートを確認")
    run("git remote -v")

    # Step 2: リモート URL を更新
    print(f"\n【Step 2】リモートを更新: {NEW_REMOTE_URL}")
    r = run("git remote")
    if "origin" in r.stdout:
        run(f"git remote set-url origin {NEW_REMOTE_URL}")
    else:
        run(f"git remote add origin {NEW_REMOTE_URL}")
    print("✅ リモートを更新しました")

    # Step 3: 最新の状態でコミット
    print("\n【Step 3】コミットを確認")
    status = subprocess.run(
        "git status --short", shell=True, capture_output=True, text=True, cwd=str(HERE)
    )
    if status.stdout.strip():
        run("git add .")
        run('git commit -m "Update for Railway deployment"')
        print("✅ コミット完了")
    else:
        print("✅ コミット済み（変更なし）")

    # Step 4: プッシュ
    print("\n【Step 4】GitHub にプッシュ中...")
    r = run("git push -u origin main --force")
    if r.returncode == 0:
        print("\n✅ プッシュ成功！")
        print(f"   リポジトリ: https://github.com/atushiigarashizanmai-crypto/ga4-report-web")
    else:
        print("\n❌ プッシュに失敗しました")
        print("   GitHub の認証が必要な場合は、以下を試してください：")
        print("   1. ターミナルで: git push -u origin main --force")
        print("   2. GitHub ユーザー名とパスワード（またはトークン）を入力")

    print("\n" + "=" * 55)
    print("完了！次のステップ：")
    print("  Railway で GitHub リポジトリを更新してデプロイ")
    print("=" * 55)

if __name__ == "__main__":
    main()
