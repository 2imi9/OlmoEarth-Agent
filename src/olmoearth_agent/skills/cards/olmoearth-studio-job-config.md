# olmoearth-studio-job-config skill card

- **Owner:** OlmoEarth Agent maintainers (moved from 2imi9/OlmoEarth-Skills, frozen there)
- **License:** MIT (the package's own LICENSE)
- **Purpose:** Turn a plain-English task into answers for each step of Studio's "new model"
  wizard, with a reason for each.
- **Tools:** olmoearth_load_skill
- **Writes to Studio:** no
- **Network / credentials:** None. The bundled script runs offline and reads no secrets.
- **Outputs:** A recommended wizard configuration (JSON) and its rationale.
- **Risks:** A preset that does not fit the task; talk of local hardware for a job Studio
  runs on Ai2's compute.
- **Mitigations:** 14 presets plus a validator script; the skill text forbids asking about
  local compute and routing to local training.
- **Tested by:** tests/skills.
