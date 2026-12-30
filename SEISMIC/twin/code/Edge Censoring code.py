import numpy as np
import pandas as pd

df = pd.read_excel('/content/3days_data.xlsx')

print('Συνολικές γραμμές (events):', len(df))
print('Μοναδικά Regions:', df['Region'].nunique())
print('Min Timestamp:', df['Timestamp'].min(), '| Max Timestamp:', df['Timestamp'].max())

# 1. Έλεγχος Edge Censoring (±30 ημέρες = 2,592,000 δευτερόλεπτα από τα άκρα)
t_min = df['Timestamp'].min()
t_max = df['Timestamp'].max()
margin_30d = 30 * 86400  # 2,592,000 sec

edge_events = df[(df['Timestamp'] < t_min + margin_30d) | (df['Timestamp'] > t_max - margin_30d)]
interior_events = df[(df['Timestamp'] >= t_min + margin_30d) & (df['Timestamp'] <= t_max - margin_30d)]

print(f'\n--- EDGE CENSORING CHECK (±30 days boundary) ---')
print(f'Events στα άκρα (<30d από αρχή/τέλος): {len(edge_events)} ({len(edge_events)/len(df)*100:.2f}%)')
print(f'Εσωτερικά events (πλήρες παράθυρο):   {len(interior_events)} ({len(interior_events)/len(df)*100:.2f}%)')

# 2. Έλεγχος Completeness ανά δεκαετία (1970-2026) για M >= 5.0
df['Decade'] = (df['Year'] // 10) * 10
decade_counts = df.groupby('Decade').agg(
    Events=('Mag', 'count'),
    Min_Mag=('Mag', 'min'),
    Median_Mag=('Mag', 'median'),
    Mean_Rate_Per_Year=('Mag', lambda x: len(x) / 10.0)
)
print('\n--- CATALOGUE COMPLETENESS BY DECADE (M >= 5.0) ---')
print(decade_counts)