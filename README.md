<h1 align="center">
  <img src="site/logo.svg" alt="Circuit Paper Radar logo" width="96" height="96"><br>
  Circuit Paper Radar
</h1>

<div align="center">

**New circuits, architecture, EDA and FPGA papers in one searchable page, updated every week.**

[![Weekly update](https://github.com/kanhao100/circuit-paper-radar/actions/workflows/update.yml/badge.svg)](https://github.com/kanhao100/circuit-paper-radar/actions/workflows/update.yml)
[![Data updated](https://img.shields.io/github/last-commit/kanhao100/circuit-paper-radar?label=data%20updated&color=0f766e)](https://github.com/kanhao100/circuit-paper-radar/commits/main)
[![Papers](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fkanhao100.github.io%2Fcircuit-paper-radar%2Fdata%2Fmeta.json&query=%24.total&label=papers&color=7c3aed)](https://kanhao100.github.io/circuit-paper-radar/)
[![Venues](https://img.shields.io/badge/venues-50-2563eb)](https://kanhao100.github.io/circuit-paper-radar/overview.html)
[![llms.txt](https://img.shields.io/badge/llms.txt-AI%20ready-111111)](https://kanhao100.github.io/circuit-paper-radar/llms.txt)
[![GitHub stars](https://img.shields.io/github/stars/kanhao100/circuit-paper-radar?style=social)](https://github.com/kanhao100/circuit-paper-radar/stargazers)

**[Open the site](https://kanhao100.github.io/circuit-paper-radar/)** · [Overview](https://kanhao100.github.io/circuit-paper-radar/overview.html) · [Help](https://kanhao100.github.io/circuit-paper-radar/help.html) · [中文](https://kanhao100.github.io/circuit-paper-radar/?lang=zh)

</div>

## Why you will like it

- **Always up to date, never abandoned.** New papers show up every week on their own: GitHub Actions fetches them, fills in abstracts and republishes the site every Sunday. It does not depend on anyone remembering to log in and update it, so it will not quietly go stale.
- **Let your AI assistant do the searching, in a loop.** The data is plain JSON files on a static site, described in [`llms.txt`](https://kanhao100.github.io/circuit-paper-radar/llms.txt): no API key, no account, no quota, so Claude, ChatGPT or any agent can fetch it directly. Tell it what you need in your own words; it searches, reads what comes back, refines the query and searches again until the results fit. The "Ask AI" button writes the prompt for you.
- **Nothing missed.** Whole journals and conferences since 2014, not a hand-picked subset (the general science journals are filtered by keyword), most papers with abstracts. Many upcoming conference papers are listed from the program, before the proceedings are out.
- **Find what you need fast.** Plain keywords or Web of Science style queries (`TS=`, `TI=`, `AU=`, `SO=`, `PY=`, `NEAR/n`, wildcards), with matches highlighted. Sort by date, relevance or venue rating; narrow by venue, year, topic or the last 7 / 30 days.
- **One click into Zotero.** Export what you selected, or the whole result list, as RIS with tags.
- **Free and private.** No account, no sign-up, no cookies, nothing to install: favorites and settings stay in your own browser. Visits are counted with [GoatCounter](https://www.goatcounter.com/), without search words (details on the help page).

## Coverage

<!-- coverage:start -->
**50 venues · 85,749 papers** since 2014, including upcoming conference papers already listed in the program. Updated automatically every week.

#### Solid-state circuits

| Venue | Full name | Papers |
|:--|:--|--:|
| **JSSC** | IEEE Journal of Solid-State Circuits | 4,073 |
| **SSC-L** | IEEE Solid-State Circuits Letters | 759 |
| **OJ-SSCS** | IEEE Open Journal of the Solid-State Circuits Society | 195 |
| **ISSCC** | IEEE International Solid-State Circuits Conference *(conference)* | 3,144 |
| **VLSI** | Symposium on VLSI Technology and Circuits *(conference)* | 2,229 |
| **CICC** | IEEE Custom Integrated Circuits Conference *(conference)* | 1,492 |
| **ESSCIRC** | European Solid-State Circuits Conference *(conference)* | 1,637 |
| **A-SSCC** | IEEE Asian Solid-State Circuits Conference *(conference)* | 1,278 |

#### Circuits & systems

| Venue | Full name | Papers |
|:--|:--|--:|
| **TCAS-I** | IEEE Transactions on Circuits and Systems I: Regular Papers | 5,641 |
| **TCAS-II** | IEEE Transactions on Circuits and Systems II: Express Briefs | 6,914 |
| **TBioCAS** | IEEE Transactions on Biomedical Circuits and Systems | 1,385 |
| **TCASAI** | IEEE Transactions on Circuits and Systems for Artificial Intelligence | 128 |
| **TVLSI** | IEEE Transactions on Very Large Scale Integration (VLSI) Systems | 3,456 |
| **JETCAS** | IEEE Journal on Emerging and Selected Topics in Circuits and Systems | 833 |
| **OJCAS** | IEEE Open Journal of Circuits and Systems | 279 |
| **ISCAS** | IEEE International Symposium on Circuits and Systems *(conference)* | 10,708 |
| **BioCAS** | IEEE Biomedical Circuits and Systems Conference *(conference)* | 2,056 |
| **AICAS** | IEEE International Conference on Artificial Intelligence Circuits and Systems *(conference)* | 818 |

#### EDA

| Venue | Full name | Papers |
|:--|:--|--:|
| **TCAD** | IEEE Transactions on Computer-Aided Design of Integrated Circuits and Systems | 4,217 |
| **TODAES** | ACM Transactions on Design Automation of Electronic Systems | 1,143 |
| **DAC** | Design Automation Conference *(conference)* | 3,680 |
| **ICCAD** | IEEE/ACM International Conference on Computer-Aided Design *(conference)* | 2,390 |
| **DATE** | Design, Automation and Test in Europe *(conference)* | 4,523 |
| **ASP-DAC** | Asia and South Pacific Design Automation Conference *(conference)* | 2,289 |

#### Architecture

| Venue | Full name | Papers |
|:--|:--|--:|
| **TC** | IEEE Transactions on Computers | 2,824 |
| **TACO** | ACM Transactions on Architecture and Code Optimization | 1,112 |
| **IEEEMicro** | IEEE Micro | 1,051 |
| **CAL** | IEEE Computer Architecture Letters | 688 |
| **ESL** | IEEE Embedded Systems Letters | 881 |
| **TECS** | ACM Transactions on Embedded Computing Systems | 1,476 |
| **ISCA** | International Symposium on Computer Architecture *(conference)* | 1,132 |
| **MICRO** | IEEE/ACM International Symposium on Microarchitecture *(conference)* | 1,288 |
| **HPCA** | IEEE International Symposium on High-Performance Computer Architecture *(conference)* | 993 |
| **ASPLOS** | Architectural Support for Programming Languages and Operating Systems *(conference)* | 1,297 |

#### FPGA & reconfigurable

| Venue | Full name | Papers |
|:--|:--|--:|
| **TRETS** | ACM Transactions on Reconfigurable Technology and Systems | 510 |
| **FPGA** | ACM/SIGDA International Symposium on Field-Programmable Gate Arrays *(conference)* | 800 |
| **FCCM** | IEEE Symposium on Field-Programmable Custom Computing Machines *(conference)* | 781 |
| **FPL** | International Conference on Field-Programmable Logic and Applications *(conference)* | 1,044 |
| **FPT** | International Conference on Field-Programmable Technology *(conference)* | 800 |

#### Emerging & neuromorphic computing

| Venue | Full name | Papers |
|:--|:--|--:|
| **TETC** | IEEE Transactions on Emerging Topics in Computing | 1,104 |
| **JETC** | ACM Journal on Emerging Technologies in Computing Systems | 529 |
| **ICONS** | International Conference on Neuromorphic Systems *(conference)* | 291 |

#### General journals (keyword-filtered)

| Venue | Full name | Papers |
|:--|:--|--:|
| **Nature** | Nature | 156 |
| **Science** | Science | 56 |
| **NatCommun** | Nature Communications | 915 |
| **SciAdv** | Science Advances | 287 |
| **NatElectron** | Nature Electronics | 365 |
| **NatMachIntell** | Nature Machine Intelligence | 38 |
| **NatBME** | Nature Biomedical Engineering | 40 |
| **NatSensors** | Nature Sensors | 24 |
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

<sub>Paper metadata comes from Crossref, dblp, OpenAlex and Semantic Scholar; abstracts remain the copyright of their publishers.</sub>
