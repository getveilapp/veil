# Veil evaluation (30 screenshots, OCR: vision)

| Detectors | Precision | Recall | F1 | Fully redacted | FP rate (lines) |
|---|---|---|---|---|---|
| regex | 1.00 | 0.30 | 0.46 | 0.28 | 0.000 |
| regex+ner | 0.92 | 0.73 | 0.81 | 0.67 | 0.017 |
| regex+ner+classifier | 0.92 | 0.73 | 0.81 | 0.67 | 0.017 |

| Stage | Mean s/image | Median |
|---|---|---|
| ocr | 0.138 | 0.130 |
| regex | 0.000 | 0.000 |
| ner | 0.013 | 0.013 |
| classifier | 0.001 | 0.001 |
| merge | 0.002 | 0.001 |
| total | 0.153 | 0.143 |

| Category | Detected |
|---|---|
| access_code | 0/2 |
| address | 18/34 |
| bank_account | 2/2 |
| card_expiry | 0/2 |
| credit_card | 2/2 |
| date_of_birth | 0/2 |
| email | 24/24 |
| name | 67/86 |
| organization | 0/10 |
| password | 0/2 |
| phone | 23/24 |
| ssn | 8/8 |

Safe screenshots with any finding: 0/2

| Image | Type | Detected | Fully redacted | Missed | False positives |
|---|---|---|---|---|---|
| article_s3_dark1x.png | article | 0/0 | 0/0 | - | - |
| article_s3_light2x.png | article | 0/0 | 0/0 | - | - |
| chat_s3_dark1x.png | chat | 9/11 | 9/11 | 385 Fisher Track; ftXTvjQVYEvq | Channels |
| chat_s3_light2x.png | chat | 9/11 | 9/11 | 385 Fisher Track; ftXTvjQVYEvq | Channels |
| checkout_s3_dark1x.png | form | 4/7 | 3/7 | 08/28; 817; 109 Williams Curve | - |
| checkout_s3_light2x.png | form | 4/7 | 3/7 | 08/28; 817; 109 Williams Curve | - |
| email_s3_dark1x.png | email | 8/10 | 8/10 | Alvarez-Avery; 19080 Ramos Trail Apt. 467 | - |
| email_s3_light2x.png | email | 8/10 | 7/10 | Alvarez-Avery; 19080 Ramos Trail Apt. 467 | - |
| inbox_s3_dark1x.png | inbox | 6/9 | 6/9 | Kristopher Khan; Stephanie Jones; Sherri Salinas | AF; Lunch; Re; Photos; Lunch |
| inbox_s3_light2x.png | inbox | 6/9 | 6/9 | Kristopher Khan; Stephanie Jones; Sherri Salinas | AF; Lunch; Re; Photos; Lunch |
| order_s3_dark1x.png | order | 3/4 | 3/4 | 1549 Brown Locks Suite 952 | - |
| order_s3_light2x.png | order | 3/4 | 3/4 | 1549 Brown Locks Suite 952 | - |
| profile_s0_dark1x.png | profile | 4/6 | 4/6 | Pittman and Sons; 15736 Audrey Bridge | - |
| profile_s0_light2x.png | profile | 4/6 | 4/6 | Pittman and Sons; 15736 Audrey Bridge | - |
| profile_s1_dark1x.png | profile | 3/6 | 3/6 | Joshua Walter; Vang, Howard and Stanley; 95530 Kenneth Centers Suite 714 | - |
| profile_s1_light2x.png | profile | 3/6 | 1/6 | Joshua Walter; Vang, Howard and Stanley; 95530 Kenneth Centers Suite 714 | - |
| profile_s2_dark1x.png | profile | 4/6 | 4/6 | Billy Clark; Young LLC | - |
| profile_s2_light2x.png | profile | 4/6 | 3/6 | Billy Clark; Young LLC | - |
| profile_s3_dark1x.png | profile | 3/6 | 3/6 | Robin Cook; Harris Ltd; 856 Rachael Mission | - |
| profile_s3_light2x.png | profile | 3/6 | 3/6 | Robin Cook; Harris Ltd; 856 Rachael Mission | - |
| settings_s3_dark1x.png | form | 3/6 | 3/6 | Monica Lambert; 11/05/1981; 5003 Alec Track | - |
| settings_s3_light2x.png | form | 3/6 | 3/6 | Monica Lambert; 11/05/1981; 5003 Alec Track | - |
| ticket_s0_dark1x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s0_light2x.png | ticket | 6/7 | 2/7 | Victor Martinez | - |
| ticket_s1_dark1x.png | ticket | 7/7 | 7/7 | - | - |
| ticket_s1_light2x.png | ticket | 7/7 | 5/7 | - | - |
| ticket_s2_dark1x.png | ticket | 6/7 | 6/7 | Kimberly Cruz | - |
| ticket_s2_light2x.png | ticket | 6/7 | 6/7 | Kimberly Cruz | - |
| ticket_s3_dark1x.png | ticket | 5/7 | 5/7 | Alexander Barnes; (225) 555-0162 | - |
| ticket_s3_light2x.png | ticket | 6/7 | 6/7 | Alexander Barnes | - |
