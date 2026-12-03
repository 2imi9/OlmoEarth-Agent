# olmoearth-predict skill card

- **Owner:** OlmoEarth Agent maintainers
- **License:** LicenseRef-OlmoEarth-Artifact-License
- **Purpose:** Find, run and read Studio predictions, and say how results differ without
  ground truth (a pair, a group, a dated series, or the spread of several runs).
- **Tools:** olmoearth_search_predictions, olmoearth_submit_prediction,
  olmoearth_get_prediction, olmoearth_fetch_results, olmoearth_get_prediction_result,
  olmoearth_pixel_value, olmoearth_compare_results
- **Writes to Studio:** yes
- **Network / credentials:** Studio's API with the user's own key.
- **Outputs:** Prediction ids and status, result tile URLs and properties, single-point
  values, and agreement or estimated movement between results.
- **Risks:** A prediction run on the account's credit without the user's agreement;
  agreement between maps read as accuracy, or estimated movement read as verified change.
- **Mitigations:** olmoearth_submit_prediction needs `user_confirmed` after the user saw the
  model, area and dates, and is left out when `OLMOEARTH_READ_ONLY` is set; the comparison
  reports agreement or estimated movement, never accuracy.
- **Tested by:** tests/tools/test_predict.py, tests/tools/test_compare_results.py,
  tests/tools/test_compare_series.py, tests/tools/test_compare_ensemble.py.
