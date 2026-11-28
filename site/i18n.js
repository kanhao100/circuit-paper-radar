/* Language switch shared by both pages. Chinese is the source text; EN maps it to English.
   Static page text is translated once at load (text nodes and placeholder/title/aria-label attributes);
   app.js and overview.js wrap their own strings in t(). Names that come from the config (tags, areas, tiers,
   topic groups, venue descriptions) are translated with nm() etc. from meta.en, built from config/en.yaml. */
"use strict";
let LANG = (() => {
  const p = new URLSearchParams(location.search).get("lang");
  try { localStorage.removeItem("cpr.lang"); } catch (e) { /* private mode */ }   // older versions remembered the choice for good
  if (p === "en" || p === "zh") { try { sessionStorage.setItem("cpr.lang", p); } catch (e) { /* private mode */ } return p; }
  let s = null; try { s = sessionStorage.getItem("cpr.lang"); } catch (e) { /* private mode */ }
  return s === "en" || s === "zh" ? s : /^zh/i.test(navigator.language || "") ? "zh" : "en";
})();
// 方向档 (tiers: the site owner's own research priorities) are hidden from the public. ?tiers=1 shows them in this
// browser from then on, ?tiers=0 hides them again. The class on <html> drives the CSS (.tier-only / .no-tiers).
const SHOW_TIERS = (() => {
  const p = new URLSearchParams(location.search).get("tiers");
  try {
    if (p === "1") localStorage.setItem("cpr.tiers", "1"); else if (p === "0") localStorage.removeItem("cpr.tiers");
    return localStorage.getItem("cpr.tiers") === "1";
  } catch (e) { return p === "1"; }
})();
document.documentElement.classList.toggle("tiers-on", SHOW_TIERS);
const EN_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const EN = {
  // page frame and static text
  "电路论文雷达": "Circuit Paper Radar",
  "电路论文雷达 · 概览": "Circuit Paper Radar · Overview",
  "电路论文雷达 Circuit Paper Radar · 每周更新的电路、体系结构、EDA、FPGA 论文": "Circuit Paper Radar 电路论文雷达 · Weekly circuits, architecture, EDA and FPGA papers",
  "概览 · 电路论文雷达 Circuit Paper Radar": "Overview · Circuit Paper Radar 电路论文雷达",
  "帮助 · 电路论文雷达 Circuit Paper Radar": "Help · Circuit Paper Radar 电路论文雷达",
  "电路论文雷达每周收集 JSSC、ISSCC、VLSI、CICC、ESSCIRC、TCAS-I、TCAS-II、TVLSI、TBioCAS、TCAD、DAC、ICCAD、DATE、ISCA、MICRO、HPCA、ASPLOS、FPGA、FCCM 等期刊和会议的新论文，可按刊会、年份、领域筛选和检索，导出到 Zotero。":
    "Circuit Paper Radar collects new papers each week from JSSC, ISSCC, VLSI, CICC, ESSCIRC, TCAS-I, TCAS-II, TVLSI, TBioCAS, TCAD, DAC, ICCAD, DATE, ISCA, MICRO, HPCA, ASPLOS, FPGA, FCCM and other journals and conferences; filter and search by venue, year and area, and export to Zotero.",
  "正在载入…": "Loading…",
  "日程预告": "Program preview",
  "从会议官网的日程/录用名单抓取，还没有 DOI；dblp 或出版社收录后自动换成正式条目": "Taken from the conference's own program or accepted-paper list; no DOI yet. Replaced by the published record once dblp or the publisher lists it",
  "会议日程里没有摘要；dblp/出版社收录后自动换成正式条目并补摘要": "The conference program has no abstract; the published record (with abstract) replaces this entry once dblp or the publisher lists it",
  "另有 {v} {y} 版本": "{v} {y} version",
  "同一工作的另一个版本（会议版和期刊扩展版，按标题和作者匹配）": "Another version of the same work (conference paper / journal extension, matched by title and authors)",
  "页面": "Pages",
  "论文列表": "Papers",
  "概览": "Overview",
  "最近一次更新": "Latest update",
  "筛选": "Filters",
  "期次": "Run",
  "摘要": "Abstract",
  "全部": "All",
  "有摘要": "Has abstract",
  "待补摘要": "Abstract pending",
  "已放弃": "Gave up",
  "出版社未开放": "Closed by publisher",
  "隐藏已导出": "Hide exported",
  "帮助": "Help",
  "订阅": "Subscribe",
  "RSS 订阅": "RSS feeds",
  "中文版": "Chinese",
  "复制地址": "Copy address",
  "已复制": "Copied",
  // footer: feedback link
  "反馈问题或建议": "Report a problem or suggest an idea",
  // nav: GitHub star link
  "在 GitHub 上给项目点个 Star": "Star the project on GitHub",
  // share
  "分享": "Share",
  "把这个网站分享出去": "Share this site",
  "分享电路论文雷达": "Share Circuit Paper Radar",
  "分享的网址": "Address to share",
  "复制链接": "Copy link",
  "系统分享…": "Share via…",
  "邮件": "Email",
  "电路论文雷达：每周更新的集成电路、体系结构、EDA、FPGA 论文目录，可检索、可导出到 Zotero": "Circuit Paper Radar: a weekly-updated catalogue of circuits, computer architecture, EDA and FPGA papers, searchable and exportable to Zotero",
  "微信、知乎、小红书等没有网页分享入口：复制链接后粘贴，或在手机上用系统分享。": "Some apps (WeChat, for example) have no web share link: copy the link and paste it, or use your phone's share sheet.",
  "版本": "Version",
  "数据更新于 {g}": "data updated {g}",
  // list page: natural-language search through an AI agent
  "✦ 交给 AI 搜索": "✦ Ask AI",
  "用自然语言描述需求，交给 AI 助手按本站数据检索": "Describe what you need in plain words and let an AI assistant search this site's data",
  "交给 AI 用自然语言搜索": "Search in plain words with an AI assistant",
  "把下面这段提示词交给能上网的 AI 助手（如 Claude、ChatGPT），它会按本站的使用说明 llms.txt 读数据、找论文。":
    "Give the prompt below to an AI assistant that can browse the web (Claude, ChatGPT, …); it follows this site's usage guide, llms.txt, to read the data and find papers.",
  "我的需求": "My request",
  "例如：近三年 ISSCC、JSSC 上的端侧 NPU 芯片，要有能效数据": "e.g. edge NPU chips at ISSCC and JSSC in the last three years, with energy-efficiency figures",
  "提示词": "Prompt",
  "复制提示词": "Copy prompt",
  "在 Claude 中打开": "Open in Claude",
  "在 ChatGPT 中打开": "Open in ChatGPT",
  "关闭": "Close",
  "了解详情": "Learn more",
  "（在这里写你的需求）": "(write your request here)",
  "复制这个地址：": "Copy this address:",
  "英文版": "English",
  "现有条数": "Items now",
  "订阅文件生成于 {d}。网站公开后，地址以 {u} 开头。": "Feeds generated {d}. Once the site is public, addresses start with {u}.",
  "订阅文件还没有生成（运行一次 python -m radar.run build）。": "No feeds generated yet (run python -m radar.run build).",
  "电路论文雷达 · 帮助": "Circuit Paper Radar · Help",
  "目录": "Contents",
  "同时搜摘要": "Also search abstracts",
  "平时只搜标题、作者、标签和期刊；勾上后再载入所选年份的摘要一起搜": "Normally only titles, authors, tags and venues are searched; tick to load the abstracts of the selected years and search them too",
  "检索式帮助": "Query help",
  "搜索标题、作者、标签、期刊，或写检索式：TS=(NPU AND transformer)": "Search titles, authors, tags, venues, or a query: TS=(NPU AND transformer)",
  "检索式有误：{e}。先不按搜索框筛选。": "Query error: {e}. The search box is ignored for now.",
  "检索式用到了摘要（TS=、AB= 等），已自动勾选\"同时搜摘要\"。": "The query uses abstracts (TS=, AB= …), so \"Also search abstracts\" was switched on.",
  "同时搜摘要要下载 {k} 个月的摘要文件（约 {mb} MB），可能要等一阵。继续吗？": "Searching abstracts needs {k} monthly abstract files (about {mb} MB), which may take a while. Continue?",
  "正在载入摘要 {i}/{n}…": "Loading abstracts {i}/{n}…",
  "没有载入摘要：TS= 只搜了标题，AB= 搜不到结果。要搜摘要请勾选\"同时搜摘要\"。": "Abstracts are not loaded: TS= searched titles only and AB= finds nothing. Tick \"Also search abstracts\" to include them.",
  "有 {n} 个月的摘要没有载入，结果可能不全；稍后再勾一次试试。": "{n} months of abstracts did not load, so results may be incomplete; try ticking again later.",
  "引号没有配对": "unmatched quote",
  "括号没有配对": "unmatched parenthesis",
  "年份写法不对，例如 PY=2020-2024": "bad year, e.g. PY=2020-2024",
  "NEAR 两边只能各是一个词": "NEAR needs a single word on each side",
  "检索式不完整，后面缺少检索词": "the query ends without a search term",
  "AND、OR、NOT、NEAR 前后都要有检索词": "AND, OR, NOT and NEAR need a search term on each side",
  "只看有摘要": "With abstract only",
  "搜索只在选中的年份里进行；要查全部请点\"全部年份\"。": "Search covers the selected years only; click \"All years\" to search everything.",
  "清除已导出标记（{n}）": "Clear exported marks ({n})",
  "清除这个浏览器里 {n} 篇论文的\"已导出\"标记？论文和收藏夹不受影响。": "Clear the \"exported\" mark on {n} papers in this browser? Papers and favorites are not affected.",
  "点一下取消这篇的\"已导出\"标记": "Click to remove the exported mark",
  "年份": "Year",
  "方向档": "Tier",
  "期刊/会议": "Venues",
  "只看期刊": "Journals only",
  "只看会议": "Conferences only",
  "记住我的期刊选择": "Remember my selection",
  "已记住 ✓": "Remembered ✓",
  "取消记住": "Forget saved selection",
  "记在这个浏览器里，下次打开自动勾上": "Kept in this browser and ticked again next time",
  "领域": "Area",
  "全部领域": "All areas",
  "可多选，满足其中任一领域即显示。领域说明见": "Pick several; a paper shows if it is in any of them. Areas are explained on the ",
  "概览页": "overview page",
  "。": ".",
  "收藏夹": "Favorites",
  "当前收藏夹": "Current favorites list",
  "只看这个收藏夹": "Only this list",
  "新建": "New",
  "重命名": "Rename",
  "删除": "Delete",
  "备份": "Back up",
  "恢复": "Restore",
  "搜索标题、标签、作者、期刊": "Search titles, tags, authors, venues",
  "搜索": "Search",
  "全选当前结果": "Select all results",
  "清空选择": "Clear selection",
  "加入当前收藏夹": "Add to favorites",
  "导出到 Zotero…": "Export to Zotero…",
  "导出到 Zotero": "Export to Zotero",
  "导出哪些论文": "Which papers",
  "已勾选的": "Selected:",
  "篇": "papers",
  "当前筛选结果": "Current results:",
  "收藏夹「": "Favorites list “",
  "」": "”: ",
  "写入内容": "Contents",
  "把方向档和领域写进笔记（不作为 tier: 标签）": "Write tier and areas into a note (not as tier: tags)",
  "把领域写进笔记": "Write the areas into a note",
  "电路论文雷达（规则自动判断）领域：{a}": "Circuit Paper Radar (rule-based) areas: {a}",
  "没有符合条件的论文。换个期刊、领域或搜索词试试。": "No papers match. Try another venue, area or search.",
  "分类和领域由关键词规则自动判断。改了规则以后，只重新计算受影响的部分。": "Tags and areas come from keyword rules. When the rules change, only the affected parts are recomputed.",
  "标签": "Tags",
  "来源标签": "Source tag",
  "导出后标记为\"已导出\"（只记在这台电脑的浏览器里）": "Mark as exported afterwards (kept in this browser only)",
  "下载 .ris 文件后：Zotero → 文件 → 导入… → 选这个文件。导入时勾选\"放入新分类\"，就会单独成为一个分类。":
    "After downloading the .ris file: Zotero → File → Import… → choose the file. Tick \"Place imported collections and items into new collection\" to keep them in their own collection.",
  "取消": "Cancel",
  "下载 RIS 文件": "Download RIS file",
  "新上线的论文": "New papers",
  "按年或按月统计": "By year or by month",
  "按年": "By year",
  "按月": "By month",
  "看": "Show",
  "按方向或单本期刊、会议查看": "By topic, or a single journal or conference",
  "期刊和会议（按方向分色）": "Journals and conferences (colored by topic)",
  "只看期刊（按方向分色）": "Journals only (colored by topic)",
  "只看会议（按方向分色）": "Conferences only (colored by topic)",
  "每年或每月新上线论文数的堆叠柱状图": "Stacked bar chart of new papers per year or month",
  "收录的期刊和会议": "Journals and conferences covered",
  "全部展开": "Expand all",
  "全部收起": "Collapse all",
  // venue ratings
  "娱乐评级": "Just-for-fun ratings",
  "仅供娱乐，请通过右边自行调整分级": "Just for fun: adjust the grades yourself with the button on the right",
  "未评级": "Not rated yet",
  "本站不收录": "Not on this site",
  "在论文里显示刊会评级": "Show venue ratings in the list",
  "排序方式": "Sort order",
  "最新上线": "Newest first",
  "最早上线": "Oldest first",
  "刊会评级优先": "Highest rated first",
  "刊会评级": "Venue rating",
  "相关度": "Relevance",
  "按期刊/会议": "By venue",
  "不限": "Any",
  "{g} 及以上": "{g} and up",
  "刊会评级 SS": "rated SS",
  "刊会评级 {g} 及以上": "rated {g} and up",
  "近 {n} 天": "Last {n} days",
  "数据更新前 {n} 天内上线的论文（{c} 起）": "Papers online in the {n} days before the data update (from {c})",
  "已按你的调整显示": "Showing your adjustments",
  "恢复默认评级": "Reset to the default ratings",
  "调整我的评级": "Adjust my ratings",
  "把刊会拖到别的级别；手机上先点刊会，再点目标级别。调整只存在这台电脑的浏览器里，论文列表里的评级标记也会跟着变。":
    "Drag a venue to another grade; on a phone, tap the venue, then the grade. Your adjustments stay in this browser, and the rating badges in the paper list follow them.",
  "你调整过（默认：{s}）": "Adjusted by you (default: {s})",
  "你的评级 {g}（默认：{s}）": "Your rating {g} (default: {s})",
  "刊会评级 {g}": "Venue rating {g}",
  "完成": "Done",
  // update log
  "更新日志": "Update log",
  "时间": "Time",
  "类型": "Type",
  "新论文": "New papers",
  "补到摘要": "Abstracts filled",
  "仍缺摘要": "Still without abstract",
  "错误": "Errors",
  "重建": "reconstructed",
  "按 git 提交 {c} 重建": "Rebuilt from git commit {c}",
  "移除 {n} 篇": "{n} removed",
  "新论文：": "New papers: ",
  "补到摘要：": "Abstracts filled: ",
  "说明：": "Note: ",
  "错误：": "Errors: ",
  "还没有更新记录。": "No updates logged yet.",
  "LOG_weekly": "Weekly fetch",
  "LOG_history": "History backfill",
  "LOG_push": "Abstracts after push",
  "LOG_dblp": "dblp import",
  "LOG_procs": "Crossref proceedings",
  "LOG_general": "General journals import",
  "LOG_abstracts": "Abstract fill",
  "LOG_programs": "Conference programs",
  "LOG_versions": "Paper versions",
  "LOG_manual": "Manual change",
  "简称": "Short",
  "全称与说明": "Full name",
  "出版社": "Publisher",
  "论文": "Papers",
  "每年分布": "Per year",
  "由关键词规则按\"SNN/神经形态、医疗、硬件\"三个方向自动判断，自上而下取第一条符合的。只用于网站上排序和筛选。":
    "Assigned by keyword rules along three directions (SNN/neuromorphic, medical, hardware), taking the first rule that matches from the top. Used only for sorting and filtering on this site.",
  "会议各届收录情况": "Conference editions",
  "带 * 的数字：dblp 没收录这一届，论文目录来自 Crossref。带\"预\"的数字：含从会议官网日程提前收录的论文，还没有 DOI。\"缺\"：dblp 和 Crossref 都没有这一届，或者这一年没开会。\"待收录\"：按惯例这一届应该已经开过，但还没有它的论文目录。\"未开\"：今年还没到开会的时候。数字可以点，进入论文列表只看这一届。":
    "Numbers with *: dblp lacks the edition and its papers come from Crossref. Numbers marked \"pre\" include papers taken early from the conference's own program, which have no DOI yet. \"Missing\": neither dblp nor Crossref has the edition, or there was no meeting that year. \"Due\": the edition should be over but its papers are not listed yet. \"Upcoming\": not held yet this year. Click a number to list that edition's papers.",
  "数据从哪来": "Where the data comes from",

  // list page (app.js)
  "载入中…": "Loading…",
  "正在载入 {ys} 年的论文…": "Loading papers from {ys}…",
  "论文数据没有载入（{e}），请刷新页面再试。": "Paper data failed to load ({e}). Please reload the page.",
  "最近 12 个月": "Last 12 months",
  "{c} 以后上线的论文": "Papers online since {c}",
  "{y} 年上线的论文；可多选": "Papers online in {y}; pick several",
  "全部年份": "All years",
  "载入全部年份，数据较大":"Loads every year (larger download)",
  "只看收藏夹时显示收藏夹里的全部论文，不分年份。": "The favorites view shows the whole list, across all years.",
  "期次和搜索只在选中的年份里进行；要查全部请点\"全部年份\"。": "Run and search apply to the selected years only; click \"All years\" to search everything.",
  "最近一次更新 {d}": "Latest update {d}",
  "（回填）": " (backfill)",
  "新增 <b>{n}</b> 篇": "<b>{n}</b> new",
  "补到摘要 <b>{n}</b> 篇": "<b>{n}</b> abstracts filled",
  "仍待补摘要 <b>{n}</b> 篇": "<b>{n}</b> abstracts pending",
  "补到摘要后换档 <b>{n}</b> 篇": "<b>{n}</b> changed tier after the abstract",
  "本次有 {n} 处抓取出错，下次运行会自动重试：": "{n} fetch errors this run; the next run retries them: ",
  "全部期次": "All runs",
  "{d}（新增 {n}{b}）": "{d} ({n} new{b})",
  "，首次回填": ", initial backfill",
  "全选": "Select all",
  "期刊": "Journals",
  "会议": "Conferences",
  "{n}（{p}）": "{n} ({p})",
  "全部 {n} 个": "All {n}",
  "只看期刊（{n} 本）": "Journals only ({n})",
  "只看会议（{n} 个）": "Conferences only ({n})",
  "、": ", ",
  "规则没有归到任何领域的论文": "Papers the rules put in no area",
  "未归入领域": "No area",
  "已导出": "Exported",
  "{l} 等 {n} 人": "{l} et al. ({n} authors)",
  "摘要待补（已试 {n} 次，之后每次更新会自动再试）": "Abstract pending (tried {n} times; every update tries again)",
  "一年内未取到摘要，标签只按标题判断": "No abstract after a year; tags use the title only",
  "出版社没有开放这篇的摘要，标签只按标题判断。": "The publisher does not release this abstract; tags use the title only. ",
  "到出版社页面看摘要": "Read it on the publisher's page",
  "选择这篇": "Select this paper",
  "从收藏夹「{c}」移除": "Remove from “{c}”",
  "加入收藏夹「{c}」": "Add to “{c}”",
  "上线 {d}": "Online {d}",
  "综合期刊里按关键词筛进来的论文，后面是命中的关键词组": "Admitted from a general journal by keywords; the matching keyword groups follow",
  "筛入：{k}": "Matched: {k}",
  "{n} 篇": "{n} papers",
  "没有符合条件的论文。换个期次、期刊、方向档、领域或搜索词试试。": "No papers match. Try another run, venue, tier, area or search term.",
  "再显示 {a} 篇（共 {n}）": "Show {a} more (of {n})",
  "已选 {n} 篇": "{n} selected",
  "电路论文雷达（规则自动判断）方向档：{t}；领域：{a}": "Circuit Paper Radar (rule-based) tier: {t}; areas: {a}",
  "无": "none",
  "信号": "Signal", "任务": "Task", "硬件": "Hardware", "方法": "Method", "学习": "Learning", "学习方式": "Learning",
  "类型": "Type", "验证": "Validation",
  "{l}（{p}:）": "{l} ({p}:)",
  "src: 电路论文雷达 {d}": "src: Circuit Paper Radar {d}",
  "论文数据没有载入（{e}），请检查网络后再试。": "Paper data failed to load ({e}). Check the network and try again.",
  "这个范围里没有论文。": "No papers in this scope.",
  "正在准备…": "Preparing…",
  "circuit-paper-radar_{d}_{n}篇.ris": "circuit-paper-radar_{d}_{n}papers.ris",
  "导出失败：详情文件没有载入（{e}）。请检查网络后再试。": "Export failed: detail files did not load ({e}). Check the network and try again.",
  "默认收藏夹": "Default",
  "新收藏夹的名字：": "Name of the new list:",
  "已经有同名的收藏夹了。": "A list with that name already exists.",
  "把「{c}」改名为：": "Rename “{c}” to:",
  "删除收藏夹「{n}」（{k} 篇）？论文本身不受影响。": "Delete the list “{n}” ({k} papers)? The papers themselves are not affected.",
  "circuit-paper-radar_收藏夹备份_{d}.json": "circuit-paper-radar_favorites_{d}.json",
  "已恢复（与现有收藏合并）。": "Restored (merged with your current favorites).",
  "这个文件不是收藏夹备份，没有恢复。": "This file is not a favorites backup; nothing was restored.",
  "这篇的摘要没有找到。": "Abstract not found.",
  "摘要没有载入（{e}），请再点一次。": "Abstract failed to load ({e}); click again.",
  "{nj} 本期刊": "{nj} journals",
  "、{nc} 个会议": ", {nc} conferences",
  " · 共 {n} 篇 · 数据更新于 {g}": " · {n} papers · data updated {g}",
  "数据没有载入（{e}）。第一次运行完成前这里是空的。": "Data failed to load ({e}). This page is empty until the first run finishes.",

  // overview page (overview.js)
  "TIER_S": "SNN/neuromorphic × medical × hardware, all three",
  "TIER_A": "SNN/neuromorphic × medical, no hardware implementation seen",
  "TIER_B": "SNN/neuromorphic × hardware or edge/low power, not medical",
  "TIER_C": "Medical × hardware or edge, not SNN",
  "TIER_E": "General AI hardware: AI accelerators, compute-in-memory, hyperdimensional computing",
  "TIER_D": "SNN/neuromorphic without hardware or medical (algorithms, theory)",
  "TIER_O": "None of the above",
  "{y} 年": "{y}",
  "共 <b>{n}</b> 篇": "<b>{n}</b> papers",
  "：": ": ",
  "{m} 年：{v} 篇": "{m}: {v} papers",
  " · {n} 篇论文 · {p}% 有摘要 · {a} 到 {b} · 数据更新于 {g}": " · {n} papers · {p}% with abstracts · {a} to {b} · data updated {g}",
  "单本期刊或会议": "Single journal or conference",
  "（会议）": " (conference)",
  "颜色按方向分，同一方向的期刊和会议同色；右边可以切换只看期刊或只看会议。期刊和会议论文都按上线日期统计（期刊的 Early Access 也算上线）。{y} 年只统计到 {last}（最近一次更新）。":
    "Colors follow topics; journals and conferences of a topic share a color. Switch to journals or conferences only on the right. Journal and conference papers alike count by online date (Early Access counts for journals). {y} counts up to {last} (the latest update).",
  "还有 {n} 篇会议论文暂时只有年份、没有具体日期：按年统计时计入当年，按月统计时不计入。":
    " {n} conference papers have only a year so far: they count in their year in the yearly view and are left out of the monthly view.",
  "{nj} 本期刊_": "{nj} journals",
  "{nc} 个会议_": "{nc} conferences",
  "{n} 篇_": "{n} papers",
  "　不整本收录，只收标题或摘要命中电路、体系结构、SNN/神经形态等关键词的论文":
    "  Not covered in full: only papers whose title or abstract matches circuit, architecture, SNN/neuromorphic and related keywords",
  "会议_kind": "Conference",
  "看近 12 个月": "Last 12 months",
  "点开看近 12 个月": "Opens the last 12 months",
  "领域按标题和摘要里的明确说法判断，部分刊会的论文直接归入对应领域（如 TCAD、ICCAD 归入 EDA），一篇论文可以属于多个领域。点领域名展开说明和例子。另有 {n} 篇没有归入任何领域，可以在论文列表的\"领域\"里选\"未归入领域\"查看。":
    "Areas are judged from titles and explicit phrases in abstracts; papers in some venues go straight into the matching area (TCAD and ICCAD into EDA, for example), and a paper can be in several. Click an area to open its description and examples. {n} papers are in no area; pick \"No area\" under Area in the paper list to see them.",
  "主要来自：": "Mostly from: ",
  "看这个领域近 12 个月的论文": "This area, last 12 months",
  "期刊：新论文来自 Crossref（按期刊 ISSN 和 DOI 登记日期查询，包括 Early Access），每周日 22:00 UTC 自动更新。":
    "Journals: new papers come from Crossref (queried by ISSN and DOI registration date, Early Access included), updated automatically every Sunday 22:00 UTC.",
  "综合期刊（Nature Communications 等 8 本）：每周在 OpenAlex 上按关键词检索最近 30 天，只收命中电路、体系结构、SNN/神经形态等方向的论文。":
    "General journals (Nature Communications and 7 others): each week OpenAlex is searched by keyword over the last 30 days, keeping only papers on circuits, architecture, SNN/neuromorphic and related topics.",
  "会议：论文目录来自 dblp，一年一届；dblp 没有收录的届次从 Crossref 补。":
    "Conferences: paper lists come from dblp, one edition a year; editions dblp lacks are filled from Crossref.",
  "摘要：出版社在 Crossref 里提供了就直接用；没有的去 OpenAlex 按 DOI 补拿。首次见到后 8 周内每次更新都重试，之后每月一次，满一年仍没有就只按标题打标签。Springer Nature 订阅刊的摘要出版社不开放，只按标题打标签。":
    "Abstracts: taken from Crossref when the publisher deposits them, otherwise fetched by DOI from OpenAlex. Retried at every update for 8 weeks after a paper first appears, then monthly; after a year without one, tags use the title only. Springer Nature subscription journals do not release abstracts, so those are tagged from titles only.",
  "分类、领域和方向档由关键词规则自动判断。改了规则以后，只重新计算受影响的部分。":
    "Tags, areas and tiers come from keyword rules. When the rules change, only the affected parts are recomputed.",
  "已运行 {n} 次，最近一次 {d}。": "{n} runs so far, latest {d}.",
  "预": "pre",
  "dblp 没收录这一届，论文目录来自 Crossref": "dblp lacks this edition; its papers come from Crossref",
  "按惯例 {mon}开会，现在应该开完了，但还没有这一届的论文目录": "Usually held in {mon}; it should be over, but its paper list is not out yet",
  "待收录": "Due",
  "dblp 和 Crossref 都没有这一届，或者这一年没开会": "Neither dblp nor Crossref has this edition, or there was no meeting that year",
  "缺": "Missing",
  "刚开完，dblp 一般会后 1–3 个月收录": "Just held; dblp usually lists it 1–3 months later",
  "刚开完": "Just held",
  "今年通常 {mon}开": "Usually held in {mon}",
  "未开": "Upcoming",
  "下一届 {y} 年 {mon}左右": "Next: around {mon} {y}",
  "{y} 届开完了，等 dblp 或 Crossref 收录后导入": "{y} edition held; import it once dblp or Crossref lists it",
  "{y} 届约 {mon}召开": "{y} edition around {mon}",
  "会议_col": "Conference",
  "通常": "Usual",
  "下一步": "Next",
  "说明": "Note",
  "数据没有载入（{e}）。": "Data failed to load ({e}).",
};

// t("中文 {x}", {x}) -> the English text in English mode; keys ending in _xxx disambiguate the same Chinese word
function t(s, v) {
  let r = LANG === "en" && EN[s] !== undefined ? EN[s] : s.replace(/_(?:kind|col)$|_$/, "");
  if (v) r = r.replace(/\{(\w+)\}/g, (_, k) => v[k] ?? "");
  return r;
}
// month number -> "6 月" or "Jun"
const mon = m => !m ? "?" : LANG === "en" ? EN_MON[m - 1] : `${m} 月`;
// names that come from the config (meta.en, from config/en.yaml)
let NAMES = { names: {}, area_desc: {}, venue_desc: {}, venue_note: {} };
function setNames(meta) { if (meta && meta.en) NAMES = meta.en; }
const nm = s => LANG === "en" ? (NAMES.names[s] || s) : s;
const nmEn = s => NAMES.names[s] || "";   // English name whatever the current language (for search)
const vdesc = v => LANG === "en" ? (NAMES.venue_desc[v.short] || v.desc) : v.desc;
const vnote = v => LANG === "en" ? (NAMES.venue_note[v.short] || v.note) : v.note;
const adesc = a => LANG === "en" ? (NAMES.area_desc[a.name] || a.desc) : a.desc;

// Static page text: remembered once (Chinese originals), then shown in the current language. Switching language
// rewrites only text: the pages re-render from the data already in memory, nothing is fetched again.
const STATIC = { texts: [], attrs: [], title: document.title, btn: null };
const LANG_LISTENERS = [];
const onLang = f => LANG_LISTENERS.push(f);
function applyStatic() {
  const en = LANG === "en";
  document.documentElement.lang = en ? "en" : "zh-CN";
  document.title = en ? t(STATIC.title) : STATIC.title;
  STATIC.texts.forEach(([n, orig, s]) => { n.nodeValue = en ? orig.replace(s, EN[s]) : orig; });
  STATIC.attrs.forEach(([el, a, s]) => el.setAttribute(a, en ? EN[s] : s));
  if (STATIC.btn) {
    STATIC.btn.textContent = en ? "中文" : "EN";
    STATIC.btn.title = en ? "切换到中文" : "Switch to English";
  }
}
function setLang(to) {
  if (to === LANG) return;
  LANG = to;
  try { sessionStorage.setItem("cpr.lang", to); } catch (e) { /* private mode */ }   // this visit only; a new visit follows the browser
  const u = new URL(location.href);
  if (u.searchParams.has("lang")) { u.searchParams.set("lang", to); history.replaceState(history.state, "", u); }
  applyStatic();
  LANG_LISTENERS.forEach(f => f());
}
(function collectStatic() {
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const n = walker.currentNode, s = n.nodeValue.trim();
    if (s && EN[s] !== undefined) STATIC.texts.push([n, n.nodeValue, s]);
  }
  document.querySelectorAll("[placeholder],[title],[aria-label]").forEach(el => {
    ["placeholder", "title", "aria-label"].forEach(a => { const s = el.getAttribute(a); if (s && EN[s] !== undefined) STATIC.attrs.push([el, a, s]); });
  });
  // language button at the end of the page nav
  const nav = document.querySelector(".nav");
  if (nav) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "langbtn";
    b.addEventListener("click", () => setLang(LANG === "en" ? "zh" : "en"));
    nav.appendChild(b);
    STATIC.btn = b;
  }
  applyStatic();
})();

// data/meta.json, fetched once for the two blocks that need it on every page: the footer and the popup notice
const SITE_META = fetch("data/meta.json", { cache: "no-cache" }).then(r => r.ok ? r.json() : Promise.reject(r.status));

// page footer on every page: the repository link is in the HTML; the commit the site was built from comes from
// data/meta.json (build: GITHUB_SHA on GitHub Actions, git HEAD locally)
(() => {
  const el = document.getElementById("footVer");
  if (!el) return;
  SITE_META.then(m => {
    if (!m.commit || !m.repo) return;
    const show = () => {
      el.innerHTML = `· ${t("版本")} <a href="https://github.com/${m.repo}/commit/${m.commit}" target="_blank" rel="noopener"><code>${m.commit}</code></a>`
        + (m.generated ? ` · ${t("数据更新于 {g}", { g: m.generated })}` : "");
    };
    show();
    onLang(show);
  }).catch(() => {});
})();

// ---- popup (every page) ----
// showPopup({ title, body, link, linkText }, onClose) opens the site's one popup dialog and returns it. All fields
// are optional plain text (no HTML); title, body and linkText are a string or { zh, en }. onClose runs once the
// reader closes it (button, Esc or a click outside). Nothing is added to a page until the first call.
const POPUP = { dlg: null, data: null, onClose: null };
function showPopup(data, onClose) {
  const pick = s => (s && typeof s === "object" ? s[LANG] || s.zh || s.en : s) || "";
  const render = () => {
    const make = (tag, text, props) => Object.assign(document.createElement(tag), { textContent: text }, props);
    const form = make("form", "", { method: "dialog" }), row = make("div", "", { className: "row end" });
    const { title, body, link, linkText } = POPUP.data;
    if (pick(title)) form.append(make("h2", pick(title)));
    if (pick(body)) form.append(make("p", pick(body)));
    if (link) row.append(make("a", pick(linkText) || t("了解详情"), { className: "btn primary", href: link, target: "_blank", rel: "noopener" }));
    row.append(make("button", t("关闭"), { className: "btn", value: "cancel" }));
    form.append(row);
    POPUP.dlg.replaceChildren(form);
  };
  if (!POPUP.dlg) {
    const d = POPUP.dlg = document.createElement("dialog");
    d.className = "popupdlg"; d.id = "popupDlg";
    document.body.appendChild(d);
    d.addEventListener("click", ev => { if (ev.target === d) d.close(); });
    d.addEventListener("close", () => { const f = POPUP.onClose; POPUP.onClose = null; if (f) f(); });
    onLang(() => { if (d.open) POPUP.render(); });
  }
  Object.assign(POPUP, { data, onClose, render });
  render();
  if (!POPUP.dlg.open) POPUP.dlg.showModal();
  return POPUP.dlg;
}

// the notice from config/notice.yaml (meta.notice, normally null): shown until the reader closes it, once per id
SITE_META.then(m => {
  const n = m.notice;
  if (!n || !n.id) return;
  try { if (localStorage.getItem("cpr.notice") === n.id) return; } catch (e) { /* private mode */ }
  showPopup(n, () => { try { localStorage.setItem("cpr.notice", n.id); } catch (e) { /* private mode */ } });
}).catch(() => {});

// GitHub star button (all pages): the live star count from the GitHub API, cached for an hour in this browser.
// While the repository is private the API answers 404 and only "Star" shows; failures are cached too, so a reader
// makes at most one request an hour (the unauthenticated limit is 60 an hour per IP).
(() => {
  const a = document.querySelector("a.ghbtn"), n = document.getElementById("ghStars");
  if (!a || !n) return;
  const repo = new URL(a.href).pathname.replace(/^\/|\/$/g, "");
  const show = c => {
    if (typeof c !== "number") return;
    n.textContent = c >= 1000 ? (c / 1000).toFixed(c >= 10000 ? 0 : 1).replace(/\.0$/, "") + "k" : String(c);
    n.hidden = false;
  };
  let cached = null;
  try { cached = JSON.parse(localStorage.getItem("cpr.ghstars") || "null"); } catch (e) { /* private mode */ }
  if (cached && cached.repo === repo && Date.now() - cached.t < 3600e3) return show(cached.n);
  const save = c => { try { localStorage.setItem("cpr.ghstars", JSON.stringify({ repo, n: c, t: Date.now() })); } catch (e) { /* private mode */ } };
  fetch("https://api.github.com/repos/" + repo, { headers: { Accept: "application/vnd.github+json" } })
    .then(r => r.ok ? r.json() : Promise.reject(r.status))
    .then(d => { show(d.stargazers_count); save(d.stargazers_count); })
    .catch(() => save(null));
})();

// ---- venue ratings: this site's grade (meta.venues[].rating), overridden by the reader's own adjustments
//      (overview page, "调整我的评级"); the adjustments stay in this browser ----
let MY_GRADES = (() => { try { return JSON.parse(localStorage.getItem("cpr.mygrades") || "{}") || {}; } catch (e) { return {}; } })();
const saveMyGrades = () => {
  try { Object.keys(MY_GRADES).length ? localStorage.setItem("cpr.mygrades", JSON.stringify(MY_GRADES)) : localStorage.removeItem("cpr.mygrades"); }
  catch (e) { /* private mode: keep in memory only */ }
};
const gradeOf = v => (v && (MY_GRADES[v.short] || v.rating)) || "";
const gradeCls = g => "g-" + String(g).replace("+", "p");

// ---- share (every page): a button in the nav opening plain share links, no third-party scripts ----
// The shared address is the page's public one (<link rel="canonical">) with the current search, without the
// reader's own settings (lang, tiers); the system share sheet is offered where the browser has one.
(() => {
  const nav = document.querySelector(".nav"), canon = document.querySelector('link[rel="canonical"]');
  if (!nav || !canon) return;
  // the list shares its filters (the address); the overview and the help share just themselves
  const shareUrl = () => {
    const u = new URL(canon.href), here = new URLSearchParams(location.search);
    const view = document.documentElement.dataset.view || "list";
    ["lang", "tiers"].forEach(k => here.delete(k));
    if (view === "list") u.search = here.toString(); else u.hash = view;
    return u.toString();
  };
  const text = () => t("电路论文雷达：每周更新的集成电路、体系结构、EDA、FPGA 论文目录，可检索、可导出到 Zotero");
  const e = encodeURIComponent;
  const targets = () => {
    const u = shareUrl(), s = text();
    return [
      ["X", `https://twitter.com/intent/tweet?text=${e(s)}&url=${e(u)}`],
      ["LinkedIn", `https://www.linkedin.com/sharing/share-offsite/?url=${e(u)}`],
      ["Reddit", `https://www.reddit.com/submit?url=${e(u)}&title=${e(s)}`],
      ["Telegram", `https://t.me/share/url?url=${e(u)}&text=${e(s)}`],
      [t("邮件"), `mailto:?subject=${e(s)}&body=${e(s + "\n" + u)}`],
    ];
  };
  const btn = document.createElement("button");
  btn.type = "button"; btn.className = "sharebtn"; btn.id = "shareBtn";
  nav.insertBefore(btn, STATIC.btn || null);
  const dlg = document.createElement("dialog");
  dlg.className = "sharedlg"; dlg.id = "shareDlg";
  document.body.appendChild(dlg);
  const label = () => {
    btn.innerHTML = `<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true"><path fill="currentColor" d="M12 10.5a2.5 2.5 0 0 0-1.9.88L5.92 9.2a2.5 2.5 0 0 0 0-2.4l4.18-2.18A2.5 2.5 0 1 0 9.5 3c0 .2.02.39.07.57L5.4 5.75a2.5 2.5 0 1 0 0 4.5l4.17 2.18A2.5 2.5 0 1 0 12 10.5Z"/></svg><span>${t("分享")}</span>`;
    btn.title = t("把这个网站分享出去");
  };
  const render = () => {
    const u = shareUrl();
    dlg.innerHTML = `<form method="dialog">
      <h2>${t("分享电路论文雷达")}</h2>
      <div class="share-url"><input type="text" readonly value="${u.replace(/"/g, "&quot;")}" aria-label="${t("分享的网址")}"><button type="button" class="btn primary" data-copy>${t("复制链接")}</button></div>
      <div class="share-grid">${navigator.share ? `<button type="button" class="btn" data-native>${t("系统分享…")}</button>` : ""}${targets().map(([n, href]) => `<a class="btn" href="${href.replace(/"/g, "&quot;")}" target="_blank" rel="noopener">${n}</a>`).join("")}</div>
      <p class="hint">${t("微信、知乎、小红书等没有网页分享入口：复制链接后粘贴，或在手机上用系统分享。")}</p>
      <div class="row end"><span class="hint" data-msg></span><button class="btn" value="cancel" formnovalidate>${t("关闭")}</button></div>
    </form>`;
  };
  label();
  onLang(() => { label(); if (dlg.open) render(); });
  btn.addEventListener("click", () => { render(); dlg.showModal(); });
  dlg.addEventListener("click", async ev => {
    const msg = dlg.querySelector("[data-msg]");
    if (ev.target.closest("[data-copy]")) {
      const inp = dlg.querySelector(".share-url input");
      try { await navigator.clipboard.writeText(inp.value); } catch (err) { inp.select(); document.execCommand("copy"); }
      msg.textContent = t("已复制");
    } else if (ev.target.closest("[data-native]")) {
      try { await navigator.share({ title: document.title, text: text(), url: shareUrl() }); } catch (err) { /* cancelled */ }
    } else if (ev.target === dlg) dlg.close();     // a click on the backdrop closes it
  });
})();
