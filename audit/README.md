# 打标签抽检

三份样本，标注者都只看期刊名、标题、摘要（`blind_*.md`），看不到我们的标签。

## AI 两个领域
- `ai_sample_index.json`：120 篇调规则用的样本（DOI、所在组）。分四组各 30 篇：旧规则判为"AI 算法"且有硬件标签的、判为"AI 算法"没有硬件标签的、判为"AI 加速器"的、其余论文。"其余"一组不是完全随机的（抽样时 AI 组优先）。
- `blind_a.md`、`blind_b.md` → `labels_a.jsonl`、`labels_b.jsonl`：两个独立标注者（各标一半）：AI 是方法还是动机、是否设计硬件、硬件是否为跑 AI 而做、论文主题属于哪些领域。
- `blind_d.md` → `labels_d.jsonl`：2026-11-27 用户定下"研究 AI 硬件平台、自己不做硬件的工作算 AI 加速器"后，对 70 篇用了 AI、没有自己硬件的论文重新判定（`cls`: aihw / aisw / neither），打分时覆盖前两份的结论。
- `holdout_index.json`、`blind_c.md` → `labels_c.jsonl`：另抽的 80 篇（50 篇摘要里有 AI 词、30 篇完全随机），第三个标注者盲标，调规则时没用过：`python audit/score.py --holdout 规则.yaml`。2026-11-27 有一轮修改参考过它的漏判（SNN 硬件、autoregressive 等词），之后再用就不算完全独立了。
- 打分口径：`python audit/score.py 旧规则.yaml 新规则.yaml`。按 AI 加速器和 AI 算法互斥来算，所以两者重叠的论文会算一次 AI 算法的误判；现在允许重叠，AI 算法的准确率看起来会偏低。

## 所有领域
- `area_sample_index.json`：完全随机的 120 篇（n = 301–420）。
- `blind_e.md`、`blind_f.md` → `labels_e.jsonl`、`labels_f.jsonl`：两个独立标注者各标 60 篇，给出论文属于哪些领域（可以多个）和主领域。
- `python audit/score.py --areas 旧规则.yaml 新规则.yaml`：各领域和全部领域合计的准确率、召回率，以及没有任何领域的论文数。每个领域只有几篇到十几篇，单个领域的数字波动很大，主要看合计。

## 对照
- `rules_orig.yaml`：2026-11-27 抽检前的规则。
