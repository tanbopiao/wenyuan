# 文远 wenyuan

[中文](README.md) | English

> 言之无文，行而不远。——《左传·襄公二十五年》

> 保存网络锚点：[github.com/tanbopiao](https://github.com/tanbopiao)（网络枢纽）· [huodouai.com](https://huodouai.com)（维护者站点）· 对齐收编网络装修标准
**GEO（生成式引擎优化）审计与优化算子**：把「让内容被 AI 引用」的方法论提炼成单文件、零依赖的可执行算子。内容没有文采与实证，就传不远；AI 引擎引用内容，同样只引用最可提取、证据最密的那几句。

## 它做什么

四个工具，一条 GEO 工作流：

| 工具 | 功能 |
|---|---|
| `geo_audit` | 四支柱加权评分（证据密度 35% / 结构与位置 25% / 权威信号 25% / AI 可达性 15%）＋一票否决（编造引证等硬失败封顶 60 分）＋PAWC 代理指标 |
| `geo_suggest` | 按优先级返回六个重写模式：前置答案、补真实统计、补真实引语、补引证、流畅度优化、结构化标记 |
| `crawl_check` | 解析 robots.txt，报告 AI 搜索爬虫（ChatGPT/Claude/Perplexity/Bing/Google）可达性与训练爬虫封锁状态（只读，不发请求） |
| `baseline_record` / `baseline_summary` | 记录并汇总 AI 引擎引用基线：提及率、推荐率、引用率（unknown 不进分母） |

## 快速开始

### 直接跑

```bash
python3 wenyuan.py audit article.txt
```

### 作为 MCP 服务（JSON-RPC 2.0 over stdio，零依赖）

```bash
python3 wenyuan.py serve
```

客户端按标准 MCP 协议握手（`initialize` → `tools/list` → `tools/call`）即可调用五个工具。

### 作为库

```python
import wenyuan
r = wenyuan.audit(text)          # 审计评分
s = wenyuan.suggest(text)        # 重写建议
c = wenyuan.crawl_check(robots)  # 爬虫可达性
wenyuan.baseline_record("问题", "chatgpt", mentioned=True, cited_url="https://...")
wenyuan.baseline_summary()       # 汇总引用率
```

## 方法论来源（理念致谢）

本项目的**方法论框架**整理自上游 [nowork-studio/notfair-plugin](https://github.com/nowork-studio/notfair-plugin)（MIT）的 GEO 工作流文档，及其引用的学术来源：

- **Princeton/GA Tech GEO**（KDD 2024, arXiv:2311.09735）——PAWC 指标、九种技巧的可见性提升实证
- **AutoGEO**（CMU, ICLR 2026）——自动改写与效用保持规则
- **C-SEO Bench**（NeurIPS 2025）——规模化基线

**独立重写，无代码血缘**：上游是 46 个技能的 Markdown 工作流集合（无可执行代码）；本项目将其中的评分规则、重写模式与测量程序提炼为约 500 行纯标准库 Python 算子，全部代码为独立实现。

## 与上游的取舍

| | 上游 notfair-plugin | 文远 wenyuan |
|---|---|---|
| 形态 | 46 技能插件市场包 + HTTP MCP 服务 + CI | 单文件 20KB，零依赖 |
| 覆盖 | SEO/GEO/广告/分析/CRM 全家桶 | 只做 GEO 审计与优化这一件事 |
| 运行成本 | 常驻服务 | 按需直调，峰值内存 ~11MB，耗时 ~0.04s |
| 审计执行 | 由智能体按工作流文档执行 | 算子直接算，规则可复现 |

上游广度大、生态全；文远只取 GEO 一域，换来的是零部署成本与确定性输出。需要全平台广告审计请用上游。

## 如实边界

- 评分是**就绪度启发式**，与真实引用概率无校准关系；
- `crawl_check` 基于传入的 robots.txt 文本，不做真实网络抓取；
- 各引擎打法（ChatGPT 偏 Wikipedia、Perplexity 偏新近、Gemini 偏社区等）为经验规则，会随引擎演化过时；
- 中文支持以中英混排为主，纯中文标点场景的句子切分已处理，但未覆盖全部语言。

## 许可

MIT。方法论框架归功于上游项目与学术来源；代码为本项目独立实现。

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">火斗云智AIOS · 官网</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">魔搭 · ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">更多作品 · 门面导航</a>
</p>

<p align="center"><sub>Portal links auto-appended · 只增不覆盖 · Powered by 火斗云智AIOS</sub></p>
<!-- PORTAL:END -->


## Contact / 联系

- Email: [195162494@qq.com](mailto:195162494@qq.com)
- Website / 官网: [huodouai.com](https://www.huodouai.com)


## FAQ

**What is wenyuan?**
文远 wenyuan (wenyuan) — 四个工具，一条 GEO 工作流：. It is an original work of the tanbopiao preservation network, aligned with the network's curation standard and actively maintained.

**Who maintains this repository?**
The [tanbopiao preservation network](https://github.com/tanbopiao) — maintainer site: [huodouai.com](https://huodouai.com).

**Is this part of a larger network?**
Yes. It belongs to the [tanbopiao preservation network](https://github.com/tanbopiao), whose curation standard this repository follows; see [huodouai.com](https://huodouai.com) for the maintainer site.
