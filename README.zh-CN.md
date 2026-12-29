# 跑路包 Go Bag

**把你和 AI 攒下的上下文打包，去哪儿都能带走。**

用 AI 助手干活，又想随时能换一家？这个 skill 把助手对你和你项目的了解写成一份交接手册，全是普通 Markdown，写给下一个助手看，让它接着干。不换也没关系，包先收拾好放着。（Go bag 就是提前备好、拎起来就走的应急包。）

它按开放的 [Agent Skills](https://agentskills.io) 格式写成，能装进 Claude、Codex 和其他 agent。打包这一步目前只在 Claude 里测过。

**DeClaude？先收拾行李。** 走、留、再看看都行，你的上下文得是你带得走的。

![站台长椅上放着一个敞开的帆布背包，里面整齐装着项目、记忆、习惯和技能。包上的吊牌写着 READY，十月、十一月、十二月都打了勾。后面停着四列火车，分别叫 Gemini、Claude、ChatGPT 和 DeepSeek。文字：随时打包，随时出发。](assets/go-bag.zh-CN.webp)

<sub>产品名称归各自公司所有，本项目与它们没有关联。</sub>

**1. 安装。**

```bash
npx skills add dukexu619/go-bag -g
```

想装进 Claude 应用，或者装成 Claude Code 插件，见[其他安装方式](#安装)。

**2. 打包。** Claude Code 里输入 `/go-bag`，Codex 里输入 `$go-bag`。聊天应用里说一句 `帮我收拾跑路包。` 你来挑项目，再回答几个问题。

**3. 想搬的时候再搬。** 把做好的文件交给另一个助手。[怎么搬](#搬过去)

[English](README.md) · [成品示例](examples/sample-handover/START_HERE.md) · [其他安装方式](#安装) · [为什么不直接用官方导出？](#为什么不直接用官方导出) · [测过什么](#测过什么)

> [!IMPORTANT]
> 快要走了？趁订阅和账号还在，先在网页版或桌面版做两份官方导出：**记忆**（设置 › 您的 Claude › 导出记忆）和**数据**（设置 › 隐私 › 导出数据）。数据的下载链接 24 小时后失效。如果只收到一个很小的 `manifest.json`，打开它，真正的下载链接在里面。

## 怎么用

先打命令，再说要做什么，例如 `/go-bag 更新我的交接手册`。

| 在哪里 | 命令 |
|---|---|
| Claude Code | `/go-bag` |
| Claude Code，装成插件 | `/go-bag:go-bag` |
| Codex | `$go-bag` |
| 聊天应用 | 不用命令，直接说下面的话 |

| 你想要 | 就这么说 |
|---|---|
| 一份交接手册 | `帮我收拾跑路包。` |
| 先看项目清单，再决定 | `列出我的项目，准备写交接手册，先不要动笔。` |
| 每月更新 | `更新我的交接手册。` |
| 一份能交给别的助手的副本 | `把我的交接手册合成一个文件，只要工作项目。` |
| 检查写得行不行 | `给我的交接手册考个试。` |

在 Codex 里请一定带上命令。它的命令行默认只让模型看到 skill 的名字，不带名字的话可能叫不醒它。

**不想用自己的数据，先试试看：** 先运行 `git clone https://github.com/dukexu619/go-bag` 拿到虚构的导出包，在这个文件夹里打开你的助手，说 `用 examples/made-up-export 写一份交接手册。`

## 搬过去

1. 先要一份副本：`把我的交接手册合成一个文件，只要工作项目。` 标了私人的内容，脚本会去掉；看不出属于哪个工作项目的，会列给你看，你定了才会写出文件，下次只列新的和改过的。脚本认不出所有私事，交出去之前请自己读一遍。
2. 在新助手那边新建一个对话或项目，把 `handover-work.md` 放进去。
3. 第一句话发这个：

```text
请读这份交接手册，从 START_HERE.md 开始。然后告诉我：我是谁，哪些事正在做，哪些事你必须先问我。
```

它说错的地方先纠正，再派活。交出去的只能是副本，不要给原来的文件夹，那里面还写着你没收进来的项目。

## 为什么不直接用官方导出

很多时候直接用就行。如果只想搬走保存的记忆，Claude 自己的记忆导出免费、一分钟搞定，给的也是 Markdown。跑路包更慢，要消耗你的用量，还会问你问题。它适合手上有好几个项目、来龙去脉都散在聊天里的人。

| | 你会拿到什么 |
|---|---|
| **Claude 的记忆导出** | 保存过的记忆，Markdown 文件。不含聊天 |
| **Claude 的数据导出** | 原样的聊天记录，包括你后来改了主意的。不含上传过的文件，artifact 只列链接 |
| **别家的导入功能** | ChatGPT 桌面版能从 Claude Code、Cowork 和 Cursor 导入。Gemini 可以粘贴记忆，也可以上传聊天的 ZIP，但欧洲经济区、瑞士和英国用不了，工作或学校账号也用不了 |
| **跑路包** | 每个项目一张卡：做到哪了，定了什么、为什么，下一步是什么。每条都有来源和日期，矛盾要么理顺要么问你，最后还有一套考题检验 |

前三行依据各家 2026-12-24 的帮助页。它们可以一起用：有导出包的话，跑路包就从导出包开始做。两种做法的效果还没有人并排比较过。

## 它解决什么

![左边是导出包里的四条聊天记录，右边是手册里的两条结论：40 道菜，并说明原来为什么是 48 道，标为本人说过；加一章酸面包，标为推断，因为是助手提的，本人没有同意。](assets/before-after.zh-CN.svg)

让模型写总结，出的毛病有规律。这个 skill 专门检查[八种写坏的情况](skills/go-bag/references/patterns.md)：

| # | 情况 | 改前 | 改后 |
|---|---|---|---|
| 1 | **建议变成了决定** | 加一章酸面包。 | 加一章酸面包也许合适。助手提的，还没同意。 |
| 2 | **改动被一笔带过** | 菜谱数量做了优化。 | 40 道菜。原来 48 道，后来去掉了要油炸的。 |
| 3 | **规矩没写适用范围** | Noor 不要讲故事。 | 做菜步骤里不讲故事，故事放在引言里。 |
| 4 | **转述改了轻重** | Noor 倾向于用克。 | "只用克，绝不用杯。" |
| 5 | **夸人代替了规矩** | Noor 很细心，讲究精确。 | 改用量之前，先告诉 Noor 这道菜是谁试过的。 |
| 6 | **决定没写原因** | 扁豆汤不收了。 | 扁豆汤不收了，三个试菜的人里有两个没做成。 |
| 7 | **会过期的时间词** | 出版社很快就回复。 | 出版社 2026 年 6 月前回复。 |
| 8 | **没解释的代号** | 把 B2 发给周四那帮人。 | 把第二批菜谱（B2）发给试菜的人。 |

## 你会得到什么

```
handover/
├── START_HERE.md        新助手先读它
├── working-with-me.md   你的规矩，以及哪些事要先问你
├── voice.md             你自己写的文字样本
├── pitfalls.md          踩过的坑
├── glossary.md          你常用的代号和简称是什么意思
├── projects/            每个项目一张卡：现状、决定和原因、下一步
├── selection.md         你挑了哪些项目，没挑哪些
├── open-questions.md    只有你能定的事
├── toolbox/             你自己写的 skill、定时任务、要另外保存的文件
├── selfcheck/           考题
└── raw/                 可选：官方导出包原件
```

全部是普通 Markdown，不靠任何一家的产品也能打开。

## 它怎么工作

1. **你来挑项目。** 它列出找到的所有项目，每个给一句建议。你说"按你的建议"或"除了 4 和 7 都要"就行。
2. **每条都写来源和日期。** 新助手对 `[said]` 照做，对 `[record]` 可以引用，对 `[inferred]` 要先问你。
3. **矛盾要么理顺，要么问你。** 两条都有日期，以新的为准；分不清的，列进待确认的问题。
4. **手册要考试。** 让一个没看过你资料的模型只读手册答题。有的题问过时的信息，有的题手册里根本没写。答错了就改手册。
5. **更新时只动有变化的地方。** 比如每月一次：逐个检查已收的项目有没有新进展，再对照你的要求和习惯有没有变。你手动改过的内容会保留，最后给你一份简短的改动清单。

## 安装

### Claude 应用

要先打开代码执行（设置 › 功能）。

1. 下载[这个仓库的 ZIP](https://github.com/dukexu619/go-bag/archive/refs/heads/main.zip) 并解压。
2. 把里面的 `skills/go-bag` 文件夹单独压缩成 zip。
3. 在应用里打开 Plugins › Add › Upload plugin。如果你看到的是 Customize，就走 Customize › Skills › + › Create skill › Upload a skill。

### Claude Code

```text
/plugin marketplace add dukexu619/go-bag
/plugin install go-bag@go-bag
```

### 其他助手

```bash
npx skills add dukexu619/go-bag -g
```

需要 Node.js 22.20 以上，它会问你装给哪个助手。不加 `-g` 就只装到当前文件夹。也可以直接把 `skills/go-bag` 复制到助手的 skill 文件夹。在别的助手里，它能打包的是那个助手读得到的内容。导出包读取脚本只认 Claude 的导出包；怎么从 ChatGPT 和 Gemini 导出，见[资料来源](skills/go-bag/references/sources.md#leaving-another-assistant)。

### 已经用不了 Claude

只要还能登录，先做好两份导出。然后用 Python 3.9 以上运行（很多 Mac 上要写 `python3`）：

```bash
git clone https://github.com/dukexu619/go-bag
cd go-bag
python skills/go-bag/scripts/read_export.py data.zip memory.zip --out work/
```

把 `work/` 和 `skills/go-bag/` 交给一个能读文件、能运行 Python 的助手，让它照着 `SKILL.md` 做。做完请删掉 `work/`，它和导出包一样私密。

## 测过什么

<!-- 考试结果：一次一行。写清模型、日期和版本再加，并和 README.md 保持一致。 -->

| 日期 | 版本 | 谁写的手册 | 谁考的试 | 结果 |
|---|---|---|---|---|
| 2026-12-24 | 0.4.0 | Claude Opus 5.6，用虚构的导出包 | Claude Haiku 5.5 | 16 题全对 |
| 2026-12-24 | 0.5.0 | Claude Opus 5.6，用虚构的导出包 | GPT（gpt-6-luna，在 Codex 里） | 16 题全对 |
| 2026-12-24 | 0.5.0 | 同一份手册 | Gemini（gemini-4-neon，在 Antigravity 里） | 16 题全对 |

- **0.5.0 的考试说明什么：** 两个模型都能读对一位虚构用户的手册。这不等于换过去以后，活能干得和原来的助手一样好。每个模型只考了一次，只拿到手册文件夹和题目，也不是在 ChatGPT 或 Gemini 的应用里考的。写手册的模型没看过题；出题和打分的都是 Claude 助手。
- **用 0.5.0 写和更新，2026-12-24：** Claude Sonnet 5.6 在看不到答案的全新会话里写了一份手册，又更新了一份。[写作案例](tests/cases.md) 12 条符合 11 条，更新案例 7 条全部符合。打分的是准备这一版的 Claude 助手，这次没有考试。
- **0.4.0 那次不算完全盲测。** 写手册的模型事先看到过一部分答案。那次做出的"只要工作项目"副本还漏进了一个私人项目，所以 0.5.0 重做了这一步。
- **在一个真实账号上完整跑过一遍：** 从 43 个项目里挑了 19 个。一个小模型答对了全部 12 题，但它的上下文里带着这位用户的记忆摘要，只算预演。
- **更新只试过一次，** 而且是手册写成的当天。隔一个月再更新的情况还没试过。
- **`read_export.py`** 只在虚构的导出包上跑过，数据导出和记忆 ZIP 都是。你的如果长得不一样，请看 [CONTRIBUTING](CONTRIBUTING.md)。
- **"只要工作项目"的副本有局限。** 工作项目卡片里的内容，提到工作项目的内容，还有写在它的待定问题下面的内容，会直接写进副本，不列给你看，除非标了私人、提到私人项目，或者像是写了密码。夹在里面、又没有这些特征的私事会跟着出去。密钥扫描也只认得常见格式。交出去之前，请自己读一遍。
- **安装** 在 Claude Code 上试过，也用 `npx skills` 给 Codex、Cursor 和 Gemini CLI 装过。到目前为止，用这个 skill 写过、更新过手册的只有 Claude；GPT 和 Gemini 只读过手册。

## 参考

- [SKILL.md](skills/go-bag/SKILL.md)，以及[格式](skills/go-bag/references/format.md)、[资料来源](skills/go-bag/references/sources.md)、[八种情况](skills/go-bag/references/patterns.md)、[交接](skills/go-bag/references/handing-over.md)、[更新](skills/go-bag/references/updating.md)
- 脚本：Python 3.9 以上，不用装别的，不联网
  - [`read_export.py`](skills/go-bag/scripts/read_export.py)：把 Claude 的官方导出转成可读的 Markdown
  - [`check_book.py`](skills/go-bag/scripts/check_book.py)：检查漏标来源、过期项目、已过的截止日期、会过期的时间词和密钥
  - [`bundle.py`](skills/go-bag/scripts/bundle.py)：做出交给别的助手的副本，一个文件或一个文件夹
- [虚构的导出包](examples/made-up-export/README.md)，以及[里面埋的陷阱](tests/cases.md)（有剧透）
- [设计说明](docs/DESIGN.zh-CN.md)
- [更新记录](CHANGELOG.md)

## 手册请放在私密的地方

这个仓库是工具。你的手册里有你的生活和没发表的工作，请放在私有仓库或本地文件夹，不要放进这个仓库的 fork。

## 致谢

结构和写法从这些仓库学到很多：[humanizer](https://github.com/blader/humanizer)、[nature-skills](https://github.com/Yuan1z0825/nature-skills)、[mattpocock/skills](https://github.com/mattpocock/skills)、[superpowers](https://github.com/obra/superpowers)、[anthropics/skills](https://github.com/anthropics/skills)。

[MIT](LICENSE)。独立项目，与 Anthropic、OpenAI、Google 以及 DeClaude 的发起者都没有关系。
