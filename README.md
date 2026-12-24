# Public Service Pulse

[Compare survey results](https://coolcode.ca/publicservicepulse/) from the federal Public Service Employee Survey. The browser opens a fixed, prevalidated edition with 28,631 published positive percentages across 112 scored questions. There are 93 reporting groups, including a combined micro-organizations group, plus the official public service total.

<!-- coolcode:guide -->
Compare work-life support at the Canada Revenue Agency with the public service overall. In 2024, 70% at the agency agreed they had support to balance work and personal life, down from 86% in 2022–23. Open Stress to see how the answer scale changes, or search all questions and download the matching histories.
In Workforce reductions, select a department and check each notification phase. Compare positions targeted, filled positions entering a formal process and estimated letters. A letter indicates possible impact and does not count a layoff.
<!-- /coolcode:guide -->

## Workforce reductions

[Explore workforce reductions](https://coolcode.ca/publicservicepulse/workforce.html) separately from the survey. The [Treasury Board of Canada Secretariat](https://www.canada.ca/en/government/publicservice/workforce/workforce-adjustment/workforce-reductions-federal-public-service.html) publishes reductions from the Comprehensive Expenditure Review in the core public administration. Initial coverage includes 42 organization rows across 34 named organizations as of December 8, 2026. The separate process tables report December 9. This is not a full federal headcount or an estimate of completed job losses.

Each top figure adds the employee and executive counts in the published total row. They cover different stages. Never add the three headline figures together. A formal workforce adjustment (employees) or career transition (executives) covers filled positions. Planned reductions may also include vacant positions or attrition. Letter counts are estimates. The organization table keeps repeated rows separate, retains source footnotes, and never treats withheld values as zero. The CSV exports both employment groups for the selected department and phase, sorted by the chosen group.

The additional tables track voluntary departure, selection for retention or layoff and options selected. Accepted applications and selections do not confirm departures. Scope and timing differ. The browser only stores filters and edition ID in the link fragment. Data adapted under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada) without endorsement.

## Using the comparison

Try [work-life support](https://coolcode.ca/publicservicepulse/#q=Q07&a=01-0&b=00-0) or [work-related stress](https://coolcode.ca/publicservicepulse/#q=Q74&a=01-0&b=00-0). Choose any two organizations. Selecting the other side of the pair swaps them. The letter on each score identifies the corresponding bar. The large percentages are for 2024. The change under each compares 2024 with 2022–23. The gap compares the two organizations in 2024. These differences are in percentage points and use the displayed rounded percentages.

The pulse chart shows each question’s 2024 difference in positive percentages (A minus B) in survey order. A dot marks a tie. A blank means one or both groups lack a score. Select a bar, press the arrow keys on the chart or use the previous and next buttons to change the question. **Largest gaps** opens the comparison table ordered by absolute gap. Keep the signs to see which side was higher. Select another sort to return to changes over time.

Choose **All questions** to search the survey, or **Organizations** for a single question across the public service. Sort the table to find large changes. Choose a result to reopen it above. CSV export includes all matching records, four waves per record, status fields, current wording, wave-specific question numbers when matched, answer counts and the source. Copy comparison link shares the question and organizations only.

## Provenance and interpretation

The source is the Treasury Board of Canada Secretariat's [2024 Public Service Employee Survey Results](https://open.canada.ca/data/en/dataset/7f625e97-9d02-4c12-a756-1ddebb50e69f), captured December 17, 2026. Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). This independent adaptation carries no endorsement.

- The complete [labelled Subset 1 CSV](https://www.canada.ca/content/dam/tbs-sct/documents/datasets/ses-2025/subset-1-sous-ensemble-1.csv) supplies organization-level aggregates. The reviewed download is 37,801,011 bytes with SHA-256 bdeae92bfe61f47e985d45d1153914565fb39e57afa09424a0444994784f32d4. Each observation is identified by LEVEL1ID, LEVEL2ID, QUESTION and SURVEYR together. Smaller organizations can share LEVEL1ID. Both IDs retain leading zeros.
- Use the [questionnaire](https://www.canada.ca/en/treasury-board-secretariat/services/innovation/public-service-employee-survey/2024-25/2024-25-public-service-employee-survey.html) for definitions and survey routing. Some answers come from a subset of employees. Changes in respondents or organizational structures may affect comparisons. The overall public service result includes the organizations compared. Small differences may reflect rounding. This display does not test statistical significance.
- The survey release aligns historical rows to the 2024 question code. Its [question-number concordance](https://www.canada.ca/en/treasury-board-secretariat/services/innovation/public-service-employee-survey/2024-25/2024-25-public-service-employee-survey-question-number-concordance.html) supplies the original numbers. For Q07, earlier surveys used question 6. When the concordance labels a question new and the CSV omits a historical result, no earlier value is inferred.
- Treasury Board's POSITIVE field determines each percentage. The official supporting workbook maps positive categories to answer labels. For example, the positive category for experiencing harassment is “No”. ANSCOUNT is the published rounded answer count. Counts can include responses excluded from the percentage. No headcounts are inferred by multiplying percentages by these totals.
- Of 67,910 logical records, 32,747 belong to questions without a published positive percentage in any year. Among the 112 scored questions, 6,000 rows have 9999 for POSITIVE, 387 are blank and 145 carry X. These remain distinct from an absent row and a real zero. The other 28,631 observations cover 2019 (5,100), 2020 (6,016), 2022–23 (7,132) and 2024 (10,383). A missing prior score leaves the change empty.
- No survey API key, account or upload is required. Search text stays in memory. A URL fragment holds public selection codes. The shared CoolCode navigation and visit counter load from the site. Following an Expense Receipt link passes the public organization code. Data Drawer opens its federal workforce collection.

## Expand or customize

For the workforce page, edit `workforce.json` to add a named organization such as `"Department of Finance Canada"` under `shortcuts`. All rows are already searchable in the selector. Review source coverage and format before changing the URL or minimum row threshold. Install Python 3.11+ and curl, then run `python3 -m pip install -r requirements.txt` and `python3 scripts/refresh_workforce.py`. This collector is independent of the survey importer.

The collector checks both reference dates, table headings, column counts, outcomes and row coverage. Every distinct extracted edition is saved under `web/workforce/archive/` with a SHA-256 digest and source fingerprint in `web/workforce/status.json`. If the data are unchanged only the last successful check time advances. A revised edition compares rows by organization, phase and occurrence number. Reordered or renamed rows may appear as changed or new. Earlier editions remain accessible. Review the data and differences, run the checks below, commit configuration and all changed archive files, then merge to main for the existing Pages workflow.

### Survey comparison

1. Edit web/config.json to change the default question, department and comparison IDs, the number of rows per page, or the topic shortcuts. For example, add the key Q93 with label Phoenix to topics. Use the keys in web/survey-2024.json. All published IDs remain searchable independently of the shortcuts. The expenses map pairs exact, unique department names from the [Expense Receipt index](https://coolcode.ca/expensereceipt/data/index.json) with its org IDs. Omit ambiguous or renamed agencies. The initial mapping covers 84 groups.
2. Run python3 scripts/refresh.py --check to verify the checked-in release offline. To regenerate it run python3 scripts/refresh.py or supply the complete download with python3 scripts/refresh.py --csv /path/to/subset-1-sous-ensemble-1.csv. The standard library streams Windows-1252 CSV with quoted multiline fields. It checks the schema, organization levels, duplicate keys, counts, labels, question mappings, omissions, an independent reference series, sorted row fingerprints and the complete output fingerprint before atomic replacement. A failed import leaves the previous file intact. To independently verify all answer labels and historical numbers, save the [supporting workbook](https://www.canada.ca/content/dam/tbs-sct/documents/datasets/ses-2025/2024%20PSES%20Supporting%20Documentation-Documents%20de%20r%C3%A9f%C3%A9rence%20du%20SAFF%202024.xlsx) and the concordance HTML linked above. Run python3 scripts/verify_scoring.py /path/to/support.xlsx /path/to/concordance.html. This check also uses the standard library.
3. For a new release, preserve the prior survey file and scoring table. Review the new edition, source URL, capture date, years, counts, sample rows, licence and metadata in scripts/refresh.py, scripts/build.py, web/index.html, web/model.mjs, web/app.mjs, tool.json and the tests. Rebuild scripts/scoring.json by matching QUESTION to the workbook's POSITIVE_NEUTRAL_NEGATIVE_AGREE tab. Take the answer positions in column D and look them up in columns B–H on RESPONSE OPTIONS DE RÉPONSES. Copy original numbers in increasing year order from the concordance, with empty strings for missing matches and the new-question flag from the official note. Review any altered question before comparing it. Verify source rows and totals independently before updating either expected digest. Generate a new dated file and switch snapshot in web/config.json only after verification. The survey edition is updated manually.
4. Run the following checks locally. Python and Node require no application dependencies. The Chromium test uses Playwright. If Chromium is already available set CHROME_BIN to its executable.

~~~sh
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
python3 -m http.server --directory dist 8080
~~~

5. Inspect the desktop and phone layouts, missing data states, history links and CSV downloads. Commit the reviewed source, tests and snapshot without dist. The existing main branch workflow builds and deploys GitHub Pages with the project path /publicservicepulse/. Keep the relative app assets and final navigation pass in scripts/build.py. Verify the live page and sample comparisons, then synchronize tool.json, the guide above and the lifecycle checks with the CoolCode hub.
