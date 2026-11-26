# circuit-paper-radar

每周自动收集 18 本电路 / 神经形态 / 生物医学电路期刊的新论文，用关键词规则分类，生成一个只给自己看的网页。

## 怎么运行
- **自动：** GitHub Actions 每周一北京时间 09:00 运行（`.github/workflows/update.yml`），抓新论文、补摘要、重新生成网站，并把结果提交回仓库。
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
| `site/` | 网站：`index.html` 加生成的 `data/` |

标签不存进存档，每次生成网站时按规则现算。方向档只在网站上用，不要导入成 Zotero 的 `tier:` 标签。

## 网站托管（Cloudflare Pages，只有自己能看）
1. Cloudflare 控制台 → Workers & Pages → Create → Pages → Connect to Git，选这个仓库。
2. 设置：Production branch `main`；Framework preset 选 None；Build command 留空；Build output directory 填 `site`。
3. 只让自己访问：先在 Pages 项目的 Settings 里开启 access policy（默认只保护预览部署）。再按 Cloudflare 文档 "Enable Access on your pages.dev domain" 的步骤，把 Access 应用的 Subdomain 里的 `*` 删掉，使正式域名也受保护。策略设为 Include → Emails → 自己的邮箱；登录方式加上 One-time PIN。
