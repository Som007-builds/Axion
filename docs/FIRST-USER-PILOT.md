# Can I defend this claim?

Start with an ML student who has a draft slide, thesis paragraph or proposed experiment and a supervisor meeting within two weeks. The student leaves with a sentence they can defend and a record of what would change it.

## First three sessions

Find three students through a campus ML reading group, a thesis cohort or a lab meeting. Ask for one public paper and a sentence they are comfortable discussing. A participant can paraphrase unpublished work and keep the original on their device.

> Bring one claim you plan to make at your next research meeting and the public paper you cite for it. In 15 minutes we'll check the relevant evidence together. You'll leave with a short source-backed note you can take to the meeting. I want to learn where the process breaks, even if your original claim holds up.

## Run the session

On the project Windows machine, double-click [Review.cmd](../Review.cmd) and choose the public PDF. You can also drop the PDF onto the launcher. It uses the project's Python environment, prepares a local copy of each page and opens a self-contained review file in your browser. No server or model is needed. A longer paper takes more time and disk space.

To rehearse with the practice case below, run the following from the repository root.

```powershell
.\venv\Scripts\python.exe -B -m scripts.p2_review --example --open
```

To generate a review for a different paper from the command line, replace `--example` with a quoted PDF path. The output goes to `data/db/claim-reviews/`. Treat the HTML as a copy of the paper. Keep it local. The browser keeps unsaved edits in memory. **Save notes** prepares a private JSON file with the draft, decision and pins. **Open notes** restores it against the same PDF. **Export supervisor brief** prepares a separate text file with the original claim, selected passages, page references and the student's reasoning. Check each preview and choose **Save file**. If saving is blocked, copy the preview into a UTF-8 text file, using the `.json` extension for notes.

1. **Before searching**, ask what the student currently believes, what they plan to write or run and what evidence would change their mind. Record their words with permission. Start the timer.
2. **Search the student's paper.** Enter their sentence and ask for their first query. Leave the search field blank to use the draft itself. Record whether the student identifies a useful passage in the first five results within five minutes. Count operator reformulation, manual PDF search and hints separately. Keep a miss in the results even if a manual search later succeeds.
3. **Inspect the source.** Ask the student to point to the exact line or cell. Select a result and use **Pin passage**, or browse to a page and choose **Read text** to select another passage. For tables, pin the whole page and describe the row, column, units, comparison method and experimental conditions under **My decision**. For claims about cost or performance, ask what was held constant. If there is no usable evidence, leave the question unresolved.
4. **Record a decision.** Ask “What, if anything, changes on your slide or in your experiment?” The student can keep, narrow, remove or defer the claim. Give them the [one-page note](CLAIM-REVIEW.md). A wording polish alone is not a research decision.
5. **Test the reason to return.** Ask what evidence would reopen this decision. If they independently return with a paper or result, append what changed and preserve the first decision. Track prompted follow-ups separately.

## Command-line fallback

The operator can run this PowerShell command from the repository root. Substitute the public PDF path and the student's query. The command prints ranked passages with PDF page numbers. Keep private drafts out of shell history. The browser and command-line versions tokenize text separately, so log which one you used.

```powershell
$review = .\venv\Scripts\python.exe -B -m scripts.p2_discover ".\data\papers\2605.22818v1.pdf" --query "MotiBench quantitative evaluation highest scores photorealism semantic consistency" | ConvertFrom-Json
$review.passages | ForEach-Object { [PSCustomObject]@{Page = $_.page; Passage = $_.provenance.evidence_span} } | Format-List
```

## Practice case for the operator

**Draft claim** — “MotiMotion leads all three metrics in Table 1.”

In [MotiMotion, page 6, Table 1](https://arxiv.org/pdf/2605.22818v1#page=6), the caption suggests a sweep. The photorealism column shows MagicMotion at 0.550 and MotiMotion at 0.520. The example query ranked the caption first. Opening the table exposed the qualification. The automatic detector produced no alert.

**Revised claim** — “Among the three methods in Table 1, MotiMotion scored highest on physical realism and semantic consistency. MagicMotion scored highest on photorealism.”

**Decision to revisit** — If photorealism is the project's main objective, keep MagicMotion as a baseline. Reopen that choice after a matched evaluation on the project's own videos. This is an illustrative judgment and does not count as participant feedback.

## Decide what to build

Use anonymous project IDs. Keep only consented observations. Record time to the first useful passage, rank, manual help, original decision, revised decision, participant's reason and any unprompted return. Record misses and abandoned sessions.

- **After three projects**, continue to ten if at least two students can locate evidence and explain a decision, and at least one identifies a material change. If the PDF contains the answer but search misses it, fix retrieval first. If students find the evidence but it changes nothing, observe a live experiment-design decision before adding features.
- **After ten projects**, use the [PRD scorecard](AXION-V3-PRD.md#6-release-scorecard). Look for five completed reviews, three justified changes and three independent returns with new evidence within 30 days. Report assisted and independent completions separately. An operator-led pilot cannot establish self-service usability.
- **First self-service build if the pilot works** — Place the draft sentence alongside a page-linked source, let the student select the relevant text or cells, and save the original decision with a reason to reopen it. On return, show the new evidence next to that decision. Keep unresolved cases visible.
