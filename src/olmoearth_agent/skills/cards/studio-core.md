# studio-core skill card

- **Owner:** OlmoEarth Agent maintainers
- **License:** LicenseRef-OlmoEarth-Artifact-License
- **Purpose:** The base Studio tools: who is signed in and their projects, one prediction's
  status, an area the user draws, a new project, and a count of a model's or project's
  Studio annotations.
- **Tools:** olmoearth_load_context, olmoearth_create_project, olmoearth_request_aoi,
  olmoearth_get_prediction, olmoearth_studio_label_inventory
- **Writes to Studio:** yes
- **Network / credentials:** Studio's API with the user's own key, read from the key file or
  the environment; the key never reaches the model.
- **Outputs:** Project, prediction and annotation facts as Studio returns them; an area id
  once the user saves a drawn area.
- **Risks:** A duplicate project; a label count read as an accuracy.
- **Mitigations:** olmoearth_create_project asks the model to check the name first, needs
  `user_confirmed`, and is left out when `OLMOEARTH_READ_ONLY` is set; the label count
  states that no random design was recorded, so it gives no error rate.
- **Tested by:** tests/tools/test_studio_tools.py, tests/tools/test_studio_labels.py,
  tests/tools/test_tool_capabilities.py.
