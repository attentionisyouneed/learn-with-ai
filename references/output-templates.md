# 示例与数据格式参考（`learn-with-ai` v2.3）

## 1. 主 Agent 传给悬浮窗的 `session.json` 结构示例

把长任务拆成 **4～10+ 个细粒度小步**，每步带上足够丰富的 `planned_commands_or_code` 与 `raw_context`，外部便宜/免费 API 才能讲得比大纲细 10 倍：

```json
{
  "title": "把 Python 小工具打包成 Windows 安装包",
  "mode": "review",
  "domain": "Python打包与发布",
  "overview": "把原本只有自己电脑能跑的 Python 脚本，打包成别人下载双击就能装的 Setup.exe，并安全发到 GitHub。",
  "steps": [
    {
      "number": 1,
      "title": "新建干净的虚拟环境 .venv",
      "summary": "给打包专用一个空房间，避免把全局无关的大库一起塞进安装包。",
      "target_files": ["requirements.txt"],
      "planned_commands_or_code": "python -m venv .venv\n.venv\\Scripts\\pip.exe install -r requirements.txt",
      "key_concepts": ["虚拟环境", "依赖隔离"],
      "raw_context": "如果直接用全局 Python 打包，PyInstaller 会顺手把全局装的 numpy、pandas 等几百 MB 垃圾一起打进去。"
    }
  ]
}
```

> `mode` 取值：
> - `"task"`：未开始的工程/代码/实操（悬浮窗支持预习、点按钮让当前 Agent 执行单步、快进执行剩余）
> - `"review"`：已完成成果复盘（悬浮窗左侧目录点菜、纯精讲、上下节切换）
> - `"guide"`：数学/算法/概念推导（不泄底、一步一引导、给最小提示）

---

## 2. 零基础「三岁小孩」精讲范文（彻底去八股）

> **正确示范（讲解 `python -m venv .venv`）：**
>
> **这步到底在干嘛？**  
> 想象你要给朋友寄一份“组装乐高”的包裹，里面应该只放这套乐高需要的积木。如果你直接把你整个卧室（全局 Python 环境）连同书桌、足球全装箱寄过去，包裹肯定重得抬不动。`venv` 就是在当前项目旁边**划出一个只属于这个项目的空储物间**，等会儿只把本项目真要用到的 5 个工具搬进来，这样后面打包出来的软件才不会莫名其妙胖成几个 G。
>
> **命令逐个词拆开看**（在 PowerShell / 终端里敲）：
> - `python`：喊一声电脑里装好的 Python 干活；
> - `-m venv`：让 Python 拿出它自带的“建小房间”工具（`-m` 就是 module 的缩写，意思是运行某个内置模块）；
> - `.venv`：给这个新建的文件夹起名叫 `.venv`（前面加个点，意思是“这是辅助目录，平时别乱动它”）。
>
> **🤔 你看到这儿可能会奇怪：**  
> *“建完小房间，我直接敲 `pip install` 不行吗？为什么要多写前面那串 `.venv\Scripts\pip.exe`？”*  
> 因为不写前缀的话，电脑会习惯性地去敲**全局大房间**的 `pip`，新装的包根本没进 `.venv`！写全路径就是明确指定：“用 `.venv` 小房间里那把专用的安装器来装东西”。
>
> **反面示范（严禁出现！）**：  
> `> **[方法：最小化构建环境 | 知识点：依赖闭包 —— 防止无关包打入]**`（← 太八股、黑话堆砌，小白看完还是懵！）

---

## 3. Obsidian 双层归档笔记模板（顶部速查卡 + 下方完整细讲）

```markdown
---
date: 2026-12-23
tags: [learn-with-ai, review, Python打包与发布]
mode: review
topic: 把 Python 小工具打包成 Windows 安装包
---

## 把 Python 小工具打包成 Windows 安装包（2026-12-23 23:55）

### ⚡ 核心速查卡

- **核心本质**：把个人脚本做成别人双击能装的软件，关键是「配置放 `%APPDATA%` + 最小 `.venv` 打包 + 安装向导固实压缩 + 源码/安装包分离发布」。
- **最容易栽的坑**：无黑框 `--windowed` 下 `sys.stdout` 为空，内嵌服务端不关默认日志格式化（`log_config=None`）会当场启动崩溃。
- **关联概念**：[[虚拟环境]]、[[PyInstaller]]、[[NSIS]]、[[GitHub Releases]]

### 📖 完整细讲讲义与卡点问答存档

#### 第 1 步：新建干净的虚拟环境 .venv（已预习）

（此处完整保留本步的大白话类比、逐参数拆解、用户全部追问与回答，以及 `<details>` 折叠的真实运行输出）
```
