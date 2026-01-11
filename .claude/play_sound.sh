#!/bin/bash
# 播放任务完成音效

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
MP3_FILE="$SCRIPT_DIR/mission_accomplished.mp3"

if [[ -f "$MP3_FILE" ]]; then
    /usr/bin/afplay "$MP3_FILE" &
fi

# 返回符合 Claude Code hook 规范的 JSON 输出
echo '{"ok": true}'
