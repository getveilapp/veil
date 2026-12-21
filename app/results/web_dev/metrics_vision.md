# Veil evaluation (42 screenshots, OCR: vision)

| Detectors | Precision | Recall | F1 | Fully redacted | FP rate (lines) |
|---|---|---|---|---|---|
| regex | 1.00 | 0.21 | 0.35 | 0.21 | 0.000 |
| regex+fields | 1.00 | 0.39 | 0.56 | 0.39 | 0.000 |
| regex+fields+pii | 1.00 | 0.96 | 0.98 | 0.95 | 0.004 |
| all | 1.00 | 0.96 | 0.98 | 0.95 | 0.004 |

| Stage | Mean s/image | Median |
|---|---|---|
| ocr | 0.142 | 0.132 |
| regex | 0.000 | 0.000 |
| fields | 0.000 | 0.000 |
| pii | 0.015 | 0.012 |
| entropy | 0.000 | 0.000 |
| merge | 0.002 | 0.001 |
| total | 0.159 | 0.146 |

| Category | Detected |
|---|---|
| access_code | 6/6 |
| address | 53/54 |
| bank_account | 6/6 |
| card_expiry | 6/6 |
| credit_card | 6/6 |
| date_of_birth | 6/6 |
| email | 24/24 |
| name | 127/138 |
| organization | 6/6 |
| password | 6/6 |
| phone | 24/24 |

Safe screenshots with any finding: 0/6

| Image | Type | Detected | Fully redacted | Missed | False positives |
|---|---|---|---|---|---|
| article_s0_dark1x.png | article | 0/0 | 0/0 | - | - |
| article_s0_light2x.png | article | 0/0 | 0/0 | - | - |
| article_s1_dark1x.png | article | 0/0 | 0/0 | - | - |
| article_s1_light2x.png | article | 0/0 | 0/0 | - | - |
| article_s2_dark1x.png | article | 0/0 | 0/0 | - | - |
| article_s2_light2x.png | article | 0/0 | 0/0 | - | - |
| chat_s0_dark1x.png | chat | 10/11 | 10/11 | Norma Fisher | - |
| chat_s0_light2x.png | chat | 10/11 | 10/11 | Norma Fisher | general |
| chat_s1_dark1x.png | chat | 8/11 | 8/11 | John Nichols; Mckenzie Garcia; Mckenzie Garcia | - |
| chat_s1_light2x.png | chat | 10/11 | 10/11 | John Nichols | - |
| chat_s2_dark1x.png | chat | 11/11 | 11/11 | - | - |
| chat_s2_light2x.png | chat | 11/11 | 11/11 | - | - |
| checkout_s0_dark1x.png | form | 7/7 | 7/7 | - | - |
| checkout_s0_light2x.png | form | 7/7 | 7/7 | - | - |
| checkout_s1_dark1x.png | form | 7/7 | 7/7 | - | - |
| checkout_s1_light2x.png | form | 7/7 | 7/7 | - | - |
| checkout_s2_dark1x.png | form | 7/7 | 7/7 | - | - |
| checkout_s2_light2x.png | form | 7/7 | 7/7 | - | - |
| email_s0_dark1x.png | email | 10/10 | 10/10 | - | - |
| email_s0_light2x.png | email | 10/10 | 10/10 | - | - |
| email_s1_dark1x.png | email | 10/10 | 10/10 | - | - |
| email_s1_light2x.png | email | 10/10 | 10/10 | - | - |
| email_s2_dark1x.png | email | 10/10 | 10/10 | - | - |
| email_s2_light2x.png | email | 10/10 | 10/10 | - | - |
| inbox_s0_dark1x.png | inbox | 7/9 | 7/9 | Catherine English; Joyce Hopkins | - |
| inbox_s0_light2x.png | inbox | 8/9 | 7/9 | Joyce Hopkins | - |
| inbox_s1_dark1x.png | inbox | 9/9 | 9/9 | - | - |
| inbox_s1_light2x.png | inbox | 9/9 | 9/9 | - | - |
| inbox_s2_dark1x.png | inbox | 8/9 | 8/9 | Susan Mcdaniel | - |
| inbox_s2_light2x.png | inbox | 8/9 | 8/9 | Susan Mcdaniel | - |
| order_s0_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s0_light2x.png | order | 4/4 | 4/4 | - | - |
| order_s1_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s1_light2x.png | order | 4/4 | 4/4 | - | - |
| order_s2_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s2_light2x.png | order | 4/4 | 4/4 | - | - |
| settings_s0_dark1x.png | form | 6/6 | 6/6 | - | - |
| settings_s0_light2x.png | form | 5/6 | 5/6 | Weaverside, NJ 52554 | - |
| settings_s1_dark1x.png | form | 6/6 | 6/6 | - | - |
| settings_s1_light2x.png | form | 6/6 | 6/6 | - | - |
| settings_s2_dark1x.png | form | 6/6 | 6/6 | - | - |
| settings_s2_light2x.png | form | 6/6 | 6/6 | - | - |
