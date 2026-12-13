# mdctx prototype

    python mdctx.py run proposals/exp-001.json   # 人間が自分の端末で実行
    python mdctx.py verify runs/<run-id>
    python -m unittest discover tests            # 偽のgmxで動作確認

## 権限(必ず別途設定する)
このスクリプトだけではエージェントの回避は防げない。
- エージェントは別ユーザーかコンテナで動かし、gmx を置かない
- records/human/ と runs/ は読み取り専用で渡す
- mdctx.py と AGENTS.md も読み取り専用にする

## 未実装
checkpoint再開、乱数シードの抽出、リポジトリ外の力場ファイルの保存、解析とResult記録の生成
