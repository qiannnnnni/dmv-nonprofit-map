"""
Adds a standardized, user-facing `focus_area` field to the DC nonprofit dataset,
mapping the 26 raw NTEE major categories down to a manageable set. The raw
`ntee_code` field is preserved untouched, per Deepali's guidance, this is an
additional field, not a replacement.

Usage: python add_focus_area.py
"""

import pandas as pd

INPUT_CSV = "dc_nonprofits.csv"
OUTPUT_CSV = "dc_nonprofits_enriched.csv"

# NTEE major-group letter -> user-facing focus area.
# Reasoning for groupings noted inline; revisit with Deepali if any grouping
# feels too broad once we see it in the app.
NTEE_TO_FOCUS_AREA = {
    'A': 'Arts & Culture',
    'B': 'Education',
    'C': 'Environment',
    'D': 'Animal Welfare',
    'E': 'Health',
    'F': 'Health',                      # Mental health/crisis services
    'G': 'Health',                      # Disease/disorder-specific orgs
    'H': 'Health',                      # Medical research
    'I': 'Human Services',              # Crime/legal-related services
    'J': 'Human Services',              # Employment services
    'K': 'Human Services',              # Food/agriculture/nutrition
    'L': 'Human Services',              # Housing/shelter
    'M': 'Human Services',              # Public safety/disaster
    'N': 'Human Services',              # Recreation & sports
    'O': 'Human Services',              # Youth development
    'P': 'Human Services',              # Human services (core)
    'Q': 'International',
    'R': 'Public & Societal Benefit',   # Civil rights/social action
    'S': 'Public & Societal Benefit',   # Community improvement
    'T': 'Public & Societal Benefit',   # Philanthropy/grantmaking
    'U': 'Public & Societal Benefit',   # Science & technology
    'V': 'Public & Societal Benefit',   # Social science
    'W': 'Public & Societal Benefit',   # Public/societal benefit (core)
    'X': 'Religion',
    'Y': 'Other',                       # Mutual/membership benefit
    'Z': 'Other',                       # Unknown/unclassified
}


def main():
    df = pd.read_csv(INPUT_CSV, low_memory=False)

    df['ntee_major'] = df['ntee_code'].astype(str).str[0]
    df['focus_area'] = df['ntee_major'].map(NTEE_TO_FOCUS_AREA).fillna('Other')

    print("=== focus_area distribution ===")
    print(df['focus_area'].value_counts())
    print()
    print(f"Total categories: {df['focus_area'].nunique()}")
    print(f"Total orgs: {len(df)}")

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"\nSaved to {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
