# olmoearth-provenance skill card

- **Owner:** OlmoEarth Agent maintainers
- **License:** LicenseRef-OlmoEarth-Artifact-License
- **Purpose:** An auditable record of what a task did: the tool calls in order, each
  verification call's design and seed, and a replay skeleton (the calls, not re-run).
- **Tools:** olmoearth_provenance_summary
- **Writes to Studio:** no
- **Network / credentials:** None; it reads this server's own call log.
- **Outputs:** The ordered call list, the seeds, and the replay skeleton.
- **Risks:** One server serves every chat, so an earlier conversation's calls can appear in
  the record.
- **Mitigations:** olmoearth_new_task forgets the log; the instructions ask the model to
  call it first in each new task.
- **Tested by:** tests/provenance.
