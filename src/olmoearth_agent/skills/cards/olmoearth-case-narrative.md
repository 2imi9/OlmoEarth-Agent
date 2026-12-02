# olmoearth-case-narrative skill card

- **Owner:** OlmoEarth Agent maintainers
- **License:** LicenseRef-OlmoEarth-Artifact-License
- **Purpose:** A Markdown report for stakeholders from prediction results and the task's
  record.
- **Tools:** olmoearth_case_narrative
- **Writes to Studio:** no
- **Network / credentials:** None beyond the results already fetched.
- **Outputs:** A Markdown report with result tiles and properties.
- **Risks:** An accuracy figure the task never measured; stale tiles shown as current.
- **Mitigations:** It states only the accuracy this task's verification tools returned, or
  that none was measured, and puts no figure in the title or results; tiles older than the
  freshness window are struck through.
- **Tested by:** tests/tools/test_narrative_tool.py.
