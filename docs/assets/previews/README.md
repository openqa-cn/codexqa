# README preview assets

Sample HTML used as screenshots in the repository README. Most are **illustrations**, not recorded agent output. Each published worker skill has a page + PNG.

| File | Skill | How it was produced |
|---|---|---|
| `defect-report.html` / `.png` | `codexqa-defect-analyzer` | `merge_report.render_html_report` (testcase-generator chrome; canned inventory-service findings). `.png` is the Chinese homepage. `defect-report-en.png` is the same page with EN selected; the root English README uses that shot |
| `review-report.html` / `.png` | `codexqa-code-reviewer` | `scripts/render-review-html.sh` on `evals/fixtures/conclusion/with-llm-judgment.json`. `.png` is the Chinese homepage. `review-report-en.png` is the same page with EN selected; the root English README uses that shot |
| `code-wiki.html` / `.png` | `codexqa-code-wiki` | `render-code-wiki.mjs`: the skill's own renderer on its test fixture (a real `wiki inputs` export of this repo plus written `notes.json`); PNG is a **4:3** crop (`1280×960`), Chinese homepage |
| `code-wiki-en.html` / `.png` | `codexqa-code-wiki` | Same export and renderer with `notes.en.json` (`"lang": "en"`). PNG is the English homepage at the same **4:3** crop. The root English README uses this shot |
| `code-analyzer.html` / `.png` | `codexqa-code-analyzer` | Bilingual wrapper. `.png` is the Chinese homepage (Chinese chrome + `checkout-change-impact.zh.svg`). `code-analyzer-en.png` is the same page with EN selected and the published English SVG; the root English README uses that shot |
| `change-impact.html` / `.png` | `codexqa-change-analysis` | Homepage illustration in the shared light report chrome (inventory-service hold and refund). The skill template itself stays the terminal skin. The report body is English. PNG is a **4:3** crop. Root README sections use this shot |
| `rootcause.html` / `.png` | `codexqa-rootcause-analyzer` | Bilingual RCA sample (English `report.md` headings + Chinese twins); native delivery is Markdown + `report.html` |
| `ra-register.html` / `.png` | `codexqa-requirement-analyzer` | Sample gap/conflict register. `.png` is the Chinese homepage. `ra-register-en.png` is the same page with EN selected; the root English README uses that shot |
| `testcase-report.html` / `.png` | `codexqa-testcase-generator` | `generate_case_report.py --run-dir` (Web / Server / APP aggregate). `.png` is the Chinese homepage. `testcase-report-en.png` is the same page with EN selected; the root English README uses that shot |
| `testdata-writeback.html` / `.png` | `codexqa-testdata-generator` | `{placeholder}` replaced with a backend-returned id |
| `testcase-sample.html` / `.png` | `codexqa-testcase-generator` | Extra: one V56 server-end case table |
| `jev-report.html` / `.png` | `codexqa-jev-browser` | Real run `20260923-150451` (Baidu search → Ctrip domestic round trip). `.png` is the full page with the case open, Chinese, light theme. `jev-report-en.png` is the same page with EN selected; the root English README uses that shot. Step shots and `recording.mp4` sit under `jev-report/` |

Rebuild illustration HTML (except `review-report.html` and `testcase-report.html`):

```bash
python3 docs/assets/previews/rebuild_previews.py
```

GitHub blob and jsDelivr both serve these `.html` files as `text/plain` with `nosniff`, so the browser shows source. README screenshot links therefore open [htmlpreview.github.io](https://htmlpreview.github.io/) (`https://htmlpreview.github.io/?https://github.com/openqa-cn/codexqa/blob/main/docs/assets/previews/<file>.html`), which renders `text/html`. Locally, open the `.html` file in this directory.

Capture PNGs at **4:3** (`1280×960` CSS, `2560×1920` at 2×). `jev-report.png` is the full page at the same width and scale. Needs the Playwright Chromium cache or `PLAYWRIGHT_CHROME`:

```bash
node docs/assets/previews/screenshot.mjs
```
