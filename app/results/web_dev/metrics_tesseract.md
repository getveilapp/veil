# Veil evaluation (42 screenshots, OCR: tesseract)

| Detectors | Precision | Recall | F1 | Fully redacted | FP rate (lines) |
|---|---|---|---|---|---|
| regex | 0.98 | 0.21 | 0.35 | 0.21 | 0.000 |
| regex+fields | 0.99 | 0.36 | 0.53 | 0.36 | 0.000 |
| regex+fields+pii | 0.97 | 0.96 | 0.97 | 0.95 | 0.000 |
| all | 0.97 | 0.96 | 0.97 | 0.95 | 0.000 |

| Stage | Mean s/image | Median |
|---|---|---|
| ocr | 0.230 | 0.212 |
| regex | 0.000 | 0.000 |
| fields | 0.000 | 0.000 |
| pii | 0.015 | 0.014 |
| entropy | 0.000 | 0.000 |
| merge | 0.002 | 0.001 |
| total | 0.248 | 0.226 |

| Category | Detected |
|---|---|
| access_code | 6/6 |
| address | 54/54 |
| bank_account | 6/6 |
| card_expiry | 6/6 |
| credit_card | 6/6 |
| date_of_birth | 3/6 |
| email | 24/24 |
| name | 131/138 |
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
| chat_s0_dark1x.png | chat | 11/11 | 11/11 | - | - |
| chat_s0_light2x.png | chat | 11/11 | 10/11 | - | Norma Fisher; Jorge Sullivan |
| chat_s1_dark1x.png | chat | 11/11 | 11/11 | - | - |
| chat_s1_light2x.png | chat | 7/11 | 7/11 | John Nichols; Mckenzie Garcia; Bianca Lambert; Mckenzie Garcia | - |
| chat_s2_dark1x.png | chat | 10/11 | 10/11 | Robert Andrews | Travis Wells; Robert; Travis Wells; Travis Wells; AA Robert Andrews |
| chat_s2_light2x.png | chat | 11/11 | 11/11 | - | +1 789 555 0132 |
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
| inbox_s0_dark1x.png | inbox | 8/9 | 7/9 | Joyce Hopkins | - |
| inbox_s0_light2x.png | inbox | 8/9 | 7/9 | Kristina Romero | - |
| inbox_s1_dark1x.png | inbox | 9/9 | 9/9 | - | - |
| inbox_s1_light2x.png | inbox | 9/9 | 9/9 | - | - |
| inbox_s2_dark1x.png | inbox | 9/9 | 9/9 | - | - |
| inbox_s2_light2x.png | inbox | 9/9 | 9/9 | - | - |
| order_s0_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s0_light2x.png | order | 4/4 | 4/4 | - | - |
| order_s1_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s1_light2x.png | order | 4/4 | 4/4 | - | - |
| order_s2_dark1x.png | order | 4/4 | 4/4 | - | - |
| order_s2_light2x.png | order | 4/4 | 4/4 | - | - |
| settings_s0_dark1x.png | form | 5/6 | 5/6 | 01/06/1984 | - |
| settings_s0_light2x.png | form | 5/6 | 5/6 | 01/06/1984 | - |
| settings_s1_dark1x.png | form | 6/6 | 6/6 | - | - |
| settings_s1_light2x.png | form | 6/6 | 6/6 | - | - |
| settings_s2_dark1x.png | form | 6/6 | 6/6 | - | - |
| settings_s2_light2x.png | form | 5/6 | 5/6 | 11/06/1963 | - |
