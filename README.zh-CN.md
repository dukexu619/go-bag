# 跑路包 Go Bag

**把你和 AI 攒下的上下文打包，去哪儿都能带走。**

![X 光动画。笔记本、文件夹、手表、扳手和急救包从电脑、手机和音箱里飞出来，装进一个透明的背包。扫描线扫过，标出记忆、项目、习惯、技能和教训。然后背包移到另一台设备旁边，那边开始接着干活。](assets/go-bag.zh-CN.webp)

Go bag 是提前收拾好、拎起来就能走的应急包。这个 skill 替你的 AI 工作收拾一个：把助手对你和你项目的了解写成一份交接手册，换一个模型也能接着干。

把这句话发给你的助手，就能安装：

```text
请从 https://github.com/dukexu619/go-bag 帮我安装这个 skill。
```

会用命令行的话：

```bash
npx skills add dukexu619/go-bag
```

[English](README.md) · [成品示例](examples/sample-handover/START_HERE.md) · [其他安装方式](#安装) · [证据和局限](#证据和局限)

## 怎么用

| 你想要 | 就这么说 |
|---|---|
| 一份交接手册 | `帮我收拾跑路包。` |
| 先看项目清单，再决定 | `列出我的项目，准备写交接手册，先不要动笔。` |
| 每月更新 | `更新我的交接手册。` |
| 合成一个文件，给 ChatGPT 或 Gemini | `把我的交接手册合成一个文件，只要工作项目。` |
| 检查写得行不行 | `给我的交接手册考个试。` |
| 不用自己的数据，先试试 | `用 examples/made-up-export 写一份交接手册。` |

过程中只需要你做两件事：挑出要收进手册的项目，回答资料里没有定论的问题。

> [!IMPORTANT]
> 请在付费订阅**结束之前**导出数据（设置 › 隐私 › 导出数据）。免费账号的导出会少一些内容，例如定时任务。

## 它解决什么

![左边是导出包里的四条聊天记录，右边是手册里的两条结论：样点 23 个，并说明原来为什么是 24 个，标为本人说过；加一张地图，标为推断，因为是助手提的，本人没有同意。](assets/before-after.zh-CN.svg)

官方导出会留下你说过的每一句话，包括后来改了主意的。随手让模型写个总结，又会有别的毛病。这个 skill 专门检查[八种写坏的情况](skills/go-bag/references/patterns.md)：

| # | 情况 | 改前 | 改后 |
|---|---|---|---|
| 1 | **建议变成了决定** | 给审稿人 2 加一张地图。 | 加地图也许能回应审稿人 2。助手提的，还没同意。 |
| 2 | **改动被一笔带过** | 样点数量做了优化。 | 23 个样点。原来 24 个，后来去掉了 7 号点。 |
| 3 | **规矩没写适用范围** | Lin 不想在结果里看到限制条件。 | 写论文时，限制条件放在 limitations 一节。 |
| 4 | **转述改了轻重** | Lin 倾向于不用 Python。 | "除非没有别的办法，不要用 Python。" |
| 5 | **夸人代替了规矩** | Lin 很严谨，重视准确。 | 改手稿里的数字之前，先告诉 Lin 新数字从哪来。 |
| 6 | **决定没写原因** | 7 号点已排除。 | 去掉 7 号点，因为它的记录仪 2021 年移过位置。 |
| 7 | **会过期的时间词** | 基金结果很快就出。 | 基金结果预计 2026 年夏天出。 |
| 8 | **没解释的代号** | 去掉 S7 重跑 M3。 | 去掉 7 号点，重跑恢复模型（M3）。 |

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
├── toolbox/             你自己写的 skill、定时任务、要下载的文件
├── selfcheck/           考题
└── raw/                 可选：官方导出包原件
```

全部是普通 Markdown，能读文件的模型都能用。

## 它怎么工作

1. **你来挑项目。** 它列出找到的所有项目，每个给一句建议。你说"按你的建议"或"除了 4 和 7 都要"就行。
2. **每条都写来源和日期。** 新助手对 `[said]` 照做，对 `[record]` 可以引用，对 `[inferred]` 要先问你。
3. **矛盾要么理顺，要么问你。** 两条都有日期，以新的为准；分不清的，列进待确认的问题。
4. **手册要考试。** 让一个没看过你资料的模型只读手册答题。有的题问过时的信息，有的题手册里根本没写。答错了就改手册。
5. **更新时只动有变化的地方。** 比如每月一次：逐个检查已收的项目有没有新进展，再对照你的要求和习惯有没有变。你手动改过的内容会保留，最后给你一份简短的改动清单。你说一声它才跑，也可以设成定时任务。

## 安装

### Claude Code

```text
/plugin marketplace add dukexu619/go-bag
/plugin install go-bag@go-bag
```

### Claude 应用

把 `skills/go-bag` 文件夹压缩成 zip，在管理 skill 的地方上传。能不能上传取决于你的套餐和组织设置。

### 其他助手

运行 `npx skills add dukexu619/go-bag`，它会问你装给哪个助手。也可以直接把 `skills/go-bag` 复制到助手的 skill 文件夹。在别的助手里，它能打包的是那个助手读得到的内容：它的记忆、你的对话和文件。下面的导出包读取脚本目前只认 Claude 的导出包。

### 已经用不了 Claude

只要还能登录，先导出数据，再运行：

```bash
python skills/go-bag/scripts/read_export.py export.zip --out work/
```

把 `work/` 和 `skills/go-bag/` 交给任何能读文件、能运行 Python 的助手，让它照着 `SKILL.md` 做。做完请删掉 `work/`，它和导出包一样私密。

## 证据和局限

- 在一个真实账号上完整跑过一遍：从 43 个项目里挑了 19 个。一个小模型只读手册，12 道题全部答对，包括陷阱题。但它的上下文里带着这位用户的记忆摘要，所以只算预演，不算盲测。
- 同一份手册在写成当天试着更新过一次，改了四张卡片和一条规矩。隔一个月再更新的情况还没试过。
- 还没有人让 GPT 或 Gemini 考过。
- `read_export.py` 按公开描述的格式编写，只在虚构的导出包上跑过。你的导出包如果长得不一样，请看 [CONTRIBUTING](CONTRIBUTING.md)。
- 密钥扫描只认识常见的密钥、密码和卡号。分享之前请自己读一遍。

## 参考

- [SKILL.md](skills/go-bag/SKILL.md)，以及[格式](skills/go-bag/references/format.md)、[资料来源](skills/go-bag/references/sources.md)、[八种情况](skills/go-bag/references/patterns.md)、[更新](skills/go-bag/references/updating.md)
- 脚本：Python 3.9 以上，不用装别的，不联网
  - [`read_export.py`](skills/go-bag/scripts/read_export.py)：把官方导出包转成可读的 Markdown
  - [`check_book.py`](skills/go-bag/scripts/check_book.py)：检查漏标来源、过期项目、已过的截止日期、会过期的时间词和密钥
  - [`bundle.py`](skills/go-bag/scripts/bundle.py)：把手册合成一个文件
- [虚构的导出包](examples/made-up-export/README.md)，以及[里面埋的陷阱](tests/cases.md)
- [设计说明](docs/DESIGN.zh-CN.md)
- [更新记录](CHANGELOG.md)

## 手册请放在私密的地方

这个仓库是工具。你的手册里有你的生活和没发表的工作，请放在私有仓库或本地文件夹，不要放进这个仓库的 fork。

## 致谢

结构和写法从这些仓库学到很多：[humanizer](https://github.com/blader/humanizer)、[nature-skills](https://github.com/Yuan1z0825/nature-skills)、[mattpocock/skills](https://github.com/mattpocock/skills)、[superpowers](https://github.com/obra/superpowers)、[anthropics/skills](https://github.com/anthropics/skills)。

[MIT](LICENSE)。与 Anthropic、OpenAI、Google 无关。
