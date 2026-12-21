# Veil evaluation (30 screenshots, OCR: tesseract)

| Detectors | Precision | Recall | F1 | Fully redacted | FP rate (lines) |
|---|---|---|---|---|---|
| regex | 1.00 | 0.30 | 0.47 | 0.30 | 0.000 |
| regex+fields | 1.00 | 0.43 | 0.61 | 0.43 | 0.000 |
| regex+fields+pii | 0.97 | 0.97 | 0.97 | 0.96 | 0.000 |
| all | 0.97 | 0.97 | 0.97 | 0.96 | 0.000 |

| Stage | Mean s/image | Median |
|---|---|---|
| ocr | 0.199 | 0.185 |
| regex | 0.000 | 0.000 |
| fields | 0.000 | 0.000 |
| pii | 0.012 | 0.012 |
| entropy | 0.000 | 0.000 |
| merge | 0.002 | 0.001 |
| total | 0.214 | 0.198 |

| Category | Detected |
|---|---|
| access_code | 2/2 |
| address | 34/34 |
| bank_account | 2/2 |
| card_expiry | 2/2 |
| credit_card | 2/2 |
| date_of_birth | 0/2 |
| email | 24/24 |
| name | 84/86 |
| organization | 10/10 |
| password | 1/2 |
| phone | 24/24 |
| ssn | 8/8 |

Safe screenshots with any finding: 2/2

| Image | Type | Detected | Fully redacted | Missed | False positives |
|---|---|---|---|---|---|
| article_s3_dark1x.png | article | 0/0 | 0/0 | - | heart movie; Berlin |
| article_s3_light2x.png | article | 0/0 | 0/0 | - | heart movie; Berlin |
| chat_s3_dark1x.png | chat | 10/11 | 10/11 | ftXTvjQVYEvq | Daniel Gardner |
| chat_s3_light2x.png | chat | 11/11 | 11/11 | - | - |
| checkout_s3_dark1x.png | form | 7/7 | 7/7 | - | - |
| checkout_s3_light2x.png | form | 7/7 | 6/7 | - | - |
| email_s3_dark1x.png | email | 10/10 | 10/10 | - | - |
| email_s3_light2x.png | email | 10/10 | 10/10 | - | - |
| inbox_s3_dark1x.png | inbox | 9/9 | 9/9 | - | - |
| inbox_s3_light2x.png | inbox | 9/9 | 9/9 | - | - |
| order_s3_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s3_light2x.png | order | 4/4 | 4/4 | - | - |
| profile_s0_dark1x.png | profile | 6/6 | 6/6 | - | - |
| profile_s0_light2x.png | profile | 6/6 | 6/6 | - | - |
| profile_s1_dark1x.png | profile | 6/6 | 6/6 | - | - |
| profile_s1_light2x.png | profile | 6/6 | 5/6 | - | - |
| profile_s2_dark1x.png | profile | 6/6 | 6/6 | - | - |
| profile_s2_light2x.png | profile | 6/6 | 6/6 | - | - |
| profile_s3_dark1x.png | profile | 6/6 | 6/6 | - | - |
| profile_s3_light2x.png | profile | 6/6 | 6/6 | - | - |
| settings_s3_dark1x.png | form | 5/6 | 5/6 | 11/05/1981 | - |
| settings_s3_light2x.png | form | 5/6 | 5/6 | 11/05/1981 | - |
| ticket_s0_dark1x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s0_light2x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s1_dark1x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s1_light2x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s2_dark1x.png | ticket | 6/7 | 6/7 | Kimberly Cruz | - |
| ticket_s2_light2x.png | ticket | 6/7 | 6/7 | Kimberly Cruz | - |
| ticket_s3_dark1x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s3_light2x.png | ticket | 7/7 | 7/7 | - | - |
