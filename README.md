# learn-with-ai — 跨 Agent 通用双栏置顶学习悬浮窗 + 双引擎私教

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

一个**按需触发、平时零打扰**的 AI 学习伴侣，兼容 **Antigravity、`dsh`、Claude Code、Cursor、Codex、AutoClaw/OpenClaw、WorkBuddy、OpenCode、Gemini CLI** 等任意支持 `SKILL.md` 的 Agent，统一通过 **`/learn-with-ai <任务>`** 调用。

核心思路：**把最耗轮次的「零基础掰开揉碎讲解 + 反复追问」放进独立的桌面置顶双栏悬浮窗里**——你可以填入**自己的 OpenAI 兼容 API**（DeepSeek / 硅基流动 / OpenRouter / 本地 Ollama 等）在悬浮窗里不受主对话额度限制地追问，也可以随时切回 **「💬 原主对话框模型」**；只有真正需要改代码、跑命令时，点一下按钮才唤醒当前 Agent 按步执行。

---

## 核心特性

1. **独立置顶双栏悬浮窗（原生 Edge WebView2）**
   - 左侧常驻 `1..N` 细粒度步骤目录树（实时显示 `⚪ 待学` / `📖 已预习` / `⏳ 执行中` / `✅ 已执行` / `⚠️ 报错`）；
   - 右侧支持流式 Markdown、代码高亮一键复制、表格、真实执行输出折叠与底部无限追问输入框；
   - 顶部支持一键**切换置顶**、右上角 **`⚙️ 换模型/API`** 切换讲解引擎、**`📝 归档 Obsidian`** 一键导出笔记。
2. **自定义外部 API（零预设绑定，隐私完全本地）**
   - 默认不预置任何第三方 API Key，首次打开默认走 **「💬 原主对话框模型」**，不填 Key 也能直接用；
   - 支持一键填入常用平台地址、一键 `🔄 测试并拉取` 模型列表；填写 `127.0.0.1` / `localhost` 时自动直连绕过系统代理；
   - 所有 API Key 仅保存在你本机的 `%APPDATA%\LearnWithAI` 用户配置目录中，绝不写入仓库或发布压缩包。
3. **三种学习模式**
   - **工程实操（`task`）**：先只读摸底拆成 `4～10+` 步，**绝不闷头先干完**；你可自由点 `📖 预习下一步`、`▶ 让 <Agent> 执行第 k 步` 或 `⚡ 快进执行剩余全部`。
   - **成果复盘（`review`）**：左侧列出全部细粒度小节，想听哪节点哪节。
   - **引导推导（`guide`）**：数学/算法题不泄底，一步一问加 `💡 给点最小提示`。
4. **「当我是三岁小孩」零基础精讲**
   - 生活类比先行 + 关键命令/代码逐行逐参数拆解 + 主动预判新手卡点，拒绝空洞八股模板。

---

## 环境要求（首次使用必读）

- **操作系统**：Windows 10 / Windows 11。
- **Python**：**3.10 或更高版本**（推荐 3.10+），安装时请勾选 **"Add python.exe to PATH"**。下载：<https://www.python.org/downloads/>
- **Edge WebView2 运行时**：**Windows 10 / 11 通常已系统自带**，无需单独安装。若极个别精简版系统弹出窗口空白或提示缺少 WebView2，可从微软官方下载 Evergreen Bootstrapper 安装：<https://developer.microsoft.com/microsoft-edge/webview2/>
- **首次初始化依赖**：首次运行 `tutor_ctl.py` 时，若尚未创建 `.venv`，程序会自动在技能目录下创建 `.venv` 并从清华 PyPI 镜像安装 `pywebview` 和 `httpx`（失败自动回退官方 PyPI），**首次安装依赖需联网并等待约 1～2 分钟**。

---

## 安装方式（二选一）

### 方式一：小白双击 `install.bat` 安装（最省心）

1. 下载本仓库的发布压缩包 `learn-with-ai.zip`（在 GitHub Releases 页面下载），**完整解压**到一个本地文件夹（不要直接在压缩包内双击运行）。
2. 双击文件夹里的 **`install.bat`**：
   - 自动创建 `.venv` 并安装 `pywebview` 与 `httpx`（优先清华镜像，失败自动回退默认源）；
   - 自动写入 `%APPDATA%\LearnWithAI\env.json`，让所有 Agent 共享同一个 Python 运行时；
   - 自动同步安装到本机已存在的各 Agent 技能目录（`~/.gemini/config/skills`、`~/.agents/skills`、`~/.dsh/skills`、`~/.cursor/skills`、`~/.claude/skills`、`~/.codex/skills`、`~/.workbuddy/skills`、`~/.workbuddy-ai/skills`）；
   - 同时为 OpenCode / Codex / Gemini CLI 生成 `/learn-with-ai` 命令入口。
3. 在任意 Agent 中**新开一个对话**，输入 **`/learn-with-ai <你的任务>`** 即可使用。

### 方式二：开发者用 `npx skills add` 安装

```bash
npx skills add attentionisyouneed/learn-with-ai
```

或者直接使用仓库地址：

```bash
npx skills add https://github.com/attentionisyouneed/learn-with-ai.git
```

- 支持 `npx skills` 的 Agent 会自动识别并安装本技能（含 `SKILL.md` 与 `scripts/`、`references/`）。
- **免手动跑 `install.bat`**：安装完成后，第一次调用 `/learn-with-ai` 时，`tutor_ctl.py` 会自动检测 Python 依赖；若没有现成 `.venv` 或缺少 `httpx`，会自动在技能根目录创建 `.venv`、安装 `requirements.txt` 并写入 `env.json` 后继续启动悬浮窗。

---

## 使用方式（所有 Agent 统一入口）

在任意支持的 Agent 对话框输入：

```text
/learn-with-ai 帮我从零搭建一个 Python 爬虫并教会我每一步
```

也可以直接用自然语言触发，例如：`学习模式`、`拆解一下`、`一步步教我`、`复盘一下`、`引导我推`。

- 若你的宿主不支持后台任务完成自动唤醒，悬浮窗会进入 `🟡 待机唤醒` 模式并自动复制口令 **`继续`**，切回对话框 `Ctrl+V` 回车即可继续。
- 你也可以随时双击技能目录下的 **`启动学习悬浮窗.vbs`**（无黑框）或 **`启动学习悬浮窗.bat`** 手动弹出/唤起悬浮窗。

---

## 配置自己的模型 / API（右上角「⚙️ 换模型/API」）

打开悬浮窗后，点击右上角的 **`⚙️ 换模型/API`** 按钮，即可新增、编辑、删除渠道。窗口里已内置常用平台的一键填地址按钮：

| 平台 | 一键按钮 / Base URL | API Key | 模型名 Model 示例 |
|---|---|---|---|
| **DeepSeek 官方** | 点 `DeepSeek 官方`（自动填 `https://api.deepseek.com/v1`） | 在 DeepSeek 开放平台申请的密钥 | 留空自动拉取（或填 `deepseek-chat` / `deepseek-reasoner`） |
| **硅基流动 SiliconFlow** | 点 `硅基流动`（自动填 `https://api.siliconflow.cn/v1`） | 在硅基流动控制台申请的密钥 | 留空自动拉取（或填 `deepseek-ai/DeepSeek-V3` 等平台模型 ID） |
| **本地 Ollama** | 点 `本地 Ollama`（自动填 `http://127.0.0.1:11434/v1`） | **可留空**（本地免密） | 留空自动拉取本机已 `ollama pull` 的模型（如 `qwen2.5:7b`） |
| 其他 OpenAI 兼容服务 | 手动填 Base URL（自动纠错并补 `/v1`） | 对应平台密钥 | 点 `🔄 测试并拉取` 从列表选择 |

操作步骤：

1. 点对应的平台按钮自动填好地址（或手动输入 Base URL）；
2. 粘贴你自己的 API Key（本地 Ollama 不用填）；
3. Model 一栏可以留空，保存时会自动帮你拉取，也可以点 **`🔄 测试并拉取`** 后在下拉框里挑；
4. 点击 **`保存并启用`**，回到主界面顶部把讲解引擎切到刚添加的渠道即可开始 0 主对话积分讲解；想切回原 Agent 模型时随时切回 **「💬 原主对话框模型」**。

> 密钥只存在你电脑本地的用户配置目录（`%APPDATA%\LearnWithAI`）中，不会上传，也不会被打进任何 Git 提交或 Zip 包。

---

## 笔记归档到哪里？（默认兼容只有 C 盘的电脑）

点击顶部 **`📝 归档 Obsidian`**，会将「核心速查卡 + 完整讲义、真实执行输出与追问问答」追加保存为 `<YYYY-MM-DD>-<领域>.md`。

笔记保存目录自动按以下优先级解析：

1. 若你已在本地设置中指定过 `journal_dir`，优先使用你的指定目录；
2. 若 `%APPDATA%\LearnWithAI\env.json` 中存在 `source_dir`，保存到 `<source_dir>/journal`（例如通过 `install.bat` 安装时，笔记就放在技能源目录的 `journal` 下）；
3. 如果以上都不存在（例如纯 `npx skills add` 首次运行），自动保存到当前用户文档目录下的 **`~/Documents/LearnWithAI-Notes`**，绝不假定电脑有 D 盘。

---

## 目录结构

```text
learn-with-ai/
├── SKILL.md                      # 核心 Skill 协议（驱动悬浮窗与按步联动）
├── LICENSE                       # MIT 开源许可证
├── requirements.txt              # pywebview + httpx
├── install.bat                   # Windows 一键安装脚本（自动建 venv 并同步各 Agent）
├── 启动学习悬浮窗.vbs            # 一键弹出独立置顶桌面悬浮窗（无黑框，纯 ASCII）
├── 启动学习悬浮窗.bat            # 备用启动脚本（纯 ASCII）
├── scripts/
│   ├── tutor_config.py           # 多渠道 API 与路径配置管理
│   ├── tutor_prompts.py          # 零基础精讲提示词与 Obsidian 双层导出
│   ├── tutor_daemon.py           # 置顶双栏悬浮窗守护进程（HTTP/SSE + WebView2）
│   ├── tutor_ctl.py              # 主 Agent 桥接 CLI（含首次运行自动初始化 .venv）
│   └── ui/app.html               # 离线自包含双栏前端界面
└── references/
    ├── output-templates.md       # session.json 格式、范文与归档模板
    └── web-prompts.md            # 网页版 AI 可复制 Prompt 合集
```

## 开源协议

本项目基于 [MIT License](LICENSE) 开源，欢迎自由使用、修改与分享。
