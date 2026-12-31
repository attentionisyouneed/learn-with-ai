# learn-with-ai

A desktop floating tutor window for coding agents (Windows).

Coding agents like Claude Code, Cursor, or DeepSeek Harness can build things fast, but when they do, you usually end up with a pile of code you can't explain. This skill makes the agent slow down: it scans your environment read-only, breaks the task into small steps inside a separate always-on-top window, and **waits for you to click a button** instead of doing everything on its own.

You can get explanations inside the window using your own API key (DeepSeek, SiliconFlow, OpenRouter, or a local Ollama server), or route the explanations back to your agent's own model. Only when a step actually needs to edit files or run commands does the window hand that single step back to your agent and collect the real terminal output.

```text
/learn-with-ai teach me how to build <task>
        |
        v
Agent inspects read-only and writes N steps into the window (changes nothing yet)
        |
        v
You read the explanation and ask follow-up questions in the window
   |-- no external API configured -> uses your agent's own model ("host dialog")
   |-- external API configured    -> window calls your API directly (streaming)
        |
        v
Click "Run step k" -> agent executes ONLY step k -> real output appears in the window
```

## What it does

- **Steps on the left, lesson on the right**: the left sidebar lists every step and its status; the right pane renders Markdown with one-click code copying and a bottom box for follow-up questions.
- **Three modes** (shown as a badge in the top-left of the window):
  - *Build & learn* (`边学边做`): for coding and tooling tasks. Split into steps and executed one by one.
  - *Walkthrough* (`拆解复盘`): for an existing project or finished result. Explains it piece by piece without redoing the work.
  - *Guided reasoning* (`引导思考`): for math, algorithms, and concepts. Gives hints and one small question at a time instead of dumping the final answer.
- **Bring your own model**: click the settings button in the top bar (`⚙️ 换模型/API`) to add multiple OpenAI-compatible endpoints and switch between them from the top dropdown. You don't have to add any API at all — the default engine uses the model in your current agent conversation.
- **Export Markdown notes**: click `💾 存笔记` in the top bar to append the session's summary, step-by-step explanations, real command outputs, and your Q&A history into a daily Markdown file named `YYYY-MM-DD-<topic>.md`. Drop the folder into an Obsidian vault and it just works.

Things it **does not** do, upfront:

- **Only tested on Windows 10 / 11.** The Python scripts have basic non-Windows fallbacks, but the floating window and `.bat` installer are built for Windows. Mac/Linux users are on their own for now.
- **Auto-wakeup depends on your agent.** If your agent harness supports background-task completion notifications, clicking a button in the window wakes the agent automatically. If it doesn't, the window copies the word `继续` ("continue") to your clipboard — switch to the chat, press `Ctrl+V` and Enter, and the agent picks up right where it left off.
- **"External API" doesn't mean free money.** Using DeepSeek or SiliconFlow avoids burning your coding agent's plan quota, but bills that API account instead. Local Ollama is free.

## Requirements

- Windows 10 or Windows 11.
- **Python 3.10+**. During installation, check **Add python.exe to PATH**.
- **Microsoft Edge WebView2 Runtime**. Preinstalled on almost all Windows 10/11 machines. If the window opens blank or complains about WebView2, grab the official [Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/).
- Internet access on first run to download two Python packages: `pywebview` and `httpx`.

## Install

### Option 1: Download the zip and double-click `install.bat` (easiest)

1. Download `learn-with-ai.zip` from the [latest release](https://github.com/attentionisyouneed/learn-with-ai/releases/latest).
2. **Extract it fully** to a folder you'll keep, e.g. `C:\tools\learn-with-ai`. Don't run it directly inside an archive preview window, and don't delete the extracted folder afterwards — that's where your `.venv` and notes live.
3. Double-click `install.bat`. It will:
   - create `.venv` in that folder and install `pywebview` + `httpx` (tries the Tsinghua mirror first, falls back to official PyPI);
   - detect which agent tools you have installed and copy the skill into their skills folders (`~/.agents/skills`, `~/.dsh/skills`, `~/.cursor/skills`, `~/.claude/skills`, `~/.gemini/config/skills`, `~/.codex/skills`, `~/.workbuddy/skills`, etc.);
   - write `/learn-with-ai` command shims for OpenCode, Codex, and Gemini CLI if those tools are installed.
4. Open a **new conversation** in your agent and type `/learn-with-ai <what you want to learn>`. If an existing chat says the skill isn't found, start a fresh chat so it reloads the skill list.

### Option 2: Install with `npx skills`

If you have Node.js installed, you can use the [skills CLI](https://github.com/vercel-labs/skills):

```bash
# Install into the current project (project-scoped, the default)
npx skills add attentionisyouneed/learn-with-ai

# Or install globally for your user (-g) so every project can use it
npx skills add attentionisyouneed/learn-with-ai -g
```

You don't need to run `install.bat` this way. On the very first invocation of `/learn-with-ai`, `tutor_ctl.py` notices that `.venv` or `httpx` is missing, creates `.venv` inside the skill folder, installs the dependencies, writes `env.json`, and then starts normally. Expect the first run to take 1–2 minutes while pip downloads packages.

Heads-up: if `npx skills` installs into a non-standard folder for your agent, `/learn-with-ai` might not auto-register. In that case just tell your agent: `Read <path-to-installed-folder>/SKILL.md and follow its instructions`.

## Usage

In your agent chat:

```text
/learn-with-ai Help me write a Python script to batch-rename my photos and teach me how it works
```

You don't strictly need the slash command. Saying things like `Start learning mode and break this task down into steps` or `Teach me this codebase step by step` also works. To turn it off and go back to normal answers, say `Stop learning mode` or `Just finish the rest directly`.

Button reference (labels shown in the app's UI, which is currently in Chinese):

| Where | Label on screen | What it does |
|---|---|---|
| Left sidebar | Step titles | Click any step to read it; nothing runs automatically |
| Main pane button | `📖 开始通俗讲解这一步` | Explain this step in plain language |
| Main pane button | `▶ 让 <Agent> 执行第 k 步` | Have your agent execute only step *k* and report back |
| Secondary button | `⚡ 全部自动做完` | Run all remaining steps in sequence if you don't want to click each one |
| Bottom input | `追问` | Ask a follow-up question about the current step |
| Top dropdown | Model name | Switch between your agent's model and your saved API profiles |
| Top-right button | `⚙️ 换模型/API` | Add, edit, or delete API endpoints |
| Top-right button | `💾 存笔记` | Save the current session to a Markdown file |

If you close the floating window by accident, double-click `启动学习悬浮窗.vbs` in the skill folder (or `.bat` as a fallback) to bring it back with your progress intact. The `.vbs` and `.bat` launchers are pure ASCII so Windows Script Host never chokes on encoding.

## Setting up your own API

You can skip this section completely. With no external API configured, keep the top dropdown on **「💬 原主对话框模型」** (your agent's own model) and the agent will write lessons into the window for you.

To ask follow-up questions directly in the window without spending your agent's context, click **`⚙️ 换模型/API`** (top-right). The dialog includes preset buttons that fill in the base URL for you:

| Provider | Preset button | Base URL (auto-filled) | API Key | Model |
|---|---|---|---|---|
| DeepSeek | `DeepSeek 官方` | `https://api.deepseek.com/v1` | Required | Leave blank to auto-fetch, or type `deepseek-chat` |
| SiliconFlow | `硅基流动` | `https://api.siliconflow.cn/v1` | Required | Leave blank to auto-fetch, or paste a model ID |
| OpenRouter | `OpenRouter` | `https://openrouter.ai/api/v1` | Required | Leave blank to auto-fetch |
| Local Ollama | `本地 Ollama` | `http://127.0.0.1:11434/v1` | Leave blank | Leave blank to auto-fetch local models |

Steps:

1. Click a preset button (or type any OpenAI-compatible Base URL) and paste your API key. Leave it blank for local Ollama.
2. Click `🔄 测试并拉取` to test the connection and pick from a list of models. Or just leave the model field empty — saving will fetch and pick one automatically.
3. Click **`保存并启用`** (Save & enable), then make sure the top dropdown on the main window points to the profile you just added.

Requests to `127.0.0.1` or `localhost` automatically bypass your system proxy, so a running Clash/V2Ray instance won't hijack local Ollama traffic.

API keys are stored under `%APPDATA%\LearnWithAI\` for your Windows user account only. They are never copied into skill folders and never included in the zip or Git repo.

## Where notes are saved

Clicking `💾 存笔记` picks the first available location in this order:

1. A `journal_dir` you explicitly configured in local settings.
2. `<source_dir>\journal\` using `source_dir` from `%APPDATA%\LearnWithAI\env.json` (with `install.bat`, this is the `journal` folder inside the folder you extracted).
3. `~/Documents/LearnWithAI-Notes` (`C:\Users\<you>\Documents\LearnWithAI-Notes`), used by default for pure `npx skills` installs.

It never assumes you have a D: drive.

## Troubleshooting

**First launch is taking forever and no window appears.**
It's downloading and installing `pywebview` and `httpx` into `.venv`. On slow connections pip retries mirrors before falling back, which can take up to 2 minutes. You can watch `.venv\Scripts\python.exe` appear in the skill folder — once it's there, the window is close behind.

**`'python' is not recognized as an internal or external command`.**
Python isn't on your PATH. Re-run the Python installer, choose `Modify`, and check `Add Python to environment variables`, or run `python` from where you installed it.

**I clicked Run step, but my agent didn't wake up — it just says a command was copied.**
Your agent harness doesn't support background-task wakeup (or `wait` isn't running in the background). Switch to the chat window, press `Ctrl+V` and hit Enter. Nothing is lost; the pending action is already queued.

**Blank white window, or WebView2 errors.**
Your system is missing WebView2 (common on stripped-down "Lite" ISOs). Install the [official WebView2 runtime](https://developer.microsoft.com/microsoft-edge/webview2/) and relaunch.

**Can't connect to Ollama.**
Make sure `ollama serve` is running (or the Ollama desktop tray app is open) and `http://127.0.0.1:11434` loads in your browser. In settings, click the `本地 Ollama` preset and hit `🔄 测试并拉取` — seeing your locally pulled models in the dropdown means it's working.

**Uninstalling.**
Delete the `learn-with-ai` folder inside each skill directory that `install.bat` copied to (for example `%USERPROFILE%\.agents\skills\learn-with-ai` and `%USERPROFILE%\.dsh\skills\learn-with-ai`). To wipe your saved API keys too, delete `%APPDATA%\LearnWithAI`. Your notes in `journal/` are plain Markdown files — copy them out before deleting your extracted folder.

## Project layout

```text
learn-with-ai/
├── SKILL.md                    # The instructions your agent reads and follows
├── install.bat                 # Creates .venv and copies the skill to detected agent folders
├── 启动学习悬浮窗.vbs          # Manual launcher (no console window; pure ASCII)
├── 启动学习悬浮窗.bat          # Fallback launcher
├── requirements.txt            # pywebview + httpx
├── scripts/
│   ├── tutor_ctl.py            # CLI bridge: load steps, await button events, push outputs back
│   ├── tutor_daemon.py         # Local HTTP server + pywebview window (binds 127.0.0.1, token-protected)
│   ├── tutor_config.py         # API profiles, model fetching, path resolution
│   ├── tutor_prompts.py        # Teaching prompts and Markdown note formatting
│   └── ui/app.html             # Self-contained frontend (no external CDNs, works offline)
└── references/                 # Session JSON templates and prompts for web chatbots
```

## Privacy

- The local backend only listens on `127.0.0.1` on a random free port, and every HTTP request requires a random token generated at startup. Other machines on your LAN can't reach it.
- If you use your agent's model, lesson text travels only between your agent and the local window. If you configure an external API, prompts go directly to the endpoint you configured — nowhere else.
- No telemetry, no analytics, and no hardcoded third-party endpoints or keys in the source code.

## License

[MIT](LICENSE)
