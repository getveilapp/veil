# Veil evaluation (42 screenshots, OCR: tesseract)

| Detectors | Precision | Recall | F1 | Fully redacted | FP rate (lines) |
|---|---|---|---|---|---|
| regex | 1.00 | 0.21 | 0.35 | 0.17 | 0.000 |
| regex+ner | 0.86 | 0.59 | 0.70 | 0.41 | 0.017 |
| regex+ner+classifier | 0.86 | 0.59 | 0.70 | 0.41 | 0.017 |

| Stage | Mean s/image | Median |
|---|---|---|
| ocr | 0.224 | 0.198 |
| regex | 0.000 | 0.000 |
| ner | 0.014 | 0.012 |
| classifier | 0.001 | 0.001 |
| merge | 0.001 | 0.001 |
| total | 0.241 | 0.218 |

| Category | Detected |
|---|---|
| access_code | 0/6 |
| address | 28/54 |
| bank_account | 6/6 |
| card_expiry | 0/6 |
| credit_card | 6/6 |
| date_of_birth | 0/6 |
| email | 24/24 |
| name | 79/138 |
| organization | 0/6 |
| password | 0/6 |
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
| chat_s0_dark1x.png | chat | 5/11 | 4/11 | cs&JHB#47v&Gy; Norma Fisher; Norma Fisher; Elizabeth Woods; Elizabeth Woods; Norma Fisher | - |
| chat_s0_light2x.png | chat | 5/11 | 2/11 | cs&JHB#47v&Gy; Norma Fisher; Norma Fisher; Elizabeth Woods; Elizabeth Woods; Norma Fisher | - |
| chat_s1_dark1x.png | chat | 6/11 | 5/11 | Bianca Lambert; John Nichols; John Nichols; ByeFkLDiqU; Mckenzie Garcia | - |
| chat_s1_light2x.png | chat | 4/11 | 2/11 | Bianca Lambert; John Nichols; John Nichols; ByeFkLDiqU; Mckenzie Garcia; Bianca Lambert; Mckenzie Garcia | - |
| chat_s2_dark1x.png | chat | 8/11 | 8/11 | Travis Wells; 3289 Cooper Manors; %3G%3742$8 | - |
| chat_s2_light2x.png | chat | 9/11 | 4/11 | 3289 Cooper Manors; %3G%3742$8 | Channels |
| checkout_s0_dark1x.png | form | 4/7 | 4/7 | 05/27; 838; 10684 Jeffrey Plain | - |
| checkout_s0_light2x.png | form | 4/7 | 2/7 | 05/27; 838; 10684 Jeffrey Plain | - |
| checkout_s1_dark1x.png | form | 4/7 | 4/7 | 02/32; 727; 50295 William Stravenue | - |
| checkout_s1_light2x.png | form | 4/7 | 2/7 | 02/32; 727; 50295 William Stravenue | - |
| checkout_s2_dark1x.png | form | 4/7 | 4/7 | 01/31; 311; 98927 Dennis Camp Suite 856 | - |
| checkout_s2_light2x.png | form | 4/7 | 1/7 | 01/31; 311; 98927 Dennis Camp Suite 856 | - |
| email_s0_dark1x.png | email | 6/10 | 5/10 | Jon Cole; Ryan Gallagher; Gray, Clark and Freeman; 9074 Brittany Cove Suite 000 | - |
| email_s0_light2x.png | email | 6/10 | 1/10 | Jon Cole; Ryan Gallagher; Gray, Clark and Freeman; 9074 Brittany Cove Suite 000 | - |
| email_s1_dark1x.png | email | 7/10 | 7/10 | Amy Wolf; Russell LLC; 390 Jillian Station Suite 938 | - |
| email_s1_light2x.png | email | 7/10 | 4/10 | Amy Wolf; Russell LLC; 390 Jillian Station Suite 938 | - |
| email_s2_dark1x.png | email | 6/10 | 6/10 | Tiffany Watkins; Heidi Williams; Walls, Park and Jackson; 7216 Michael Extension | - |
| email_s2_light2x.png | email | 6/10 | 4/10 | Tiffany Watkins; Heidi Williams; Walls, Park and Jackson; 7216 Michael Extension | - |
| inbox_s0_dark1x.png | inbox | 2/9 | 1/9 | Theresa Brown; Andrew Maldonado; Catherine English; Julia Moreno; Joyce Hopkins; Amy Delgado; Amy Hurst | - |
| inbox_s0_light2x.png | inbox | 2/9 | 1/9 | Theresa Brown; Andrew Maldonado; Catherine English; Julia Moreno; Joyce Hopkins; Amy Delgado; Amy Hurst | - |
| inbox_s1_dark1x.png | inbox | 7/9 | 7/9 | Taylor Campbell; Tonya Harper | Photos; Contract; Contract; Photos; Password; Contract |
| inbox_s1_light2x.png | inbox | 6/9 | 5/9 | Jennifer Walker; Taylor Campbell; Tonya Harper | Contract; Contract; Photos; Password; Contract |
| inbox_s2_dark1x.png | inbox | 7/9 | 7/9 | Kathryn Waters; Tammy Carlson | Weekly; Password; Contract; Password; Password |
| inbox_s2_light2x.png | inbox | 6/9 | 1/9 | Kathryn Waters; John Bautista; Tammy Carlson | Password; Contract; Password; Password |
| order_s0_dark1x.png | order | 3/4 | 3/4 | 0473 Lozano Plains Apt. 398 | - |
| order_s0_light2x.png | order | 3/4 | 0/4 | 0473 Lozano Plains Apt. 398 | - |
| order_s1_dark1x.png | order | 3/4 | 3/4 | 160 Smith Causeway | - |
| order_s1_light2x.png | order | 3/4 | 1/4 | 160 Smith Causeway | - |
| order_s2_dark1x.png | order | 3/4 | 3/4 | 38731 Paul Place Suite 407 | - |
| order_s2_light2x.png | order | 3/4 | 1/4 | 38731 Paul Place Suite 407 | - |
| settings_s0_dark1x.png | form | 3/6 | 3/6 | Joshua Wood; 01/06/1984; 074 James Stravenue | City |
| settings_s0_light2x.png | form | 3/6 | 2/6 | Joshua Wood; 01/06/1984; 074 James Stravenue | City |
| settings_s1_dark1x.png | form | 3/6 | 3/6 | Ian Bowen; Jul 13, 1974; 517 Shaw Hill | City |
| settings_s1_light2x.png | form | 3/6 | 0/6 | Ian Bowen; Jul 13, 1974; 517 Shaw Hill | City |
| settings_s2_dark1x.png | form | 4/6 | 4/6 | 11/06/1963; 125 Jones Isle Suite 928 | City |
| settings_s2_light2x.png | form | 4/6 | 2/6 | 11/06/1963; 125 Jones Isle Suite 928 | City |
