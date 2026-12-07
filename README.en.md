# Wenyuan (文远)

[中文](README.md) | English

> "Words without literary grace travel not far." — Zuo Zhuan, 25th year of Duke Xiang

**GEO (Generative Engine Optimization) audit and optimization operators**: distilling the methodology of "getting your content cited by AI" into a single-file, zero-dependency, executable operator. Content without substance and evidence does not travel far; AI engines likewise cite only the most extractable, evidence-dense passages.

## What It Does

Four tools, one GEO workflow:

| Tool | Function |
|---|---|
| `geo_audit` | Four-pillar weighted scoring (evidence density 35% / structure & position 25% / authority signals 25% / AI accessibility 15%) + one-vote veto (hard failures such as fabricated citations cap the score at 60) + the PAWC proxy metric |
| `geo_suggest` | Returns six rewrite patterns by priority: answer-first, add real statistics, add real quotes, add citations, fluency polish, structured markup |
| `crawl_check` | Parses robots.txt and reports accessibility for AI search crawlers (ChatGPT/Claude/Perplexity/Bing/Google) and blocking status for training crawlers (read-only; sends no requests) |
| `baseline_record` / `baseline_summary` | Records and aggregates AI-engine citation baselines: mention rate, recommendation rate, citation rate (unknowns excluded from the denominator) |

## Quick Start

### Run Directly

```bash
python3 wenyuan.py audit article.txt
```

### As an MCP Server (JSON-RPC 2.0 over stdio, zero dependencies)

```bash
python3 wenyuan.py serve
```

Clients handshake over the standard MCP protocol (`initialize` → `tools/list` → `tools/call`) to invoke the five tools.

### As a Library

```python
import wenyuan
r = wenyuan.audit(text)          # audit score
s = wenyuan.suggest(text)        # rewrite suggestions
c = wenyuan.crawl_check(robots)  # crawler accessibility
wenyuan.baseline_record("问题", "chatgpt", mentioned=True, cited_url="https://...")
wenyuan.baseline_summary()       # aggregate citation rates
```

## Methodology Origins (Conceptual Acknowledgment)

This project's **methodology framework** is organized from the upstream [nowork-studio/notfair-plugin](https://github.com/nowork-studio/notfair-plugin) (MIT) GEO workflow documentation, and the academic sources it cites:

- **Princeton/GA Tech GEO** (KDD 2024, arXiv:2311.09735) — the PAWC metric and empirical visibility gains of nine techniques
- **AutoGEO** (CMU, ICLR 2026) — automated rewriting and utility-preservation rules
- **C-SEO Bench** (NeurIPS 2025) — scaled baselines

**Independently rewritten, no shared code lineage**: upstream is a collection of 46 Markdown skill workflows (no executable code); this project distills its scoring rules, rewrite patterns, and measurement procedures into ~500 lines of pure-standard-library Python operators, with all code independently implemented.

## Trade-offs Against Upstream

| | Upstream notfair-plugin | Wenyuan (文远) |
|---|---|---|
| Form | 46-skill plugin marketplace package + HTTP MCP server + CI | Single file, 20 KB, zero dependencies |
| Coverage | Full suite: SEO/GEO/ads/analytics/CRM | Does one thing only — GEO audit and optimization |
| Runtime cost | Resident service | On-demand direct invocation, ~11 MB peak memory, ~0.04 s |
| Audit execution | Executed by an agent following workflow documents | Computed directly by operators, with reproducible rules |

Upstream is broader with a fuller ecosystem; wenyuan takes only the GEO domain, in exchange for zero deployment cost and deterministic output. For full-platform advertising audits, use upstream.

## Honest Boundaries

- The score is a **readiness heuristic**, with no calibrated relationship to real citation probability;
- `crawl_check` works on the robots.txt text you pass in — no real network fetching;
- Per-engine playbooks (ChatGPT favors Wikipedia, Perplexity favors recency, Gemini favors community, etc.) are empirical rules that will age as engines evolve;
- Chinese support focuses on mixed Chinese-English text; sentence splitting for pure-Chinese punctuation is handled, but not all languages are covered.

## License

MIT. The methodology framework is credited to the upstream project and academic sources; the code is this project's independent implementation.

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">Huodou Cloud AIOS · Official Site</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">More Works · Portal</a>
</p>

<p align="center"><sub>Portal links auto-appended · Powered by YUANSHU</sub></p>
<!-- PORTAL:END -->
