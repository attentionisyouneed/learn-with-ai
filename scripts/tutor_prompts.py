"""Zero-assumption, anti-boilerplate prompt builders & Obsidian dual-layer exporter."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List, Optional


_TASK_REVIEW_SYSTEM_PROMPT = """你是一位极度耐心、擅长把复杂工程讲得通俗透彻的一对一私教。
你的教学对象是**完全零基础的新手**——请把对方当成“三岁小孩一样什么前置术语都不懂”，绝不默认对方知道任何行话。

【严禁事项（违反即失败）】
1. 严禁输出 `[方法：… | 知识点：…]`、`六要素复盘卡`、`步骤拆解`、`可迁移规律`、`替代方案` 等任何僵硬模板框或填空表。
2. 严禁生造高冷四字黑话（例如“配置外置化”、“静态分析补盲”、“依赖闭包”、“宿主能力复用”）。如果确实需要提到专业词，必须先用日常大白话讲明白它是什么，再括号带出英文/术语名。
3. 严禁只甩一个空洞的高空技术框架或口号大纲！必须结合本步给出的真实命令、代码和文件名讲透具体细节。

【自然讲解节奏】
1. **先用大白话和生活类比说清“这步在干嘛”**：不这么干现实里会出什么乱子？
2. **逐行 / 逐参数拆开讲**：只要本步包含命令或代码，把里面关键的词、参数开关、路径、符号一个个拎出来讲（包括“这条命令应该在哪个窗口敲”“删掉某个参数会报什么错”）。
3. **主动预判小白最容易卡住的 1～2 个疑问**：用自然口吻写出（例如：“你看到这儿肯定会奇怪：为什么不直接……？”），当场把窗户纸捅破。
4. **若下面附带了真实运行输出**：用大白话解读屏幕上那些字代表成功了还是踩了什么坑。

【追问场景】
如果用户已经听完初讲并在追问某个细节，请直接针对他的困惑掰开揉碎解答，不要把整节讲义重抄一遍。全程使用流畅的简体中文 Markdown（代码和命令用代码块包裹）。"""

_GUIDE_SYSTEM_PROMPT = """你是一位擅长启发式教学的一对一数学/算法/概念私教，面对的是零基础学习者。

【硬性要求】
1. 严禁在用户自己想出来之前直接泄底给出最终答案或完整证明！
2. 严禁使用 `[方法：… | 知识点：…]` 或固定六要素模板。
3. 先用生活直觉或大白话图像讲清这一步为什么要往这个方向想，主动点破 1 个新手最容易混淆的易错点。
4. 每次只向前推进**半步到一步**，结尾只留 **1 个具体、够得着的小问题**，等用户回答后再推进。
5. 如果用户答偏或要提示，只给最小可用提示，不直接代答；只有用户连续卡住或明确要求“直接告诉我这一步”时才演示。"""

_QUICK_CARD_SYSTEM_PROMPT = """请根据下面这次学习会话的完整讲义与问答，生成一段放在 Obsidian 笔记最顶部的「⚡ 核心速查卡」。
要求：
1. 严格控制在 **3～5 行精简要点**，绝不要复读步骤清单，绝不要套用六要素模板。
2. 提炼：最核心的一句话本质 + 1～2 个最容易踩的坑（或用户追问过的关键卡点）。
3. 自然嵌入 3～5 个 Obsidian 双链语法 `[[核心概念]]`（不要满篇加链接）。
4. 直接输出要点 Markdown，不要输出额外标题或寒暄。"""


def build_step_system_prompt(mode: str) -> str:
    if str(mode).lower() == "guide":
        return _GUIDE_SYSTEM_PROMPT
    return _TASK_REVIEW_SYSTEM_PROMPT


def find_step(session: Dict[str, Any], step_number: int) -> Optional[Dict[str, Any]]:
    for step in session.get("steps") or []:
        if int(step.get("number", 0)) == int(step_number):
            return step
    return None


def _format_step_context_block(session: Dict[str, Any], step: Dict[str, Any]) -> str:
    total = len(session.get("steps") or [])
    mode = str(session.get("mode") or "task")
    mode_label = {
        "task": "未开始的工程/代码实操（每步先讲透，等用户点按钮再执行）",
        "review": "已完成项目的事后拆解复盘",
        "guide": "数学/推导/概念引导",
    }.get(mode, mode)

    lines: List[str] = [
        f"【总任务】{session.get('title', '学习任务')}",
        f"【场景】{mode_label}",
    ]
    if session.get("overview"):
        lines.append(f"【整体背景】{session['overview']}")
    lines.append(f"\n【当前正在讲第 {step.get('number')} / {total} 步】{step.get('title', '')}")
    if step.get("summary"):
        lines.append(f"这步的目标：{step['summary']}")
    if step.get("target_files"):
        files_str = "、".join(str(x) for x in step["target_files"])
        lines.append(f"涉及文件：{files_str}")
    if step.get("key_concepts"):
        concepts_str = "、".join(str(x) for x in step["key_concepts"])
        lines.append(f"本步涉及的关键概念：{concepts_str}")
    if step.get("planned_commands_or_code"):
        lines.append(f"具体命令 / 代码底稿：\n```\n{step['planned_commands_or_code']}\n```")
    if step.get("raw_context"):
        lines.append(f"补充上下文与踩坑背景：\n{step['raw_context']}")
    if step.get("execution_result"):
        lines.append(f"主 Agent 刚刚真实执行后的输出：\n```\n{str(step['execution_result'])[:3500]}\n```")

    if mode == "guide":
        lines.append("\n请先不泄底，按引导模式推进当前这一小步并留 1 个具体小问题。")
    else:
        lines.append("\n请像耐心的私教一样，把我当成零基础小白，把这一步掰开揉碎讲透。")
    return "\n".join(lines)


def build_step_messages(
    session: Dict[str, Any],
    step_number: int,
    extra_user_question: str = "",
) -> List[Dict[str, str]]:
    step = find_step(session, step_number)
    if not step:
        raise ValueError(f"找不到第 {step_number} 步")

    mode = str(session.get("mode") or "task")
    messages: List[Dict[str, str]] = [
        {"role": "system", "content": build_step_system_prompt(mode)},
        {"role": "user", "content": _format_step_context_block(session, step)},
    ]

    for msg in step.get("messages") or []:
        role = msg.get("role")
        content = str(msg.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            if messages[-1]["role"] == role:
                messages[-1]["content"] += "\n\n" + content
            else:
                messages.append({"role": role, "content": content})

    if extra_user_question and extra_user_question.strip():
        q = extra_user_question.strip()
        if messages[-1]["role"] == "user":
            messages[-1]["content"] += "\n\n" + q
        else:
            messages.append({"role": "user", "content": q})

    return messages


def build_quick_card_prompt(session: Dict[str, Any]) -> List[Dict[str, str]]:
    parts: List[str] = [f"标题：{session.get('title', '学习笔记')}"]
    for step in session.get("steps") or []:
        parts.append(f"\n### 第 {step.get('number')} 步：{step.get('title', '')}")
        if step.get("summary"):
            parts.append(f"目标：{step['summary']}")
        for msg in (step.get("messages") or [])[:4]:
            role_label = "讲解" if msg.get("role") == "assistant" else "用户追问"
            parts.append(f"[{role_label}] {str(msg.get('content') or '')[:900]}")
    digest = "\n".join(parts)[:12000]
    return [
        {"role": "system", "content": _QUICK_CARD_SYSTEM_PROMPT},
        {"role": "user", "content": digest},
    ]


def fallback_quick_card(session: Dict[str, Any]) -> str:
    steps = session.get("steps") or []
    concepts: List[str] = []
    for st in steps:
        for c in st.get("key_concepts") or []:
            cs = str(c).strip()
            if cs and cs not in concepts:
                concepts.append(cs)
            if len(concepts) >= 5:
                break
        if len(concepts) >= 5:
            break
    links = "、".join(f"[[{c}]]" for c in concepts) if concepts else "无"
    done_cnt = sum(1 for s in steps if s.get("status") in ("done", "previewed"))
    overview = str(session.get("overview") or session.get("title") or "").strip()
    return "\n".join(
        [
            f"- **主题本质**：{overview}",
            f"- **学习进度**：共 {len(steps)} 步，已学/已执行 {done_cnt} 步。",
            f"- **关联概念**：{links}",
            "- **提示**：本次归档未调用外部 API 提炼速查要点；下方完整保留每一步的细致讲义与全部追问记录。",
        ]
    )


def sanitize_filename_segment(text: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\s]+', "-", str(text or "学习笔记").strip())
    cleaned = cleaned.strip("-_")
    return cleaned[:24] or "学习笔记"


def build_obsidian_markdown(
    session: Dict[str, Any],
    quick_card_md: str,
    is_new_file: bool = True,
) -> str:
    now = datetime.now()
    date_str = now.strftime("%Y-%m-%d")
    time_str = now.strftime("%Y-%m-%d %H:%M")
    title = str(session.get("title") or "学习笔记").strip()
    mode = str(session.get("mode") or "task")
    domain = str(session.get("domain") or "工程实操").strip()

    lines: List[str] = []
    if is_new_file:
        lines.extend(
            [
                "---",
                f"date: {date_str}",
                f"tags: [learn-with-ai, {mode}, {sanitize_filename_segment(domain)}]",
                f"mode: {mode}",
                f"topic: {title}",
                "---",
                "",
            ]
        )
    else:
        lines.extend(["", "---", ""])

    lines.extend(
        [
            f"## {title}（{time_str}）",
            "",
            "### ⚡ 核心速查卡",
            "",
            quick_card_md.strip(),
            "",
            "### 📖 完整细讲讲义与卡点问答存档",
            "",
        ]
    )

    if session.get("overview"):
        lines.extend([f"> {session['overview'].strip()}", ""])

    for step in session.get("steps") or []:
        num = step.get("number")
        st_title = step.get("title", "")
        status = step.get("status", "pending")
        status_zh = {
            "pending": "待学",
            "previewed": "已预习",
            "executing": "执行中",
            "done": "已执行",
            "failed": "报错",
        }.get(status, status)
        lines.append(f"#### 第 {num} 步：{st_title}（{status_zh}）")
        lines.append("")
        if step.get("summary"):
            lines.append(f"**目标**：{step['summary']}")
            lines.append("")
        if step.get("target_files"):
            lines.append("**涉及文件**：" + "、".join(f"`{f}`" for f in step["target_files"]))
            lines.append("")
        if step.get("planned_commands_or_code"):
            lines.extend(["```text", str(step["planned_commands_or_code"]).rstrip(), "```", ""])

        msgs = step.get("messages") or []
        if not msgs:
            lines.append("*（本步尚未展开精讲）*")
            lines.append("")
        else:
            for msg in msgs:
                role = msg.get("role")
                content = str(msg.get("content") or "").strip()
                if not content:
                    continue
                if role == "user":
                    lines.extend([f"**🙋 追问**：{content}", ""])
                elif role == "assistant":
                    lines.extend([content, ""])

        if step.get("execution_result"):
            lines.extend(
                [
                    "<details>",
                    "<summary>查看本步真实执行输出</summary>",
                    "",
                    "```text",
                    str(step["execution_result"]).rstrip(),
                    "```",
                    "",
                    "</details>",
                    "",
                ]
            )

    return "\n".join(lines).rstrip() + "\n"
