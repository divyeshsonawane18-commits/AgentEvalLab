# briefing_golden_v1: briefagent

Cases: **8** | Field checks: **84**

| Metric | Value |
| --- | --- |
| Precision | 97.2% |
| Recall | 94.5% |
| F1 | 95.8% |
| Hallucination rate | 0.0% |
| Task routing accuracy | 100.0% |

## By field

| Field | Precision | Recall | F1 | Checks |
| --- | --- | --- | --- | --- |
| slide_count | 50% | 50% | 50% | 2 |
| send_date | 100% | 67% | 80% | 4 |
| country | 88% | 88% | 88% | 8 |
| release_date | 100% | 86% | 92% | 8 |
| brand | 100% | 100% | 100% | 8 |
| business_function | 100% | 100% | 100% | 8 |
| key_message | 100% | 100% | 100% | 8 |
| mlr_number | 100% | 100% | 100% | 8 |
| page_count | 100% | 100% | 100% | 2 |
| project_name | 100% | 100% | 100% | 8 |
| subject_line | 100% | 100% | 100% | 4 |
| target_audience | 100% | 100% | 100% | 8 |
| therapy_area | 100% | 100% | 100% | 8 |

## Confidence calibration

Accuracy should rise with confidence. If the low band is as accurate as the high band, the thresholds are routing work to humans for no reason.

| Band | Predictions | Accuracy |
| --- | --- | --- |
| high | 69 | 99% |
| medium | 2 | 50% |
| low | 0 | 0% |

## Human review queue (5 items)

| Case | Field | Expected | Predicted | Confidence | Outcome |
| --- | --- | --- | --- | --- | --- |
| email_001 | target_audience | HCPs | HCPs | 0.60 | correct |
| email_002 | country | Germany | Spain | 0.55 | wrong |
| email_003 | release_date | 2027-03-03 |  |  | missed |
| email_003 | send_date | 2027-03-03 |  |  | missed |
| edetail_002 | slide_count | 14 | 10 | 0.80 | wrong |