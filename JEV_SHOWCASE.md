# Jev Projects Showcase

Ten open-source projects built with Jev, collected from a launch-roundup post.

None of these ten generate text. Each one returns a number scored against an answer someone defined in advance.

> **About the data:** star counts and results are as the post stated them and have
> not been checked. The post shortened every link (`…`), so the **Link (as posted)**
> column keeps the visible part of each one. Check each repo before you rely on it.

## Projects

| # | Project | What it does | Claimed result | Link (as posted) |
|---|---------|--------------|----------------|------------------|
| 1 | **jev-trader** | Live trading bot that places limit orders on Monad every 300 ms block. Jev alone decides each order. | 1,911 ★ | `github.com/jarrodwatts/je…` |
| 2 | **jev-ultrafast** | Browser agent that picks every click itself. It calls a text model only when it has to type something. | 16,758 ★ | `github.com/browser-use/je…` |
| 3 | **jev-doom-agent** | Chocolate Doom compiled to WebAssembly, with two engines running the same map. Jev picks the tactical move every frame. | — | `github.com/lukaske/jev-do…` |
| 4 | **jev-t-rex-runner** | The Chrome dinosaur game, played entirely by Jev choosing jump, duck, or keep running. | — | `github.com/joshlarsen/jev…` |
| 5 | **typesafe-chess** | Jev plays a real search engine over two games with colors swapped. | Search engine won both games but overruled Jev's first choice on about half the moves | `github.com/TholeG/typesaf…` |
| 6 | **jev-drone** | Simulated quadrotor that clears a five-station obstacle course using only its camera. Jev judges the situation twice a second. | Course cleared | `github.com/RomanSlack/jev…` |
| 7 | **tax-doc-classifier** | Sorts real IRS tax forms. | 100% strict accuracy on 261 forms, about $0.001 per page | `github.com/kyotofin/tax-d…` |
| 8 | **killmyidea** | Scores a startup idea from every angle, then returns *kill*, *fix*, or *ship*. | — | `github.com/monteduro/kill…` |
| 9 | **jev-curate** | Streams Parquet and JSONL rows through typed judgments and keeps only rows that pass the bar. | 1,500+ rows/sec | `github.com/AkashPriyadars…` |
| 10 | **pg-jev** | PostgreSQL extension for asking your own tables plain-English questions. | — | `github.com/realZachi/pg-j…` |

## Common pattern

Every project uses Jev as a **judge**, not a writer:

- **Decide from a fixed set of options:** trader, browser agent, Doom, T-Rex, chess, drone
- **Classify or score:** tax forms, startup ideas
- **Filter by a threshold:** jev-curate
- **Answer a question about structured data:** pg-jev

## Not yet captured

The original post also mentioned a **full setup guide** and a **"three-question test"** from an accompanying article. To run before building an eleventh project, the post said. Neither was in the text provided, so they aren't here yet. Add them to this section once you have them.
