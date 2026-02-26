#!/usr/bin/env python3
"""Terminal AI — 通过自然语言描述生成终端命令的 Alfred Workflow"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2:7b")
HISTORY_DIR = os.path.expanduser("~/.terminal-ai")
HISTORY_FILE = os.path.join(HISTORY_DIR, "history.json")
MAX_HISTORY = 100

SYSTEM_PROMPT = """你是 macOS 终端命令专家（zsh shell）。根据用户的自然语言描述，生成 2-3 个最佳终端命令。

严格按以下 JSON 数组格式输出，不要输出其他内容：
[
  {
    "command": "终端命令",
    "explain": "一句话中文说明",
    "risk": "safe 或 caution 或 danger"
  }
]

risk 级别：
- safe：只读/查询操作（find, ls, cat, grep, wc, du 等）
- caution：修改操作（mv, cp, chmod, mkdir, sed 等）
- danger：破坏性操作（rm, kill, dd, mkfs, > 重定向覆盖等）

规则：
1. 使用 macOS 兼容的 zsh 命令
2. 优先使用系统内置工具
3. 按推荐程度排序，最佳命令放第一个
4. 如果有更现代的替代工具（如 fd 替代 find），可以作为备选
5. 危险命令必须加安全确认（如 rm 前加 -i）"""

RISK_ICONS = {
    "safe": "icons/safe.png",
    "caution": "icons/caution.png",
    "danger": "icons/danger.png",
}

RISK_EMOJI = {
    "safe": "🟢",
    "caution": "🟡",
    "danger": "🔴",
}


def alfred_output(items):
    """输出 Alfred Script Filter JSON"""
    print(json.dumps({"items": items}, ensure_ascii=False))


def make_item(title, subtitle, arg=None, icon=None, valid=True, text_copy=None):
    """构造单个 Alfred item"""
    item = {
        "title": title,
        "subtitle": subtitle,
        "valid": valid,
    }
    if arg is not None:
        item["arg"] = arg
    if icon:
        item["icon"] = {"path": icon}
    if text_copy:
        item["text"] = {"copy": text_copy}
    return item


def load_history():
    """加载历史记录"""
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def save_history(history):
    """保存历史记录"""
    os.makedirs(HISTORY_DIR, exist_ok=True)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history[-MAX_HISTORY:], f, ensure_ascii=False, indent=2)


def add_to_history(query, commands):
    """添加命令到历史记录"""
    history = load_history()
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    for cmd in commands:
        history.append({
            "query": query,
            "command": cmd["command"],
            "explain": cmd.get("explain", ""),
            "risk": cmd.get("risk", "safe"),
            "timestamp": timestamp,
        })
    save_history(history)


def show_history():
    """显示历史记录"""
    history = load_history()
    if not history:
        alfred_output([make_item(
            "暂无历史记录",
            "使用 cmd <描述> 生成命令后会自动保存",
            valid=False,
            icon="icons/history.png",
        )])
        return

    items = []
    for entry in reversed(history):
        risk = entry.get("risk", "safe")
        emoji = RISK_EMOJI.get(risk, "🟢")
        items.append(make_item(
            title=entry["command"],
            subtitle=f"{emoji} {entry.get('explain', '')}  ·  {entry.get('timestamp', '')}",
            arg=entry["command"],
            icon=RISK_ICONS.get(risk, "icons/safe.png"),
            text_copy=entry["command"],
        ))

    alfred_output(items)


def show_usage():
    """显示使用说明"""
    alfred_output([
        make_item(
            "输入自然语言描述来生成终端命令",
            "例如：cmd 查找大于100MB的文件",
            valid=False,
            icon="icon.png",
        ),
        make_item(
            "cmd history",
            "查看历史生成的命令",
            valid=False,
            icon="icons/history.png",
        ),
    ])


def call_ollama(query):
    """调用 Ollama API 生成命令"""
    data = json.dumps({
        "model": OLLAMA_MODEL,
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
    }).encode("utf-8")

    req = urllib.request.Request(
        f"{OLLAMA_URL}/api/chat",
        data=data,
        headers={"Content-Type": "application/json"},
    )
    resp = urllib.request.urlopen(req, timeout=30)
    result = json.loads(resp.read().decode("utf-8"))
    return result["message"]["content"]


def parse_commands(raw_content):
    """解析 Ollama 返回的命令 JSON"""
    content = raw_content.strip()
    # 尝试提取 JSON 数组（处理模型可能包裹 markdown 代码块的情况）
    if "```" in content:
        parts = content.split("```")
        for part in parts:
            cleaned = part.strip()
            if cleaned.startswith("json"):
                cleaned = cleaned[4:].strip()
            if cleaned.startswith("["):
                content = cleaned
                break

    commands = json.loads(content)
    if not isinstance(commands, list):
        raise ValueError("响应不是 JSON 数组")
    return commands


def generate_commands(query):
    """生成命令并输出 Alfred 结果"""
    try:
        raw = call_ollama(query)
    except urllib.error.URLError:
        alfred_output([make_item(
            "❌ Ollama 未运行",
            "请先启动 Ollama: ollama serve",
            valid=False,
        )])
        return
    except Exception as e:
        alfred_output([make_item(
            "❌ 连接 Ollama 失败",
            str(e),
            valid=False,
        )])
        return

    try:
        commands = parse_commands(raw)
    except (json.JSONDecodeError, ValueError):
        # JSON 解析失败，回退显示原始文本作为单个命令
        cmd_text = raw.strip()
        alfred_output([make_item(
            title=cmd_text,
            subtitle="⚠️ 模型返回格式异常，已显示原始输出",
            arg=cmd_text,
            text_copy=cmd_text,
        )])
        return

    items = []
    for cmd in commands:
        risk = cmd.get("risk", "safe")
        emoji = RISK_EMOJI.get(risk, "🟢")
        explain = cmd.get("explain", "")
        command = cmd.get("command", "")
        items.append(make_item(
            title=command,
            subtitle=f"{emoji} {explain}",
            arg=command,
            icon=RISK_ICONS.get(risk, "icons/safe.png"),
            text_copy=command,
        ))

    if items:
        add_to_history(query, commands)

    alfred_output(items)


def main():
    query = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else ""

    if not query:
        show_usage()
    elif query.lower() == "history":
        show_history()
    else:
        generate_commands(query)


if __name__ == "__main__":
    main()
