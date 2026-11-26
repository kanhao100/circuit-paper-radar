# circuit-paper-radar

每周自动收集 29 本电路、神经形态、生物医学电路、体系结构期刊的新论文，用关键词规则分类，生成一个可浏览的网页。

## 怎么运行
- **自动：** GitHub Actions 每周日 22:00 UTC 运行（`.github/workflows/update.yml`），抓新论文、补摘要、重新生成网站，并把结果提交回仓库。
- **手动：** 在仓库的 Actions 页面选 `weekly-update` → Run workflow。`all` 是抓取加生成，`build` 是只按当前规则重新生成。
- **改规则：** 修改 `config/rules.yaml` 并推送后，会自动只重新生成网站，不抓取。整个存档都会按新规则重新分类。

## 数据从哪来
- **新论文：** Crossref，按 ISSN 和 DOI 登记日期查询，包括 Early Access。每次抓取窗口往前重叠 14 天，按 DOI 去重。
- **摘要：** Crossref 有就直接用（ACM、IOP 等出版社的论文）。没有的去 OpenAlex 按 DOI 批量查。
  - 首次见到后 8 周内，每次运行都重试。
  - 之后每月重试一次。
  - 满一年仍没有就放弃，只按标题打标签。
- **卷期页码：** 用 Crossref 的更新时间筛选，原地更新（Early Access 论文后来编进期号时）。
- **可选：** 在仓库 Settings → Secrets 里加 `OPENALEX_API_KEY`，没有也能跑。

## 文件
| 路径 | 内容 |
|---|---|
| `config/venues.yaml` | 追踪的期刊和 ISSN |
| `config/rules.yaml` | 分类规则（领域、信号、任务、硬件、方法、学习方式、类型、验证、方向档） |
| `config/settings.yaml` | 回填起点、重试节奏、请求间隔等 |
| `data/papers/YYYY/YYYY-MM.jsonl` | 论文存档，按上线月份分文件，一行一篇，以 DOI 为键 |
| `data/runs/YYYY-MM-DD.json` | 每次运行的记录：新增、补到摘要、换档、出错 |
| `data/state.json` | 每本期刊上次成功抓取的日期 |
| `site/` | 网站页面。`site/data/` 每次运行时生成，不进仓库；本地预览前先运行 `python -m radar.run build` |
| `data/logs/last-run.log` | 最近一次运行的完整输出 |

标签不存进存档，每次生成网站时按规则现算。方向档只在网站上用，不要导入成 Zotero 的 `tier:` 标签。

## 网站（GitHub Pages，公开）
- 地址：https://kanhao100.github.io/circuit-paper-radar/
- 每次运行完由 workflow 自己发布（`deploy` 这一步）。
- 第一次需要在仓库 Settings → Pages → Build and deployment → Source 里选 **GitHub Actions**。免费账号要求仓库是公开的。
- 网页带 `noindex`，搜索引擎不收录，但知道地址的人都能打开。
- 运行日志在 `data/logs/last-run.log`。运行失败时也会提交日志，方便排查。
