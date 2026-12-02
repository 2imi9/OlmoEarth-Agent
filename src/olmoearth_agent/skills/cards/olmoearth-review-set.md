# olmoearth-review-set skill card

- **Owner:** OlmoEarth Agent maintainers
- **License:** LicenseRef-OlmoEarth-Artifact-License
- **Purpose:** Which places to check first, from the map's own scores; then how wrong the
  map is from a labelled sample drawn by a design; which of two maps is more accurate; and
  a certified zone with a certificate anyone holding the map can check.
- **Tools:** olmoearth_review_set, olmoearth_review_set_from_result,
  olmoearth_scores_from_file, olmoearth_scores_from_studio, olmoearth_compare_review,
  olmoearth_review_budget_ceiling, olmoearth_plan_label_sample,
  olmoearth_estimate_map_error, olmoearth_certify_zone, olmoearth_write_certificate,
  olmoearth_verify_certificate
- **Writes to Studio:** no
- **Network / credentials:** Studio's API with the user's own key, only to read a Studio
  result's scores; everything else runs on this computer.
- **Outputs:** A look-first list; a sampling plan and its label sheet; an error rate with an
  interval; per-class accuracy; a certified zone and its certificate.
- **Risks:** A look-first list treated as a random sample; an interval the design does not
  support; a certificate that cannot be checked.
- **Mitigations:** The tools say a review set is not a sample; the error rate comes with the
  interval valid at every sample size first, then the design's own; refusals carry the
  facts and forbidden claims the answer must respect; a certificate is checked by building
  it again from the map, its labels and its seed.
- **Tested by:** tests/tools/test_review_set_tool.py, tests/tools/test_estimation_tool.py,
  tests/tools/test_certificate_tool.py, tests/tools/test_which_map_tool.py.
