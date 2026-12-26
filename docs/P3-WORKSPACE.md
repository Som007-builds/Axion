# P3 · Research workspace

## Run the local alpha

From the repository root, open PowerShell and run the following.

```powershell
Set-Location axion
pnpm.cmd install --frozen-lockfile
pnpm.cmd dev --hostname 127.0.0.1 --port 3187
```

Open [the workspace](http://127.0.0.1:3187/workspace). Use the same browser profile, host and port on subsequent visits. The project data stays under that origin. The workspace route can run independently of FastAPI, Docker, Neo4j and model credentials.

### Try both starting points

1. Select **I have an idea**, enter a topic and choose a question. Edit the wording and next task. Create the project. Revise the plan and reload to see both versions.
2. Use **New project** and **I have a draft**. Add a claim, then open **Papers**. Import two PDFs of up to 30 MB and 300 pages each. Search for words that occur together on a page. Select text in the extracted field to pin a passage, or pin the page for a table. Image-only pages require manual inspection.
3. Open **Notes** and record an observation. In **Decisions**, link a source, explain a decision and state what would reopen it. Revisit the decision after saving another source. Open **Research companion** to inspect changes and missing links. These prompts use local rules and cannot evaluate scientific support.
4. Preview the supervisor brief before sharing it. Linked source excerpts, project title, question, task and current decisions are included. The **Private project record** downloads a separate JSON file with the saved draft, private notes, plan history, source identifiers and decisions. Retain PDFs separately. The JSON is a readable record and has no restore flow yet.

Save edits explicitly before switching projects or reloading. The local alpha does not sync browser profiles or devices.

### P4 addition · Find papers

Open **Papers → Find papers**. Enter public keywords, then choose **Search Crossref**. This optional online search sends the terms directly to [Crossref](https://www.crossref.org/documentation/retrieve-metadata/rest-api/tips-for-using-the-crossref-rest-api/). Axion requests the first five metadata records and keeps distinct entries with titles and DOIs. The project question stays local unless you type it into the search box.

Open a DOI to read the source. Choose **Keep or exclude** and record a reason. The latest choice per DOI controls the reading list. Revisit old queries in search history without contacting Crossref. Records and choice history are part of the private export. The supervisor brief still requires explicit evidence from your PDFs. This small search cannot establish novelty or complete coverage.

### P4 addition · From a broad topic to a plan

From **Explore questions** or a project's **Overview**, choose **Guide me through a plan**. You can still edit manually. Select a literature review or experiment, then supply one topic, setting and outcome. An experiment also needs a distinct baseline. Edit the proposed question, feasibility explanation and four tasks before saving.

- **Review.** The first task uses the current PDFs or reading list when available. A round under four hours starts with one paper to check feasibility. A longer round starts with two. These are starting suggestions. They cannot establish coverage.
- **Experiment.** Until you confirm access to data, permissions and tools, the plan covers design and feasibility. Confirming them changes the proposed tasks to include a small external pilot. Axion never runs it.
- **Schedule.** Set a budget in whole hours and an optional deadline. Axion assigns the hours across four tasks and spaces target dates across calendar days. It has no access to your calendar. Other constraints are reminders for you to check.
- **Resume.** Check or reopen a task on Overview. The next action and supervisor brief follow the first unfinished task. Choose **Plan another round** to preserve the earlier checklist in history. The private JSON includes both rounds.
- **Read and learn.** Open **Research companion → Explain a concept** to search 18 local explanations with examples. Matching PDF pages are separate from the definitions. You can also select a short term in a PDF's extracted text. Unknown terms stay unresolved.
- **Search.** In **Find papers**, choose individual terms from the plan to add to the search box. Only **Search Crossref** sends a request. Avoid unpublished or personal terms.

### P5 · Compare evidence

In **Papers**, pin a passage or page from each of two different PDFs. Choose **Canvas → Compare pins** and link the pair to a question, decision or draft. Check both source pages. Select a quoted percentage if it describes the result, then enter the study conditions. Leave unknowns blank. A difference in scores alone cannot establish a conflict.

Save your interpretation and reason. **Map** and **List** show the same comparisons. Edit either view to correct the record and expand the revisions to see earlier readings. Sharing is opt-in. Preview the supervisor brief before downloading it. Draft comparisons, private notes and comparisons linked to superseded questions or decisions stay out.

### P5 · Synthesize a theme

Save at least two comparisons that cover three distinct PDFs and point to the same question, decision or draft. In **Canvas → Synthesis → New synthesis**, choose the focus and name a theme. Include relevant comparisons, including disagreements. Axion counts each PDF once, checks for differing entries on reused pins and flags missing or changing conditions. Two different files may still report the same study.

For **Investigate competing explanations**, write two possibilities and rate how each comparison bears on each one. Incomplete, incompatible, unresolved or incorrectly extracted evidence stays unclear. Changing either explanation resets the ratings. Describe what the papers suggest, what remains uncertain and what observation could distinguish the explanations. Axion highlights mixed ratings and gaps. You draw the conclusion.

Sharing requires a separate opt-in for the synthesis and every included comparison. Changing an included comparison or superseding its question or decision removes the synthesis from the brief. Choose **Revise synthesis**, remove outdated links, select the latest evidence and reassess before sharing again. The private project export retains earlier versions.

### Trace a correction

On the start screen choose **Check the claim** or **Try my excerpts**. This local exercise checks explicit sample counts. It cannot tell whether a sample means a participant, a generated answer or something else. Multiple distinct counts or missing counts need manual inspection. The exercise does not save the passages.

In **Canvas**, open **Edit comparison**. Check the proposed change against the source. The preview lists linked decisions, syntheses and other comparisons using the same pin with matching field entries. Applying the correction to those other comparisons is optional. They reopen as private and unresolved.

In **Decisions**, review the original wording and changes. Keep the decision with a private reason or revise it. Pending decisions and material linked to them stay out of the brief. In **Synthesis**, choose **Revise synthesis → Refresh evidence**. Review replacement comparisons and reassess their ratings before sharing. Unchanged comparisons retain their ratings.

### P6 · Run a paired experiment

Choose **Plan a test** on a Canvas comparison or synthesis. Alternatively, use **Experiments → Plan an experiment** and select a question or pin. Check the source passages. A synthesis can supply the two explanations and the observation that might distinguish them.

1. Save your methods, data version, procedure, controls, metric and unit. Set the direction, minimum improvement and number of paired runs. **Lock protocol** saves a local snapshot. It is not an external preregistration.
2. Select **Start run log**. Run both methods on matched inputs outside Axion. Record settings and deviations. Enter a pair manually or preview a CSV with this exact column order.

   ```csv
   run,baseline,test
   seed-01,80,82
   seed-02,80,80
   seed-03,81,77
   ```

3. Inspect the calculation. Here, with accuracy in % and higher scores preferred, the gains are +2, 0 and −4 percentage points. The mean gain of about −0.67 misses a planned minimum of +2. Lower-is-better metrics reverse the subtraction. This is a descriptive comparison of equally weighted pairs.
4. Explain the outcome and limitations. Opt in to share a summary in **Decisions**. Extra runs are exploratory, leave the planned result intact and require a new review before sharing. Corrected evidence can withhold a previously shared experiment. Use **Plan follow-up** to test a revised protocol while retaining the original.

Use unique run IDs, decimal points and no unit symbols in numeric cells. Each import accepts up to 1,000 pairs and 256 KB. Check values before saving. Entries are append-only in this version. The private JSON retains inputs and their provenance. Keep original data and code separately.

### P7 · Write and prepare a manuscript

Open **Write**. The editor starts with your draft claim when available. Work one paragraph at a time, select its evidence and reopen the original pages before confirming the wording. An original framing paragraph can be marked as context. Editing a paragraph clears its confirmation. The working draft saves in this browser.

- **Evidence** includes pinned passages, current comparisons, syntheses and completed paired experiments. Insert a synthesis or the planned result explicitly, then edit the text. Linking a result adds its planned summary to the manuscript. A later source correction raises a review warning. Exploratory rows and private run notes stay outside the manuscript.
- **Sources** lists only papers used by written paragraphs. Enter the title, authors, year and optional bare DOI. Use “and” between BibTeX authors. Check the PDF before confirming details. The DOI check verifies format only.
- **Review** flags missing or outdated links, percentages and quotations absent from the selected evidence, omitted missed thresholds and unaddressed direct conflicts. These checks cannot establish semantic support or research completeness. Review scope, units, attribution, conflicting evidence and venue requirements yourself.
- **Export** the editable Markdown and matching `axion-references.bib` together. Citations use Pandoc-style keys and PDF page numbers. The bibliography uses generic BibTeX entries. Complete venue-specific formatting separately. Unresolved checks mark the output as a draft. The submission checklist is a separate text download. Nothing is submitted.
- **History** lets you add a private revision note before **Save version**, inspect an earlier snapshot, restore it to the working draft or download private revision history. Version snapshots preserve the Markdown and bibliography at the time of saving. Restored drafts are rechecked against the current project.

### Repeatable checks

With the app running, use a second PowerShell window in `axion` to run `pnpm.cmd test:workspace http://127.0.0.1:3187`. This requires Edge. The test uses disposable browser contexts and browser-generated PDFs. It bypasses native dialogs and checks browser saves, source pins, revisions, downloads, storage isolation and deletion. Browser profile isolation does not establish the hosted account guarantees below.

## Surface and navigation

Extend the existing Axion web app at `/workspace`. Leave the graph prototype at `/` and the guided example at `/demo`. A student may use the app between classes on a phone and read papers at a desk. Inherit Axion's cobalt ink, paper, square controls and light/dark themes. Use Newsreader for the research question, Hanken for actions and body copy, and DM Mono for page references. Keep the source and human interpretation visually separate.

| Place | Primary action | Where it leads |
|---|---|---|
| New project | Choose an interest or a draft. Add a constraint if useful. | Pick or edit a question and first task. Existing work can go straight to checking a claim. |
| Overview | Resume the last decision or follow one suggestion. | Change the plan, get a shorter task, inspect evidence or record a decision. |
| Papers | Add multiple PDFs and search their text. | Inspect the original page. Pin an excerpt or flag a whole table for human review. |
| Notes | Write an observation or reopen a source. | Link the note to a decision. Private notes stay out of the supervisor brief. |
| Canvas | Compare two pinned findings or synthesize a theme across papers. | Reopen the PDFs, test competing explanations or share the review in the brief. |
| Experiments | Lock a protocol, log paired runs and inspect the gain. | Explain limitations and decide whether to share the result. |
| Write | Draft paragraphs, link evidence and confirm references. | Review unresolved claims and download the manuscript, bibliography and checklist. |
| Decisions | Compare wording, rationale and evidence across revisions. | Revisit a decision with new evidence or export a brief. |

On narrow screens stack reading and annotation in that order. Keep the project switcher and the same seven destinations. Restore context from the saved project. Avoid a blocking tour.

## Data and trust

The local alpha uses browser IndexedDB. Store project records separately from original PDF blobs. Identify a document within a project by its SHA-256 digest. Store page numbers and exact extracted passages separately from the author's words. Save revisions to the question and decisions. Commit a paper and its metadata together. Reject stale writes from other tabs. Remove the project's files on deletion.

PDF.js reads local files. The companion uses explicit rules based on what is missing, the current question, saved evidence and decision history. It cannot judge a paper. Users can take a different action. No hosted jobs, shared corpus writes, telemetry of research content or inference are required.

Local data is scoped to a browser profile and origin. Anyone sharing the profile can see it. Clearing site data removes it. Hosted accounts, authorisation across backend jobs, shared ingestion and budget stops must pass the [P3 hosting checks](AXION-V3-PRD.md#5-delivery-sequence) before enabling hosted processing. No authentication or cloud backup is implied.
