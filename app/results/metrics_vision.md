# Veil evaluation (10 screenshots, OCR: vision)

| Detectors | Precision | Recall | F1 | Fully redacted | FP rate (lines) |
|---|---|---|---|---|---|
| regex | 0.91 | 0.73 | 0.81 | 0.70 | 0.000 |
| regex+fields | 0.92 | 0.80 | 0.85 | 0.77 | 0.000 |
| regex+fields+pii | 0.93 | 1.00 | 0.97 | 0.97 | 0.000 |
| all | 0.93 | 1.00 | 0.97 | 0.97 | 0.000 |

| Stage | Mean s/image | Median |
|---|---|---|
| ocr | 0.114 | 0.098 |
| regex | 0.000 | 0.000 |
| fields | 0.000 | 0.000 |
| pii | 0.010 | 0.009 |
| entropy | 0.000 | 0.000 |
| merge | 0.002 | 0.001 |
| total | 0.125 | 0.110 |

| Category | Detected |
|---|---|
| address | 2/2 |
| api_key | 2/2 |
| aws_access_key | 1/1 |
| aws_secret_key | 1/1 |
| connection_string | 1/1 |
| credit_card | 1/1 |
| date_of_birth | 1/1 |
| email | 4/4 |
| github_token | 1/1 |
| ip_address | 3/3 |
| jwt | 1/1 |
| name | 6/6 |
| password | 2/2 |
| phone | 2/2 |
| slack_token | 1/1 |
| ssn | 1/1 |

Safe screenshots with any finding: 0/3

| Image | Type | Detected | Fully redacted | Missed | False positives |
|---|---|---|---|---|---|
| sahas_01.png | terminal | 4/4 | 4/4 | - | deploy@10.0.4.17; deploy@10.0.4.17 |
| sahas_02.png | env_file | 3/3 | 3/3 | - | - |
| sahas_03.png | chat | 5/5 | 5/5 | - | - |
| sahas_04.png | email | 6/6 | 6/6 | - | - |
| sahas_05.png | form | 6/6 | 6/6 | - | - |
| sahas_06.png | code | 2/2 | 2/2 | - | - |
| sahas_07.png | logs | 4/4 | 3/4 | - | - |
| sahas_08.png | terminal_safe | 0/0 | 0/0 | - | - |
| sahas_09.png | doc_safe | 0/0 | 0/0 | - | - |
| sahas_10.png | code_safe | 0/0 | 0/0 | - | - |
