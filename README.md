# learn-with-ai

给 AI 编程 Agent 加的一个桌面悬浮学习窗（Windows）。

平时让 Claude Code、Cursor、dsh 这类 Agent 写东西很快，但它们写完你往往只落下一堆看不懂的代码。这个项目做的事是：你说想学什么东西，Agent 先只读看看环境，把任务拆成几步写进悬浮窗，然后**停下来等你点按钮**，而不是自己闷头全跑完。

讲解可以在悬浮窗里直接问你自己的 API（DeepSeek、硅基流动、本地 Ollama 都行），也可以切回当前 Agent 的对话模型。只有需要真正改文件、跑命令的时候，悬浮窗才通知 Agent 去执行当前那一步，把真实输出带回来。

```text
/ learn-with-ai 教我做 xxx
        │
        ▼
Agent 只读摸底，拆成几步写进悬浮窗（不先动手）
        │
        ▼
你在悬浮窗里看讲解、随便追问
   ├─ 没配置外部 API → 切回「原主对话框模型」，让当前 Agent 写讲义
   └─ 配了 API      → 悬浮窗直接调你的接口流式回答
        │
        ▼
点「▶ 让 xx 执行第 k 步」→ Agent 只做这一步 → 把命令输出推回悬浮窗
```

## 它能干什么

- **左栏步骤，右栏讲解**：左边是拆好的步骤列表，右边是讲解正文和底部追问框。代码块可以一键复制。
- **三种拆法**：界面左上角会显示当前模式——
  - `边学边做`：做项目或跑工具用，拆成几步按步执行。
  - `拆解复盘`：已经有现成代码或成果，按模块拆开讲原理，不重做。
  - `引导思考`：数学、算法或概念题，先给思路和提示，不直接甩最终答案。
- **讲解接口自己换**：右上角 `⚙️ 换模型/API` 里可以加多套 OpenAI 兼容接口，顶部下拉框随时切换。不填外部接口也能用，默认走当前对话的模型。
- **笔记导出 Markdown**：点顶栏 `💾 存笔记`，会把当前这一课的速查要点、每步讲解、真实执行输出和你的追问问答拼成一篇 Markdown，追加到当天的笔记文件里（文件名是 `YYYY-MM-DD-领域.md`），可以直接放进 Obsidian 库。

它**做不到**的事也先写清楚：

- 只在 **Windows 10 / 11** 上跑过。代码里非 Windows 分支做了基本兼容，但没实测，Mac/Linux 用户慎用。
- 悬浮窗按钮能不能自动唤醒 Agent 干活，取决于你用的 Agent 支不支持后台任务回调。不支持的话，点按钮后窗口会帮你复制「继续」两个字，切回对话框 `Ctrl+V` 发出去就行，不用手打。
- 外部 API 也不是完全不要钱，只是不走你编程 Agent 套餐的额度，扣的是你填的那个 API 账户的余额（Ollama 本地跑不要钱）。

## 环境要求

- Windows 10 或 Windows 11。
- **Python 3.10 及以上**。安装时记得勾上 `Add python.exe to PATH`。
- **Edge WebView2**：Win10/11 系统一般自带，不用额外装。如果打开窗口白屏或报 WebView2 缺失，去微软官网装一下 [Evergreen 运行时](https://developer.microsoft.com/zh-cn/microsoft-edge/webview2/)。
- 首次运行需要联网装两个 Python 包：`pywebview` 和 `httpx`。

## 安装

### 方式一：下载 zip，双击 `install.bat`（推荐给不熟命令行的）

1. 去 [Releases](https://github.com/attentionisyouneed/learn-with-ai/releases/latest) 下载 `learn-with-ai.zip`。
2. **完整解压**到一个固定目录，比如 `D:\tools\learn-with-ai`。不要直接在压缩软件窗口里双击，解压后把文件夹删了就打不开了。
3. 双击 `install.bat`。它会：
   - 在当前目录建一个 `.venv` 并装好依赖（先试清华镜像，失败换 PyPI 官方源）；
   - 把你已经装了的 Agent 工具都扫一遍，把技能文件复制到它们各自的 skills 目录（`~/.agents/skills`、`~/.dsh/skills`、`~/.cursor/skills`、`~/.claude/skills`、`~/.gemini/config/skills`、`~/.codex/skills`、`~/.workbuddy/skills` 等）；
   - 顺便给 OpenCode、Codex、Gemini CLI 写好斜杠命令入口。
4. 装完在 Agent 里**新开一个对话**，输入 `/learn-with-ai 你的任务`。旧对话如果提示找不到技能，开新对话就有了。

### 方式二：用 `npx skills` 安装

如果你装了 Node.js，可以直接用 [skills CLI](https://github.com/vercel-labs/skills)：

```bash
# 装到当前项目（只在这个仓库里生效）
npx skills add attentionisyouneed/learn-with-ai

# 或者加 -g 装到全局用户目录（所有项目都能用）
npx skills add attentionisyouneed/learn-with-ai -g
```

这条路径不需要手动运行 `install.bat`：第一次调用 `/learn-with-ai` 时，`tutor_ctl.py` 发现没有 `.venv` 或缺 `httpx`，会自己在技能目录下建 `.venv`、装依赖并写好配置。第一次大概要等一两分钟下载包，终端里看到 pip 输出是正常的。

注意：`npx skills` 装出来的路径和你自己 Agent 默认扫描的目录不一定一样，如果输入 `/learn-with-ai` 没反应，直接对 Agent 说「读取 `<你安装位置>/SKILL.md`，按里面的说明执行」即可。

## 怎么用

装好后在对话框输入：

```text
/learn-with-ai 带我写一个 Python 脚本批量重命名文件，顺便教我原理
```

不想打斜杠命令也行，说「开启学习模式，带我拆解一下这个文件夹」「帮我复盘一下这个项目」这类话也会触发。退出学习模式就直接说「正常回答」或「后面直接做完」。

悬浮窗按钮和状态说明：

| 位置 | 文字 | 作用 |
|---|---|---|
| 左侧列表 | 步骤标题 | 点哪条看哪条，不会自动往下跑 |
| 右侧主按钮 | `📖 开始通俗讲解这一步` | 生成这一步的大白话讲解 |
| 右侧主按钮 | `▶ 让 <Agent名> 执行第 k 步` | 让当前 Agent 去执行这一步，完成后把结果写回来 |
| 右侧次按钮 | `⚡ 全部自动做完` | 不想一步一步等时点它，Agent 会把剩余步骤连着跑完 |
| 底部输入框 | `追问` | 接着当前这一步继续问，可以反复问 |
| 顶栏下拉框 | 模型名称 | 切换「原主对话框模型」和你保存的外部 API |
| 顶栏按钮 | `⚙️ 换模型/API` | 新增、编辑、删除外部接口配置 |
| 顶栏按钮 | `💾 存笔记` | 把当前学习进度存成 Markdown |

平时想手动把悬浮窗叫出来（比如关掉了窗口但任务还没做完），双击技能目录里的 `启动学习悬浮窗.vbs`（无黑框），它会接着上次的进度显示。

## 配置自己的 API

不配外部 API 也能用：在顶栏下拉框选「💬 原主对话框模型」，Agent 会把讲解写好推到悬浮窗右栏。

如果你想在悬浮窗里直接追问、少占主对话上下文，点右上角 **`⚙️ 换模型/API`**，弹窗里已经放了几个一键填地址的按钮：

| 平台 | 一键按钮 | Base URL（自动填好） | API Key | 模型名 |
|---|---|---|---|---|
| DeepSeek 官方 | `DeepSeek 官方` | `https://api.deepseek.com/v1` | 必填 | 留空自动拉取，或手填 `deepseek-chat` |
| 硅基流动 | `硅基流动` | `https://api.siliconflow.cn/v1` | 必填 | 留空自动拉取，或填平台上的模型 ID |
| OpenRouter | `OpenRouter` | `https://openrouter.ai/api/v1` | 必填 | 留空自动拉取 |
| 本地 Ollama | `本地 Ollama` | `http://127.0.0.1:11434/v1` | 留空 | 留空自动拉取本机模型 |

操作顺序：

1. 点上面的平台按钮填好地址，粘贴你的 API Key（Ollama 不用填）。
2. 点 `🔄 测试并拉取` 验证能不能连上，顺便把模型列表拉下来选；不点也行，模型名留空保存时会自动拉。
3. 点 **`保存并启用`**，弹窗关掉后确认顶栏下拉框停在刚加的这个渠道上。

填 `127.0.0.1` 或 `localhost` 时会自动直连，不走系统代理，本机跑了 Clash/v2ray 也不会把 Ollama 请求发到代理上去。

密钥存在 `%APPDATA%\LearnWithAI\` 下面的配置文件里，权限只限你当前 Windows 用户，不会被复制进任何 skills 目录或打进 zip。

## 笔记存到哪里

点 `💾 存笔记` 时，保存目录按下面的顺序找：

1. 你本机配置里如果显式改过 `journal_dir`，用你改的那个。
2. 看 `%APPDATA%\LearnWithAI\env.json` 里有没有 `source_dir`，有就存到 `<source_dir>\journal\`（双击 `install.bat` 安装的话，就是解压目录下的 `journal` 文件夹）。
3. 都没有（比如纯用 `npx skills` 装的），存到 `文档\LearnWithAI-Notes`（即 `C:\Users\<你>\Documents\LearnWithAI-Notes`）。

也就是说不会假设你的电脑有 D 盘。

## 常见问题

**第一次运行等了很久还没弹窗？**
第一次会现场下载安装 `pywebview` 和 `httpx`，国内网络如果访问 PyPI 慢会重试镜像，一般两分钟内装完。可以看一眼技能目录下有没有生成 `.venv\Scripts\python.exe`，有了就说明快好了。

**提示 `python` 不是内部或外部命令？**
Python 没加进 PATH。重新运行 Python 安装包选 `Modify` 勾上 PATH，或者直接运行技能目录里的 `install.bat`（如果系统里装了但 PATH 没配，先手动修好 PATH 再跑）。

**点了执行按钮，Agent 没反应，窗口提示复制了「继续」？**
说明你当前这个 Agent 前端不支持后台任务完成唤醒（或者你没在后台挂着 `wait`）。切回 Agent 对话框，按 `Ctrl+V` 回车就行。按钮执行结果已经保存在悬浮窗里了，不会丢。

**窗口白屏 / 提示 WebView2 相关报错？**
多半是系统精简掉了 WebView2，装一下 [微软官方 WebView2 运行时](https://developer.microsoft.com/zh-cn/microsoft-edge/webview2/) 再试。

**Ollama 连不上？**
确认 `ollama serve` 在跑（或者你打开过 Ollama 桌面端），并且浏览器能打开 `http://127.0.0.1:11434`。模型名留空点 `🔄 测试并拉取`，能列出你本地拉过的模型就说明通了。

**想卸载？**
删除 `install.bat` 复制过去的几个技能目录下的 `learn-with-ai` 文件夹即可，例如 `%USERPROFILE%\.agents\skills\learn-with-ai`、`%USERPROFILE%\.dsh\skills\learn-with-ai` 等。想连 API Key 一起清掉，再删 `%APPDATA%\LearnWithAI` 文件夹。`.venv` 和 `journal`（你的笔记）在解压目录里，删解压目录前记得先把 `journal` 里的笔记拷走。

## 目录结构

```text
learn-with-ai/
├── SKILL.md                    # Agent 读的规则文件：怎么拆步骤、怎么跟悬浮窗配合
├── install.bat                 # 一键建 venv + 复制到本机各 Agent 技能目录
├── 启动学习悬浮窗.vbs          # 手动唤起悬浮窗（纯 ASCII，避免编码报错）
├── 启动学习悬浮窗.bat          # 备用启动脚本
├── requirements.txt            # 只有 pywebview 和 httpx
├── scripts/
│   ├── tutor_ctl.py            # 命令行桥：Agent 通过它加载步骤、等按钮事件、回传结果
│   ├── tutor_daemon.py         # 常驻后台服务 + WebView2 窗口（只监听 127.0.0.1，带随机 token）
│   ├── tutor_config.py         # 接口配置读写、模型列表拉取、路径解析
│   ├── tutor_prompts.py        # 讲解用的提示词模板和笔记 Markdown 拼装
│   └── ui/app.html             # 悬浮窗前端页面（无外部 CDN，离线可开）
└── references/                 # 给 Agent 参考的模板和网页版提示词
```

## 隐私说明

- 悬浮窗后台服务只绑定 `127.0.0.1` 的随机空闲端口，并且每个请求都要带启动时随机生成的 token，局域网上的其他机器访问不到。
- 不调外部 API 时，内容只在你的 Agent 和本地悬浮窗之间传；调外部 API 时，发送的内容只发给你自己填的那个接口地址。
- 没有任何遥测上报，代码里也不带任何预设的第三方接口地址或密钥。

## License

[MIT](LICENSE)
