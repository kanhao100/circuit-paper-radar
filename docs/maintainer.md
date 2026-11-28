# 维护说明

> 给维护者和 AI 助手看的内部文档：数据怎么来、规则怎么改、打标签的约定、文件说明。面向访客的介绍见仓库根目录的 [README](../README.md)。

每周自动收集电路、体系结构与 EDA 方向的论文，用关键词规则分类，生成一个可浏览的网页。

期刊和会议按同一套方向分组（`config/venues.yaml` 的 `group`），网页上每组一行。本站给每本期刊、每个会议定了 SS、S、A+、A、B 五级评级，另有本站不收录的刊物作参照（TIM 在 B，C、D 两级如 IEEE IoT Journal、IEEE Access、MDPI）；写在 `config/ratings.yaml`，每项有一句理由，显示在概览页，可随时调整。网站上同一方向组里的期刊、会议也按这个文件的先后顺序排（先期刊后会议）。

| 方向 | 期刊（17 本） | 会议（21 个，来自 dblp，缺的届次从 Crossref 补，2018 年起） |
|---|---|---|
| 固态电路 | JSSC、SSC-L、OJ-SSCS | ISSCC、VLSI、CICC、ESSCIRC、A-SSCC |
| 电路与系统 | TCAS-I、TCAS-II、TBioCAS、TCASAI、TVLSI、JETCAS | ISCAS、BioCAS、AICAS |
| EDA | TCAD | DAC、ICCAD、DATE、ASP-DAC |
| 体系结构 | TC、TACO、CAL、IEEE Micro、TECS | ISCA、MICRO、HPCA、ASPLOS |
| FPGA 与可重构 | TRETS | FPGA、FCCM、FPL、FPT |
| 新兴计算与神经形态 | JETC | ICONS |

- **会议的来源：**
  - 从 dblp 全库文件导入：`python -m radar.dblp D:/Download/dblp.xml.gz`。已在存档里的论文会跳过，所以换新的全库文件再跑一次，只会补进新增的论文。推送后，GitHub Actions 会给从没试过的论文补摘要和日期。
  - 2026-11-26 修正：dblp 文件里常把上一条的结尾和下一条的开头写在同一行，旧代码因此漏掉了约一半论文。重新导入后，各会议各年的篇数和 dblp 一致（主题报告、教程、ISSCC 分会场导读和论坛等非论文条目除外）。
  - dblp 没有收录的届次，从 Crossref 按论文集的准确名称补：`python -m radar.procs`，和 dblp 导入一样在本地手动运行。要补的届次列在 `config/proceedings.yaml`；找某一届在 Crossref 里的名称用 `python -m radar.procs --find VLSI 2027`，先看会补多少用 `--dry-run`。封面、目录、委员会、主题报告、教程等非论文条目照样过滤。
  - 2026-11-27 补了 1,734 篇：VLSI 2025–2026（技术与电路整届）、ESSERC 2024–2026（ESSCIRC 和 ESSDERC 合并后的会，整届收，含器件论文）、A-SSCC 2022 和 2025、BioCAS 2025、AICAS 2026、FPL 2026、ICONS 2018。
  - dblp 和 Crossref 都没有的：ESSCIRC 2020、BioCAS 2020。2026 年的 A-SSCC、BioCAS、ICCAD、MICRO 还没出论文集。

2026-11-26 起只做电路方向。生物医学工程、神经形态与 AI、器件类 12 本期刊（JBHI、TBME、TNSRE、JNE、Nature BME、Frontiers in Neuroscience、TNNLS、Nature MI、NCE、Nature Electronics、Proc. IEEE、JXCDC）连同已抓的 39,564 篇，已移到本仓库外的 `期刊追踪\待安排_生医神经器件期刊`，等以后另建网站。从 `config/venues.yaml` 删掉的期刊，下次运行时会自动从存档里清掉。

## 综合期刊（关键词筛入）
Nature Communications、Science Advances、Nature、Science、Nature Electronics、Nature Machine Intelligence、Nature Biomedical Engineering、Nature Sensors 这 8 本不整本收录，只收和电路、体系结构、SNN/神经形态相关的论文（2018 年起，2026-11-26 首次导入 1,760 篇）。

- **怎么筛：** `config/general.yaml` 里按方向分了 6 组关键词（SNN 与神经形态、存内计算与忆阻器件、芯片处理器与体系结构、光计算、模拟射频与读出接口、生物电子与神经接口）。每组在 OpenAlex 那边按"期刊 + 关键词"检索标题和摘要，只返回命中的论文，不下载整本刊。
- **本地再核对一遍：** 标题命中、摘要里有 2 个以上的词，或者 Nature 子刊摘要不可见但 OpenAlex 命中（标题要有硬件、计算类的词），才收。摘要里只有 1 个词的不收，除非标题里有明确的计算硬件词。CMOS、integrated circuit 只认标题；生物电子组要同时出现电路、芯片、无线、读出等系统层面的词。
- **网站上：** 单独一组"综合期刊（关键词筛入）"，每篇标出命中的关键词组；概览图里用灰色。
- **摘要：** Nature、Nature Electronics、Nature MI、Nature BME、Nature Sensors 是 Springer Nature 的订阅刊，出版社不让 OpenAlex 对外给摘要（Crossref、Semantic Scholar 也没有；出版社自己的 API 只许个人使用，不能放到公开网站）。这些论文在网站上标为"出版社未开放摘要"，附出版社链接，标签只按标题判断（`config/general.yaml` 的 `abstract_closed`）。后台仍会每周悄悄再试。
- **每周更新：** 每周查最近 30 天（OpenAlex 收录会晚几天），每周约 16 次检索，不到 0.02 美元。
- **改规则：**
  1. 改 `config/general.yaml`。
  2. 先试跑看清单：`python -m radar.general --dry-run 输出目录`；只改了本地判断的话，用 `--recheck 输出目录`，不用再发请求。
  3. 再导入：`python -m radar.general --import --from 2018-01-01 --prune`。`--prune` 会去掉按新规则不再收录的论文。
- **OpenAlex 密钥：** OpenAlex 从 2026 年起按次计费。不带密钥时，同一个出口 IP 每天共用 0.10 美元，结果只能翻页码，不能用游标翻页。免费密钥每天 1 美元，在 https://openalex.org/settings/api-key 申请。本机用环境变量 `OPENALEX_API_KEY`；GitHub Actions 用同名的 Secret（Settings → Secrets and variables → Actions）。

## 怎么运行
- **自动：** GitHub Actions 每周日 22:00 UTC 运行（`.github/workflows/update.yml`），抓新论文、补摘要、重新生成网站，并把结果提交回仓库。
- **手动：** 在仓库的 Actions 页面选 `weekly-update` → Run workflow。`all` 是抓取加生成，`build` 是只按当前规则重新生成，`history` 是执行 `config/backfill.yaml` 里还没做完的历史回填。
- **打标签的几条约定（2026-11-27 抽检后定下）：**
  - 先查全，再求准：宁可多标，不要漏标。一篇论文可以属于多个领域，"AI 加速器"和"AI 算法/应用"也可以同时出现。
  - "AI 加速器"：为跑神经网络做的硬件（加速器、NPU、存算宏、忆阻器/光子神经网络、FPGA 实现、SNN/神经形态硬件），也包括自己不做硬件、研究 AI 硬件平台的系统工作（在加速器、NPU、GPU、PIM 上的调度、编译、映射、仿真、负载分析、推理服务）。判据（任一）：标题里有 AI 词和硬件词或"加速/acceleration"；摘要明确说是 AI 加速器；摘要里有具体的模型词 + 标题是计算引擎或神经网络器件 + 有硬件设计证据（流片、FPGA、存算，或体系结构仿真里的 accelerator、hardware、面积等说法）；标题点名神经网络 + 有实现；SNN/神经形态 + 有硬件实现；AI 词 + 系统工作用词 + AI 硬件平台用词（量化、剪枝等模型侧的标题除外）。用 AI 做布局、布线、设计优化的算设计自动化，不算 AI 硬件。
  - "AI 算法/应用"：用了 AI，但论文本身没有设计硬件（只在 GPU、MCU 上部署算这一类）。有流片、FPGA、存算、混合信号等证据的不算；标题已经是 ADC、放大器、射频这类电路领域的（AI 只是工具或评测对象）也不算；标题是用 AI 做 EDA（布局、布线、尺寸优化、时序预测等）的例外，仍算。这里按标题判断是不是 EDA，不用刊会先验：TCAD、ICCAD 里做 AI 硬件的论文不会因为刊会豁免。
  - 混沌、同步、时滞稳定性里的"神经网络"是动力系统，不算 AI。
  - 领域标签除了看标题，也看摘要里的明确说法（如 successive-approximation ADC、phase-locked loop、buck converter），各领域的说法列在 `rules.yaml` 里。
  - 刊会先验（`venues.yaml` 的标志）：`eda`（TCAD、ICCAD）的论文直接算"EDA/设计自动化"；`arch`（ISCA、MICRO、HPCA、ASPLOS、TC、TACO、CAL、IEEE Micro、TECS）直接算"体系结构/系统"；`fpga`（FPL、FCCM、FPGA、TRETS）直接算"FPGA/可重构计算"。数据转换器论文同时算"模拟电路"。
  - "器件/工艺"：器件和工艺本身的研究（晶体管、GAA、nanosheet、CFET、BEOL、阈值开关器件），以及 3D 集成、TSV、晶圆级和异构集成；摘要里只说"用 14-nm FinFET 工艺实现"不算。
  - "ASIC/流片"要有工艺节点（如 65-nm CMOS、0.18-μm BCD）、流片、测试芯片或实测；摘要里光说 IC、CMOS 不算。JSSC、ISSCC 只收有实测的芯片（venues.yaml 的 `silicon` 标志），这两处的论文直接算"ASIC/流片"和"流片实测"，综述和 ISSCC 大会报告除外。
  - 后量子密码不算"量子计算"。
  - 抽检办法：`audit/` 里有三份样本，都由独立的标注者只看标题和摘要盲标（见 `audit/README.md`）。改规则前后都跑 `python audit/score.py 旧规则 新规则`（AI 两个领域）和 `python audit/score.py --areas 旧规则 新规则`（随机 120 篇，所有领域）。
- **改规则：** 修改 `config/rules.yaml` 并推送后，会自动只重新生成网站，不抓取。只有受影响的部分会重新分类（见下面"只重新分类有变化的论文"）。
- **本地预览：** 运行 `python -m radar.run build` 生成 `site/data/`。第一次要从头分类，4.1 万篇约 6 分钟；之后只重算变化的部分，整个生成通常 2–3 秒。

## 数据从哪来
- **新论文：** Crossref，按 ISSN 和 DOI 登记日期查询，包括 Early Access。每次抓取窗口往前重叠 14 天，按 DOI 去重。
- **摘要：** Crossref 有就直接用（ACM、IOP 等出版社的论文）。没有的去 OpenAlex 按 DOI 批量查；OpenAlex 也没有的，再去 Semantic Scholar 批量查（一次 500 个 DOI，不需要 key）。
  - 首次见到后 8 周内，每次运行都重试。
  - 之后每月重试一次。
  - 满一年仍没有就放弃，只按标题打标签。
- **卷期页码：** 用 Crossref 的更新时间筛选，原地更新（Early Access 论文后来编进期号时）。
- **可选：** 在仓库 Settings → Secrets 里加 `OPENALEX_API_KEY`，没有也能跑。

## 文件
| 路径 | 内容 |
|---|---|
| `config/venues.yaml` | 追踪的期刊（ISSN）和会议（dblp 键名） |
| `config/proceedings.yaml` | dblp 没收录、从 Crossref 补的会议届次（论文集名称） |
| `config/backfill.yaml` | 历史回填请求（推送后由 Actions 执行，每个只做一次） |
| `config/rules.yaml` | 分类规则（领域、信号、任务、硬件、方法、学习方式、类型、验证、方向档） |
| `audit/` | 打标签的抽检：三份盲标样本（`labels_*.jsonl`，见 `audit/README.md`）和打分脚本 `audit/score.py`，改规则前后都跑一遍 |
| `config/settings.yaml` | 回填起点、重试节奏、请求间隔等 |
| `data/papers/YYYY/YYYY-MM.jsonl` | 论文存档，按上线月份分文件，一行一篇，以 DOI 为键 |
| `data/runs/YYYY-MM-DD.json` | 每次运行的记录：新增、补到摘要、换档、出错 |
| `data/changelog.jsonl` | 更新日志，概览页"更新日志"读它：每次抓取、回填、导入（dblp、Crossref 补会议、综合期刊）、补摘要追加一行（时间、类型、新论文、补到摘要、仍缺摘要、各刊会数字、错误）。只追加，git 按行合并（`.gitattributes` 的 `merge=union`）。日志上线前的记录由 `python -m radar.changelog --seed` 按 git 提交历史补出，标"重建" |
| `data/state.json` | 每本期刊上次成功抓取的日期 |
| `config/ratings.yaml` | 娱乐评级（仅供娱乐，读者可在概览页自己调整）：每本期刊、每个会议的级别（SS、S、A+、A、B，参照用的不收录刊物到 C、D）和一句理由（中英文），概览页显示 |
| `config/en.yaml` | 网站英文版的名称：标签、领域、方向档、主题组、期刊说明 |
| `site/` | 网站页面。`site/data/` 每次运行时生成，不进仓库；本地预览前先运行 `python -m radar.run build` |
| `site/robots.txt`、`site/sitemap.xml` | 允许搜索引擎抓取和收录；sitemap 每次生成网站时自动写出（不进仓库），列出三个页面 |
| `site/data/index/YYYY.json` | 按上线年份拆开的论文列表（不含摘要）。列表页默认只载入最近 12 个月，其他年份点了才载入 |
| `site/data/detail/YYYY-MM.json` | 摘要、全部作者、卷期页码，按月拆开，展开摘要或导出时才载入 |
| `.cache/classify.json` | 分类缓存，不进仓库（GitHub Actions 用 actions/cache 保存）。删掉也没关系，下次从头分类 |
| `data/logs/last-run.log` | 最近一次运行的完整输出 |

标签不存进存档，生成网站时按规则算。方向档只在网站上用，不要导入成 Zotero 的 `tier:` 标签。

## 只重新分类有变化的论文
分类分两步：先逐个标签用正则匹配标题和摘要（慢），再按 `any_of_tags`、`requires`、`excludes` 组合，并定方向档（快）。缓存记下每篇论文每一步的结果和对应的"指纹"，生成网站时按下表决定重算什么：

| 改了什么 | 重算什么 |
|---|---|
| `radar/classify.py`（文本规范化、打分代码） | 全部论文从头分类 |
| 某篇论文的标题、摘要或期刊（例如补到了摘要） | 这篇从头分类 |
| 某个标签的匹配词（`ci`/`cs`、`unless`/`only_if`、`title_only`），或新增标签 | 只把这个标签在所有论文上重新匹配一遍，其他标签沿用缓存 |
| `scoring` 打分参数 | 所有标签重新匹配 |
| 标签组合关系、标签顺序、删掉标签、方向档规则、期刊的 flags | 所有论文重做组合和定档（不跑正则，很快） |
| 标签名称、说明、网页代码 | 不重算，名称在生成时现查 |

每次生成会打印重算了什么，以及哪些论文的分类变了（完整清单在 `.cache/last-changes.json`，换档的前 15 篇直接打印出来）。改规则时可以据此检查效果。
`python -m radar.run build --verify` 会再从头完整分类一遍，逐篇对比缓存结果，有任何不同就报错。2026-11-26 在 2,000 篇抽样上测过：改匹配词、改组合、调方向档顺序、改打分阈值、删增标签、改期刊 flags、改论文摘要，增量结果都和从头分类完全一致。

## 网站（GitHub Pages，公开）
- 地址：https://kanhao100.github.io/circuit-paper-radar/
- 每次运行完由 workflow 自己发布（`deploy` 这一步）。
- 第一次需要在仓库 Settings → Pages → Build and deployment → Source 里选 **GitHub Actions**。免费账号要求仓库是公开的。
- 网页带 `noindex`，搜索引擎不收录，但知道地址的人都能打开。
- 中英文切换：页面右上角的 EN / 中文 按钮，就地换文字、用已载入的数据重画，不重新载入页面和数据（6 万篇全载入时约 30 毫秒）；选择记在浏览器里；地址里加 `?lang=en` 或 `?lang=zh` 可以直接指定。没选过的，浏览器是中文就显示中文，否则显示英文。
  - 界面文字在 `site/i18n.js`（以中文原文为键）。标签、领域、方向档、主题组、期刊说明的英文在 `config/en.yaml`，生成时写进 `meta.json`。新加的名称没有英文时，英文版照样显示中文，生成时会列出缺哪些。
  - 导出 RIS 时，标签名称跟随当前语言。
- 搜索框支持检索式（`site/query.js`）：Web of Science 字段 `TS= TI= AB= AU= SO= PY= DO=`，Scopus 写法 `TITLE-ABS-KEY() TITLE() ABS() AUTHOR() SRCTITLE() PUBYEAR >`，本站的 `TAG= AREA= TIER=`，`AND OR NOT`、括号、引号词组、通配符 `* ? $`、`NEAR/n`。不写符号时仍是简单搜索。写法和匹配规则见帮助页 `help.html`。
- "同时搜摘要"：平时只搜标题、作者、标签（中文名）和期刊；勾上后才下载所选年份每月的摘要文件一起搜（一年约 2–4 MB），检索式用到 `TS=`/`AB=` 时自动勾上，超过 40 个月先确认。
- RSS 订阅（`radar/feeds.py`，配置 `config/feeds.yaml`）：生成网站时写到 `site/feeds/`（不进仓库），每个订阅中英文各一个文件，每次覆盖，只保留最近 4 周进入订阅的条目，文件数和大小都不会增长。
  - 论文补到摘要那天进订阅；两周还没摘要就带"摘要待补"推出去；出版社不开放摘要的直接推。只收上线 60 天内的论文，回填的旧论文不进。
  - 会议每届一条"已收录 N 篇"（只发今年和去年的届次），链接到网站上这一届的列表。
  - 条目带 `dc:creator`、`prism:doi`、`prism:publicationName` 等字段，Zotero 的订阅能直接存成完整题录。
  - 订阅列表：全部、重点关注（JSSC、ISSCC）、6 个方向组、综合期刊，和 4 个领域（SNN、存算一体、AI 加速、生物医学）。增删订阅改 `config/feeds.yaml`；网站地址变了改其中的 `site_url`。
  - 帮助页的"订阅（RSS）"一节列出全部订阅和地址（读 `site/feeds/index.json`）；网页头部带自动发现链接。
- 帮助页 `help.html`（中英文）；给 AI 智能体的说明 `llms.txt`：数据文件、字段、网址参数、检索式。网站没有服务器端 API，智能体直接读 JSON 文件。
- 列表页："只看有摘要"和"隐藏已导出"在搜索框旁边。"已导出"标记只存在这个浏览器里：点论文上的"已导出 ×"取消单篇，点"清除已导出标记"全部清掉。
- 运行日志在 `data/logs/last-run.log`。运行失败时也会提交日志，方便排查。
