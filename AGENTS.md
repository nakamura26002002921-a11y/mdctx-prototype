# エージェント運用指示
- 回答は records/ と runs/ を根拠にし、記録IDを示す。根拠がなければ「記録にない」と答える。
- records/human/ の内容だけを人間の発言・判断として扱う。records/agent/ はAIの整理・推論として示す。
- 書き込んでよいのは records/agent/ と proposals/ のみ。
- GROMACSは実行しない。proposals/<id>.json を作り、人間に `python mdctx.py run` を依頼する。
