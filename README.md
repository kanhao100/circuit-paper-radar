<div align="center">

# Circuit Paper Radar

**Every new paper from the top circuits, architecture, EDA and FPGA venues, in one searchable page, refreshed every week by GitHub Actions with no one maintaining it.**

[![Weekly update](https://github.com/kanhao100/circuit-paper-radar/actions/workflows/update.yml/badge.svg)](https://github.com/kanhao100/circuit-paper-radar/actions/workflows/update.yml)
[![Maintained by GitHub Actions](https://img.shields.io/badge/maintained%20by-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)](.github/workflows/update.yml)
[![Data updated](https://img.shields.io/github/last-commit/kanhao100/circuit-paper-radar?label=data%20updated&color=0f766e)](https://github.com/kanhao100/circuit-paper-radar/commits/main)
[![Papers](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fkanhao100.github.io%2Fcircuit-paper-radar%2Fdata%2Fmeta.json&query=%24.total&label=papers&color=7c3aed)](https://kanhao100.github.io/circuit-paper-radar/)
[![Venues](https://img.shields.io/badge/venues-46-2563eb)](https://kanhao100.github.io/circuit-paper-radar/overview.html)
[![llms.txt](https://img.shields.io/badge/llms.txt-AI%20ready-111111)](https://kanhao100.github.io/circuit-paper-radar/llms.txt)
[![GitHub stars](https://img.shields.io/github/stars/kanhao100/circuit-paper-radar?style=social)](https://github.com/kanhao100/circuit-paper-radar/stargazers)

**[Open the site](https://kanhao100.github.io/circuit-paper-radar/)** · [Overview](https://kanhao100.github.io/circuit-paper-radar/overview.html) · [Help](https://kanhao100.github.io/circuit-paper-radar/help.html) · [中文](https://kanhao100.github.io/circuit-paper-radar/?lang=zh)

</div>

## Why you will like it

- **Always up to date, never abandoned.** New papers show up every week on their own: GitHub Actions fetches them, fills in abstracts and republishes the site every Sunday. It does not depend on anyone remembering to log in and update it, so it will not quietly go stale.
- **Let your AI assistant do the searching, in a loop.** The data is plain JSON files on a static site, described in [`llms.txt`](https://kanhao100.github.io/circuit-paper-radar/llms.txt): no API key, no account, no quota, so Claude, ChatGPT or any agent can fetch it directly. Tell it what you need in your own words; it searches, reads what comes back, refines the query and searches again until the results fit. The "Ask AI" button writes the prompt for you.
- **Nothing missed.** Every paper from 17 journals and 21 conferences since 2018, not a hand-picked subset: about 60,000 papers, most with abstracts. Many upcoming conference papers are listed from the program, before the proceedings are out.
- **Find what you need fast.** Plain keywords or Web of Science style queries (`TS=`, `TI=`, `AU=`, `SO=`, `PY=`, `NEAR/n`, wildcards), with matches highlighted. Sort by date, relevance or venue rating; narrow by venue, year, topic or the last 7 / 30 days.
- **One click into Zotero.** Export what you selected, or the whole result list, as RIS with tags.
- **Free and private.** No account, no sign-up, no tracking, nothing to install: favorites and settings stay in your own browser.

## Coverage

<!-- coverage:start -->
**46 venues · 62,199 papers.** Journals are counted by the year papers went online, conferences by edition; upcoming editions come from the conference program. Updated automatically every week.

#### Solid-state circuits

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **JSSC** IEEE Journal of Solid-State Circuits | 310 | 326 | 316 | 288 | 319 | 289 | 384 | 406 | 391 | – | 3,029 |
| **SSC-L** IEEE Solid-State Circuits Letters | 41 | 111 | 137 | 54 | 79 | 83 | 90 | 93 | 71 | – | 759 |
| **OJ-SSCS** IEEE Open Journal of the Solid-State Circuits Society | – | – | – | 25 | 27 | 20 | 33 | 35 | 55 | – | 195 |
| **ISSCC** IEEE International Solid-State Circuits Conference *(conference)* | 208 | 201 | 210 | 208 | 212 | 211 | 245 | 258 | 269 | 277 | 2,299 |
| **VLSI** Symposium on VLSI Technology and Circuits *(conference)* | 110 | 123 | 114 | 127 | 211 | 229 | 248 | 267 | 255 | – | 1,684 |
| **CICC** IEEE Custom Integrated Circuits Conference *(conference)* | 111 | 126 | 84 | 89 | 98 | 121 | 143 | 153 | 170 | – | 1,095 |
| **ESSCIRC** European Solid-State Circuits Conference *(conference)* | 93 | 96 | – | 124 | 131 | 128 | 188 | 185 | 261 | – | 1,206 |
| **A-SSCC** IEEE Asian Solid-State Circuits Conference *(conference)* | 90 | 88 | 41 | 103 | 92 | 97 | 127 | 135 | 150 | – | 923 |

#### Circuits & systems

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **TCAS-I** IEEE Transactions on Circuits and Systems I: Regular Papers | 335 | 361 | 474 | 454 | 426 | 464 | 644 | 753 | 504 | – | 4,415 |
| **TCAS-II** IEEE Transactions on Circuits and Systems II: Express Briefs | 452 | 563 | 694 | 771 | 968 | 1,050 | 559 | 379 | 301 | – | 5,737 |
| **TBioCAS** IEEE Transactions on Biomedical Circuits and Systems | 134 | 151 | 102 | 111 | 119 | 135 | 123 | 63 | 55 | – | 993 |
| **TCASAI** IEEE Transactions on Circuits and Systems for Artificial Intelligence | – | – | – | – | – | – | 28 | 43 | 57 | – | 128 |
| **TVLSI** IEEE Transactions on Very Large Scale Integration (VLSI) Systems | 292 | 271 | 218 | 183 | 182 | 227 | 280 | 322 | 346 | – | 2,321 |
| **JETCAS** IEEE Journal on Emerging and Selected Topics in Circuits and Systems | 67 | 56 | 57 | 60 | 91 | 93 | 60 | 62 | 84 | – | 630 |
| **ISCAS** IEEE International Symposium on Circuits and Systems *(conference)* | 987 | 724 | 915 | 736 | 742 | 630 | 854 | 1,158 | 1,008 | – | 7,754 |
| **BioCAS** IEEE Biomedical Circuits and Systems Conference *(conference)* | 178 | 165 | – | 107 | 154 | 231 | 183 | 143 | 171 | – | 1,332 |
| **AICAS** IEEE International Conference on Artificial Intelligence Circuits and Systems *(conference)* | – | 77 | 72 | 84 | 135 | 119 | 122 | 78 | 131 | – | 818 |

#### EDA

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **TCAD** IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems | 320 | 211 | 391 | 313 | 389 | 331 | 451 | 519 | 448 | – | 3,373 |
| **DAC** Design Automation Conference *(conference)* | 185 | 240 | 260 | 245 | 245 | 322 | 370 | 456 | 593 | – | 2,916 |
| **ICCAD** IEEE/ACM International Conference on Computer-Aided Design *(conference)* | 134 | 133 | 169 | 153 | 164 | 200 | 239 | 311 | 362 | – | 1,865 |
| **DATE** Design, Automation and Test in Europe *(conference)* | 311 | 338 | 329 | 358 | 282 | 324 | 379 | 425 | 445 | – | 3,191 |
| **ASP-DAC** Asia and South Pacific Design Automation Conference *(conference)* | 136 | 130 | 114 | 152 | 121 | 127 | 157 | 222 | 214 | 321 | 1,694 |

#### Architecture

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **TC** IEEE Transactions on Computers | 148 | 118 | 245 | 218 | 205 | 202 | 221 | 300 | 312 | – | 1,969 |
| **TACO** ACM Transactions on Architecture and Code Optimization | 57 | 68 | 51 | 57 | 76 | 42 | 87 | 169 | 217 | – | 824 |
| **CAL** IEEE Computer Architecture Letters | 40 | 44 | 44 | 39 | 42 | 60 | 51 | 105 | 122 | – | 547 |
| **IEEEMicro** IEEE Micro | 75 | 78 | 78 | 117 | 84 | 86 | 78 | 90 | 91 | – | 777 |
| **TECS** ACM Transactions on Embedded Computing Systems | 47 | 123 | 58 | 107 | 105 | 145 | 129 | 154 | 135 | – | 1,003 |
| **ISCA** International Symposium on Computer Architecture *(conference)* | 74 | 68 | 82 | 81 | 73 | 84 | 87 | 135 | 172 | – | 856 |
| **MICRO** IEEE/ACM International Symposium on Microarchitecture *(conference)* | 84 | 92 | 90 | 107 | 83 | 109 | 113 | 123 | 220 | – | 1,021 |
| **HPCA** IEEE International Symposium on High-Performance Computer Architecture *(conference)* | 68 | 58 | 54 | 69 | 85 | 94 | 81 | 121 | 122 | – | 752 |
| **ASPLOS** Architectural Support for Programming Languages and Operating Systems *(conference)* | 62 | 80 | 88 | 75 | 80 | 153 | 198 | 179 | 155 | – | 1,070 |

#### FPGA & reconfigurable

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **TRETS** ACM Transactions on Reconfigurable Technology and Systems | 21 | 28 | 24 | 41 | 41 | 51 | 73 | 48 | 67 | – | 394 |
| **FPGA** ACM/SIGDA International Symposium on Field-Programmable Gate Arrays *(conference)* | 61 | 94 | 84 | 50 | 38 | 50 | 43 | 45 | 54 | – | 519 |
| **FCCM** IEEE Symposium on Field-Programmable Custom Computing Machines *(conference)* | 53 | 70 | 65 | 56 | 55 | 54 | 48 | 68 | 72 | – | 541 |
| **FPL** International Conference on Field-Programmable Logic and Applications *(conference)* | 85 | 71 | 64 | 82 | 77 | 63 | 45 | 56 | 65 | – | 608 |
| **FPT** International Conference on Field-Programmable Technology *(conference)* | 83 | 89 | 48 | 51 | 55 | 56 | 34 | 51 | 96 | – | 563 |

#### Emerging & neuromorphic computing

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **JETC** ACM Journal on Emerging Technologies in Computing Systems | 38 | 49 | 38 | 82 | 55 | 31 | 12 | 23 | 19 | – | 347 |
| **ICONS** International Conference on Neuromorphic Systems *(conference)* | 13 | 21 | 28 | 29 | 30 | 42 | 56 | 32 | 40 | – | 291 |

#### General journals (keyword-filtered)

| Venue | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | 2027 | Total |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| **Nature** | 11 | 10 | 11 | 12 | 11 | 14 | 26 | 24 | 17 | – | 136 |
| **Science** | 3 | 4 | 1 | 9 | 6 | 9 | 6 | 2 | 6 | – | 46 |
| **NatCommun** Nature Communications | 19 | 22 | 45 | 53 | 79 | 83 | 148 | 181 | 210 | – | 840 |
| **SciAdv** Science Advances | 7 | 10 | 19 | 20 | 24 | 31 | 42 | 67 | 58 | – | 278 |
| **NatElectron** Nature Electronics | 43 | 35 | 39 | 29 | 41 | 44 | 43 | 41 | 48 | – | 363 |
| **NatMachIntell** Nature Machine Intelligence | – | 6 | 4 | 7 | 2 | 5 | 6 | 4 | 4 | – | 38 |
| **NatBME** Nature Biomedical Engineering | 1 | 5 | 4 | 7 | 3 | 3 | 3 | 8 | 1 | – | 35 |
| **NatSensors** Nature Sensors | – | – | – | – | – | – | – | 2 | 22 | – | 24 |
<!-- coverage:end -->

## How it works

```
Crossref · dblp · conference programs ──┐
OpenAlex · Semantic Scholar (abstracts) ─┼──▶ GitHub Actions, every Sunday ──▶ data/ in git ──▶ static site on GitHub Pages
                                         ┘        (fetch, tag, build)
```

Want the same for your own field? Fork the repository, list your venues in `config/venues.yaml`, turn on Actions and Pages (repository variable `PAGES_ENABLED=true`), and it runs itself.

## Support the project

If this saves you a weekly trip through a dozen tables of contents, **please give it a ⭐**: it is the simplest way to help other people find it.

[![Star History Chart](https://api.star-history.com/svg?repos=kanhao100/circuit-paper-radar&type=Date)](https://star-history.com/#kanhao100/circuit-paper-radar&Date)

---

<sub>Paper metadata comes from Crossref, dblp, OpenAlex and Semantic Scholar; abstracts remain the copyright of their publishers. Maintainer notes (in Chinese): [docs/maintainer.md](docs/maintainer.md).</sub>
