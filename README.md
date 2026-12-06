# Turkish App Reviews: Predicting Star Ratings from Review Text

AIEN4101 Introduction to Data Science, Fall 2026 – Term Project

## Team
| Member | Main responsibility |
|---|---|
| Derin Koç | data collection, data card, collection report, descriptive statistics (RQ1) |
| Sümeyye Yetim | text preprocessing, preprocessing log, word analysis (RQ2) |
| Ata Kılıç | repository, modelling and evaluation (RQ3), final figures |

## Research questions
- **RQ1:** How are star ratings distributed across apps and categories?
- **RQ2:** Which words are most associated with negative and positive reviews?
- **RQ3:** How well can the rating class be predicted from the review text alone?

## Repository structure
- `data/raw/` – raw scraper output, never modified
- `data/processed/` – cleaned dataset
- `src/` – collection script
- `notebooks/` – preprocessing and analysis notebooks
- `reports/` – proposal, reports and figures

## How to run
pip install -r requirements.txt
python src/collect_reviews.py
