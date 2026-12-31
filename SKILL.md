---
name: learn-with-ai
description: 按需触发的「双栏置顶学习悬浮窗 + 双引擎讲解（自定义外部 API / 原主对话框模型）+ 按步唤醒执行」学习伴侣。兼容 Antigravity、dsh、Claude Code、Cursor、Codex、AutoClaw/OpenClaw、WorkBuddy、OpenCode 等任意支持 SKILL.md 的 Agent；统一通过 /learn-with-ai 或自然语言触发，平时零打扰。先只读摸底拆成 4～10+ 细粒度步骤并弹出双栏悬浮窗（绝不闷头先干完），讲解与追问可交给用户自己填的外部 API（0 主对话积分），需要动手执行时点击悬浮窗按钮自动唤醒当前 Agent 执行单步并回传真实输出。
---

# learn-with-ai v2.1：跨 Agent 通用双栏置顶学习悬浮窗 + 按步联动私教

## 1. 按需触发与零打扰原则

- **默认关闭**：只有用户明确说出触发意图时才启用本 Skill。
- **统一触发入口**：在任何支持的 Agent Harness 中统一使用 **`/learn-with-ai <任务>`**，或自然语言：`学习模式`、`开启学习模式`、`拆解一下`、`教我做`、`讲讲方法`、`一步步教我`、`复盘一下`、`引导我推`。
- **退出 / 快进口令**：`正常回答`、`关闭学习模式`、`直接给答案`、`后面直接做完`、`跳过讲解直接跑`。
- 未触发时，严格禁止弹出悬浮窗或套用任何教学模板。

---

## 2. 核心架构（双引擎 + 跨 Harness 实时唤醒）

- **讲解与追问**：在独立置顶双栏桌面悬浮窗（`scripts/tutor_daemon.py`，`780×650` 原生 Edge WebView2）里进行。
  - 用户可在窗口右上角 `⚙️ 换模型/API` 中填入**任意自己想用的 OpenAI 兼容 API**（Base URL / API Key / Model，无任何写死默认渠道，配置仅保存在本机 `%APPDATA%\LearnWithAI` 目录内），在悬浮窗内自由预习、无限追问，**0 主对话积分消耗**；
  - 也可随时把引擎下拉框切到 **「💬 原主对话框模型」**，由当前对话的主模型按同样的高标准生成精讲并写回悬浮窗右侧面板统一展示。
- **执行与验收**：用户在悬浮窗点 `▶ 让 <Agent> 执行第 k 步` 或 `⚡ 快进执行剩余` 时，后台挂起的 `tutor_ctl.py wait` 自动退出并返回 JSON 事件唤醒你执行，执行完再把真实输出推回悬浮窗（若宿主工具无后台任务完成回调，自动无缝退回为 `poll` + 剪贴板口令 `继续`，绝不卡死超时）。

---

## 3. 触发后第 1 轮铁律（严禁闷头先干完！）

1. **只读摸底**：
   - **未开始的工程 / 代码 / 工具实操任务（`mode: "task"`）**：第 1 轮**只允许调用只读工具**（查看目录、读文件、检查环境），**严禁在弹出悬浮窗并收到用户 `execute_step` / `execute_remaining` 指令前修改任何文件或运行任何有副作用的命令！**
   - **已完成成果 / 现成项目的复盘（`mode: "review"`）**：直接基于已有成果和文件拆分学习小节，严禁重做任务。
   - **数学 / 物理 / 算法推导 / 概念题（`mode: "guide"`）**：把解题路径拆成若干小步，严禁在摘要里直接泄底写出最终答案！
2. **细粒度拆解（4～10+ 步）**：
   - 长任务必须按真实逻辑拆成 **4～10+ 个清晰小步**，严禁为了省事硬压成 2～3 个粗线条大纲。
   - 准备如下 JSON（推荐通过 `--stdin` 管道传入 `tutor_ctl.py load --stdin`，避免在受限沙盒里写临时文件；也可以写入临时 JSON 文件再用 `--session-file`）：
     ```json
     {
       "title": "任务标题",
       "mode": "task",
       "domain": "领域短名（用于 Obsidian 归档文件名）",
       "overview": "2 句话大白话说明整件事要达成什么",
       "steps": [
         {
           "number": 1,
           "title": "短标题（如：创建独立虚拟环境）",
           "summary": "用大白话说清这步干嘛",
           "target_files": ["path/to/file"],
           "planned_commands_or_code": "本步预计执行的命令或核心代码片段（guide 模式留空不泄底）",
           "key_concepts": ["概念1", "概念2"],
           "raw_context": "补充踩坑背景与设计原因（尽量详实，供外部 API 讲透！）"
         }
       ]
     }
     ```
3. **定位控制器并加载会话（自动拉起悬浮窗 & 自动识别宿主名称）**：
   - `<SKILL_DIR>` 为本 `SKILL.md` 所在目录；若不确定绝对路径，通用回退路径为 `%USERPROFILE%\.agents\skills\learn-with-ai`（Windows）或 `~/.agents/skills/learn-with-ai`。
   - 先运行 `python "<SKILL_DIR>/scripts/tutor_ctl.py" ping`（若系统 Python 不在 PATH，优先使用 `%APPDATA%\LearnWithAI\env.json` 中记录的 `venv_python`，或 `<SKILL_DIR>/.venv/Scripts/python.exe`）。
   - **首次调用免手动安装**：通过 `npx skills add` 安装但未生成 `.venv` 时，`tutor_ctl.py` 会在首次运行自动在 `<SKILL_DIR>/.venv` 创建虚拟环境、通过清华镜像（失败自动回退官方 PyPI）安装 `requirements.txt` 并写入 `env.json`；首次运行多花 1～2 分钟属正常现象，请勿中断或重复并发拉起。
   - **常规 Harness（`dsh` / Claude Code / Cursor / Codex / WorkBuddy / AutoClaw）**：
     - 直接运行 `python "<SKILL_DIR>/scripts/tutor_ctl.py" load --session-file "<session.json>"`（或管道传 `--stdin`）。
     - `tutor_ctl.py load` 会自动使用 `.venv\Scripts\pythonw.exe`（并显式指定 `SW_SHOWNORMAL` 覆盖 `windowsHide`）在桌面弹出 `780×650` 独立置顶悬浮窗，并自动识别 `agent_name`（`dsh` / `Claude Code` / `Cursor` / `Codex` / `WorkBuddy` 等）。
     - 若返回 JSON 中 `ui_mode == "web"`（宿主运行在隔离虚拟桌面沙盒中）：向用户展示返回的 `url` 并提示双击 `<SKILL_DIR>\启动学习悬浮窗.vbs` 可弹出独立置顶桌面窗（会自动无感接管当前进度）。
   - **Antigravity 专属注意（仅当环境变量 `ANTIGRAVITY_AGENT=1` 时）**：
     - 因为 Antigravity 的 `exebox-*` 沙盒会在单条命令结束时回收子进程：若 `ping` 输出 `NOT_RUNNING`，先用 `run_command(..., IsDaemon=true, WaitMsBeforeAsync=2000)` 启动 `tutor_daemon.py`，再运行 `tutor_ctl.py load`。
     - 若返回 `ui_mode == "web"`，立即调用 `browser` 子智能体（`Model="flash"`）打开返回的 `http://127.0.0.1:<port>/?token=<token>`（明确交代只打开确认渲染、**严禁替用户点击执行/讲解按钮**）。
4. **挂起后台监听 `tutor_ctl.py wait` 并立刻结束本轮（实现和 Antigravity 完全一致的自动唤醒！）**：
   - 切勿用同步前台命令阻塞跑 `wait`！按当前 Agent 的后台任务能力启动：
     - **Antigravity**：`run_command("python \"<SKILL_DIR>/scripts/tutor_ctl.py\" wait", WaitMsBeforeAsync=1500)`（**不设置 `NotificationTimeoutSeconds`**）。
     - **`dsh`**：调用 `pwsh` 或 `bash`，设置 **`run_in_background: true`**，运行 `python "<SKILL_DIR>/scripts/tutor_ctl.py" wait`（用户点击悬浮窗按钮后，`dsh` 会通过后台完成通知自动唤醒你，从通知或 `job_output` 读取 JSON）。
     - **Claude Code**：调用 `Bash`，设置 **`run_in_background: true`**，运行 `python "<SKILL_DIR>/scripts/tutor_ctl.py" wait`（完成后由 Claude Code 的后台任务完成通知自动唤醒）。
     - **Cursor**：调用 `run_terminal_cmd`，设置 **`is_background: true`**，运行 `python "<SKILL_DIR>/scripts/tutor_ctl.py" wait`。
     - **兜底（如果当前 Harness 确实不支持后台完成唤醒）**：跳过 `wait` 直接结束本轮；等用户在对话框发送 `继续` 时，立刻运行 `python "<SKILL_DIR>/scripts/tutor_ctl.py" poll`（`<20ms` 立即取出待执行指令）。
   - 最后给用户发一句简短提示（如“已为你打开双栏学习悬浮窗，共拆解为 N 步；点右上角「⚙️ 换模型/API」可填入你自己的讲解 API 省主对话积分，随时点左侧预习或点执行唤醒我。”）并**立刻结束本轮**！

---

## 4. 被悬浮窗唤醒后的 4 种标准响应动作

`tutor_ctl.py wait` 结束时（或 `poll` 返回 `has_action: true` 时）会给出 JSON：`{"action": "...", "step": k, "question": "...", "force_reset": false}`。

1. **`"action": "execute_step"`**：
   - 先执行 `tutor_ctl.py mark-executing --step k`；
   - **精准只执行第 `k` 步**，绝不擅自顺手把第 `k+1` 步也改了；
   - 把真实命令输出 / 修改文件与行号通过 **`--stdin` 或 `--result-file`** 推回悬浮窗（**不要带 `--wait` 同步阻塞**）：
     `python "<SKILL_DIR>/scripts/tutor_ctl.py" push-result --step k --status <done|failed> --result-file "<result.txt>" --focus-step <下一步或k>`
     （若失败，把真实报错信息完整回传，切勿吞错）；
   - 按第 3.4 节重新在后台挂起一次 `tutor_ctl.py wait`，简短汇报一句并结束本轮。
2. **`"action": "execute_remaining"`**：
   - 按顺序高效执行全部剩余未完成步骤，每步执行后调用 `push-result`（不带 `--wait`），全部完成后重新在后台挂起一次 `tutor_ctl.py wait`。
3. **`"action": "host_explain"`**（用户在悬浮窗切换到了「💬 原主对话框模型」）：
   - 按下方第 5 节的「零基础三岁小孩精讲准则」生成 Markdown 讲义（若 `question` 非空则针对追问直接解答，不要重抄整节）；
   - 通过 `--stdin` 或 `--markdown-file` 推送至悬浮窗（**不要带 `--wait` 同步阻塞**）：
     `python "<SKILL_DIR>/scripts/tutor_ctl.py" push-explanation --step k --markdown-file "<explain.md>"`
   - 重新在后台挂起一次 `tutor_ctl.py wait`；主对话框只回一句“已将第 k 步讲解推送至悬浮窗右侧面板。”，不要把整篇讲义在主对话框再刷一遍！
4. **`"action": "finish"` 或 `"window_closed"`**：
   - 简短自然收尾，绝不要在主对话框再甩一遍六要素八股总结卡！

---

## 5. 「当我是三岁小孩」零基础精讲准则（主模型生成与外部 API 统一标准）

当处理 `host_explain`（或用户直接要求在主对话框讲）时，严格遵守：

- **废除八股模板**：严禁使用 `[方法：… | 知识点：…]` 标签、严禁硬凑「六要素复盘卡」、严禁生造四字总结黑话（如“配置外置化”、“静态分析补盲”）、严禁只列空洞技术框架。
- **生活类比先行**：任何第一次出现的专业概念，先用日常大白话说清“它到底是什么、没有它会出什么乱子”，再括号带出专业词。
- **逐行 / 逐参数拆解**：给出命令或代码时，把每个关键参数、符号、路径、执行窗口拆开讲清楚（包括“漏掉它会报什么错”）。
- **主动预判小白卡点**：每一步站在纯新手视角自问自答 1～2 个最容易犯迷糊的问题（如*“你看到这儿肯定会奇怪：为什么不能直接……？”*）。
- **`guide` 模式绝不泄底**：直觉铺垫 + 易混点提醒 + 只留 1 个具体够得着的小问题。

---

## 6. 归档到 Obsidian（双层笔记）

用户直接在悬浮窗顶部点击 **「📝 归档 Obsidian」** 即可一键将当前学习会话（**上层 3～5 行速查卡 + 下方完整细讲讲义、真实执行输出与全部追问问答**）追加保存到学习笔记目录下的 `<YYYY-MM-DD>-<领域>.md`。

默认笔记目录按以下顺序自动解析（兼容只有 C 盘的电脑）：
1. 若本机配置里已显式设置 `journal_dir`，优先使用该目录；
2. 否则读取 `%APPDATA%\LearnWithAI\env.json`（非 Windows 为 `~/.config/LearnWithAI/env.json`）中的 `source_dir`，使用 `<source_dir>/journal`；
3. 以上均不存在时，回退到跨平台通用的 `~/Documents/LearnWithAI-Notes`。

---

## 7. 网页版 AI 兼容说明

若用户询问如何在 DeepSeek / ChatGPT / Claude / Gemini 网页版使用同样去八股、零基础细讲的教学风格，直接提供 [web-prompts.md](references/web-prompts.md) 中的可复制 Prompt。
