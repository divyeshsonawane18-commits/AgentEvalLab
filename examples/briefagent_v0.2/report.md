# briefing_golden_v1: briefagent

Cases: **8** | Field checks: **84**

| Metric | Value |
| --- | --- |
| Precision | 98.6% |
| Recall | 98.6% |
| F1 | 98.6% |
| Hallucination rate | 0.0% |
| Task routing accuracy | 100.0% |

## By field

| Field | Precision | Recall | F1 | Checks |
| --- | --- | --- | --- | --- |
| country | 88% | 88% | 88% | 8 |
| brand | 100% | 100% | 100% | 8 |
| business_function | 100% | 100% | 100% | 8 |
| key_message | 100% | 100% | 100% | 8 |
| mlr_number | 100% | 100% | 100% | 8 |
| page_count | 100% | 100% | 100% | 2 |
| project_name | 100% | 100% | 100% | 8 |
| release_date | 100% | 100% | 100% | 8 |
| send_date | 100% | 100% | 100% | 4 |
| slide_count | 100% | 100% | 100% | 2 |
| subject_line | 100% | 100% | 100% | 4 |
| target_audience | 100% | 100% | 100% | 8 |
| therapy_area | 100% | 100% | 100% | 8 |

## Confidence calibration

Accuracy should rise with confidence. If the low band is as accurate as the high band, the thresholds are routing work to humans for no reason.

| Band | Predictions | Accuracy |
| --- | --- | --- |
| high | 70 | 100% |
| medium | 3 | 67% |
| low | 0 | 0% |

## Human review queue (3 items)

| Case | Field | Expected | Predicted | Confidence | Outcome |
| --- | --- | --- | --- | --- | --- |
| email_001 | target_audience | HCPs | HCPs | 0.60 | correct |
| email_002 | country | Germany | Spain | 0.55 | wrong |
| edetail_002 | slide_count | 14 | 14 | 0.70 | correct |