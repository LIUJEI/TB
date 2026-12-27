#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
咪咕自动更新：从 Supprise0901/TVBox_live 拉取 live.txt，
提取「组播线路」段（全是 miguvideo 线路），写入 live/mg.txt。

分类名沿用仓库现有：🇭🇰咪咕秒播
首行插入更新时间行（北京时间），地址用占位直播流。
"""
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "live" / "mg.txt"
GROUP = "🇭🇰咪咕秒播"
# 源站提取后追加的空分区（占位，待用户后续手动填内容）
EXTRA_SECTIONS = ["🇭🇰咪咕高清", "🇭🇰传媒合集", "🇭🇰珍藏合集"]
SRC = "https://g.blfrp.cn/https://raw.githubusercontent.com/Supprise0901/TVBox_live/refs/heads/main/live.txt"
STAMP_URL = "https://txmov2.a.kwimgs.com/bs3/video-hls/5199687338554291078_hlsb.m3u8"


def fetch():
    req = urllib.request.Request(SRC, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def extract_migu(text):
    """从源站 live.txt 中取出「组播线路」段（migu 全部线路）"""
    lines = text.split("\n")
    start = end = -1
    for i, line in enumerate(lines):
        if "组播线路" in line and "#genre#" in line:
            start = i
        elif start >= 0 and "#genre#" in line and i > start:
            end = i
            break
    if start < 0:
        return []
    if end < 0:
        end = len(lines)
    return [l.rstrip() for l in lines[start + 1:end] if l.strip()]


def main():
    text = fetch()
    migu = extract_migu(text)
    if not migu:
        print("未提取到咪咕线路，放弃")
        return 1

    now = datetime.now(timezone(timedelta(hours=8))).strftime("%Y/%m/%d %H:%M")
    body = [f"{GROUP},#genre#", f"{now},{STAMP_URL}"] + migu
    # 追加 3 个空分区占位
    for sec in EXTRA_SECTIONS:
        body += ["", f"{sec},#genre#", ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(body) + "\n", encoding="utf-8")
    print(f"已写入 {OUT}：{len(migu)} 条 + {len(EXTRA_SECTIONS)} 个空分区（更新时间 {now}）")

    # git commit + push（先设置仓库级身份，runner 默认没有）
    subprocess.run(["git", "config", "user.name", "LIUJEI"], cwd=ROOT)
    subprocess.run(["git", "config", "user.email", "1950641438@qq.com"], cwd=ROOT)
    subprocess.run(["git", "add", "live/mg.txt"], cwd=ROOT)
    cm = subprocess.run(["git", "commit", "-m", f"自动更新 {GROUP}：{len(migu)} 条"],
                        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    print(f"$ git commit -> {cm.returncode}")
    if cm.returncode != 0:
        out = cm.stdout + cm.stderr
        if "nothing to commit" in out:
            print("内容无变化，跳过推送")
            return 0
        print(out[-500:])
        return 1

    # 可能远端有新提交，先 rebase 再 push
    for attempt in range(1, 4):
        pr = subprocess.run(["git", "pull", "--rebase", "origin", "master"], cwd=ROOT,
                            capture_output=True, text=True, encoding="utf-8", errors="ignore")
        if pr.returncode != 0:
            subprocess.run(["git", "rebase", "--abort"], cwd=ROOT, capture_output=True)
            print(f"rebase 失败（第 {attempt} 次），重试")
            continue
        r = subprocess.run(["git", "push", "origin", "master"], cwd=ROOT,
                          capture_output=True, text=True, encoding="utf-8", errors="ignore")
        print(f"$ git push（第 {attempt} 次）-> {r.returncode}")
        if r.returncode == 0:
            return 0
        print((r.stdout + r.stderr)[-500:])
    print("push 连续失败")
    return 1


if __name__ == "__main__":
    sys.exit(main())
