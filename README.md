# AI Exclusion Radar

Which general liability, D&O, E&O and cyber clauses have US insurers filed to remove AI-related cover, and where do they leave gaps?

**Live page: https://tropical-tech-code.github.io/ai-exclusion-radar/**

The page shows:

- a **matrix** of who excludes what, by insurer and line of business (general liability, D&O, E&O, cyber), with the breadth of each clause and its evidence level;
- the **standard forms** (ISO and similar) that insurers may adopt, kept outside the matrix;
- a **simulator**: pick a use of AI (customer chatbot, AI-generated marketing, AI in a product, automated decisions, AI strategy told to investors) and see, line by line, how many insurers with a known AI clause would exclude, cap or partly cover it.

## Method

1. Sources are public only: state filings (SERFF), published forms, law-firm and trade-press reports. Each clause carries its source, URL, date and an evidence level (A form text read, B filing metadata, C press or law-firm report, D single or paywalled report).
2. Clauses are **AI-classified** by Claude Sonnet 5.5 (claude-sonnet-5-5), in a single pass, following a published rulebook (`docs/taxonomie.md`). They are **not reviewed by a human**.
3. A check against 8 reference cases of the rulebook (8/8) shows consistency with the rulebook only. It is not a measure of accuracy.
4. The matrix cells and the simulator findings are computed in Python, deterministically, and published as `site/data.json`; the page only displays them.
5. Summaries are machine-translated from French working notes. Wordings are summarised, never reproduced beyond short quotations.

## Limits

- Mostly US admitted-market filings; clauses known from press reports may concern other markets. A count of clauses is not a market share.
- Large-account D&O and cyber are often placed outside the state filing system: an empty cell says very little.
- Whether a clause is attached to a given policy is not known. Silent AI, affirmative AI cover, accumulation and filing dates by state are not shown.
- No human labelling, agreement rate or stability measure in this pilot; human verification is planned for a later version.
- The corpus is frozen on 2026-11-17.

## Regenerate

```
uv run python src/build_site_data.py
uv run pytest
```

The first command rewrites `site/data.json` and `site/corpus.csv` from `data/processed/`. The tests run without network access.

## Licenses

- Code: MIT, see `LICENSE`.
- Data (`data/processed/`, `site/data.json`, `site/corpus.csv`): CC BY 4.0, see `LICENSE-DATA.md`. Includes data from [Vorp Labs](https://vorplabs.com/ai-insurance-exclusions) (CC BY 4.0), adapted: clauses reclassified, summarised and translated.

## Notice

Not legal or insurance advice. For information only.

Archived at Software Heritage: swh:1:snp:ca80fd07330bbed174c39225901cbb2a21e72563

© 2026 Tropical-Tech-Code
