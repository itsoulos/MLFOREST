import os
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

# Ρυθμίσεις για τα 3 αρχεία: (όνομα_αρχείου, παράθυρο_W_σε_δευτερόλεπτα, ετικέτα)
datasets = [
    ('3days_data.xlsx', 259200, '±3 days'),
    ('10days_data.xlsx', 864000, '±10 days'),
    ('30days_data.xlsx', 2592000, '±30 days'),
]

summary_rows = []

for filename, W_sec, label in datasets:
  full_path = os.path.join('/content', filename)
  if not os.path.exists(full_path):
    print(f'Το αρχείο {filename} δεν βρέθηκε στο /content/.')
    continue

  df = pd.read_excel(full_path)

  # Αυτόματος εντοπισμός της στήλης twin_probability_...
  prob_cols = [
      c for c in df.columns if c.lower().startswith('twin_probability_')
  ]
  if not prob_cols:
    raise ValueError(f'Δεν βρέθηκε στήλη twin_probability_* στο {filename}')
  prob_col = prob_cols[0]

  # Ομαδοποίηση ανά Region για να πάρουμε:
  # - N_events: συνολικοί σεισμοί στην περιοχή
  # - Min_Time, Max_Time: εύρος χρόνου σε Timestamp (δευτερόλεπτα)
  # - Observed_Raw: το παρατηρούμενο ποσοστό της περιοχής
  reg_df = (
      df.groupby('Region', as_index=False)
      .agg(
          N_events=('Timestamp', 'count'),
          Min_Timestamp=('Timestamp', 'min'),
          Max_Timestamp=('Timestamp', 'max'),
          Observed_Raw=(prob_col, 'first'),
      )
      .copy()
  )

  # Υπολογισμός διάρκειας παρατήρησης T (σε δευτερόλεπτα)
  reg_df['Duration_sec'] = reg_df['Max_Timestamp'] - reg_df['Min_Timestamp']

  # Φιλτράρισμα έγκυρων περιοχών: N >= 2 και Duration > 0 (όπως στην αρχική ανάλυση: 559 περιοχές)
  valid = reg_df[
      (reg_df['N_events'] >= 2) & (reg_df['Duration_sec'] > 0)
  ].copy()

  # Κανονικοποίηση Observed σε κλίμακα [0, 1] αν είναι αποθηκευμένο ως 0-100
  if valid['Observed_Raw'].max() > 1.0:
    valid['Observed'] = valid['Observed_Raw'] / 100.0
  else:
    valid['Observed'] = valid['Observed_Raw']

  # Υπολογισμός ρυθμού υποβάθρου λ (σεισμοί / δευτερόλεπτο)
  valid['Lambda_rate'] = valid['N_events'] / valid['Duration_sec']

  # Θεωρητική πιθανότητα Poisson για αμφίδρομο παράθυρο ±W: P(X >= 1) = 1 - exp(-2 * λ * W)
  valid['Theoretical_Poisson'] = 1.0 - np.exp(
      -2.0 * valid['Lambda_rate'] * W_sec
  )

  # Υπεροχή πραγματικού έναντι τυχαίου (Excess Clustering)
  valid['Excess_Clustering'] = valid['Observed'] - valid['Theoretical_Poisson']

  # Αποθήκευση νέου Excel με τις στήλες Observed & Theoretical_Poisson
  out_path = full_path.replace('.xlsx', '_poisson_analyzed.xlsx')
  with pd.ExcelWriter(out_path, engine='openpyxl') as writer:
    df.to_excel(writer, sheet_name='Event_Data', index=False)
    valid.to_excel(writer, sheet_name='Region_Poisson_Analysis', index=False)

  # Υπολογισμός στατιστικών για τον κριτή
  stat, p_val = wilcoxon(valid['Observed'], valid['Theoretical_Poisson'])

  obs_mean = valid['Observed'].mean() * 100
  obs_med = valid['Observed'].median() * 100
  obs_iqr = (
      valid['Observed'].quantile(0.75) - valid['Observed'].quantile(0.25)
  ) * 100

  the_mean = valid['Theoretical_Poisson'].mean() * 100
  the_med = valid['Theoretical_Poisson'].median() * 100
  the_iqr = (
      valid['Theoretical_Poisson'].quantile(0.75)
      - valid['Theoretical_Poisson'].quantile(0.25)
  ) * 100

  exc_mean = valid['Excess_Clustering'].mean() * 100
  exc_med = valid['Excess_Clustering'].median() * 100
  n_greater = (valid['Observed'] > valid['Theoretical_Poisson']).sum()

  summary_rows.append({
      'Window': label,
      'Valid_Regions': len(valid),
      'Obs_Mean (%)': round(obs_mean, 2),
      'Obs_Median (%)': round(obs_med, 2),
      'Obs_IQR (%)': round(obs_iqr, 2),
      'Poisson_Mean (%)': round(the_mean, 2),
      'Poisson_Median (%)': round(the_med, 2),
      'Poisson_IQR (%)': round(the_iqr, 2),
      'Excess_Mean (pp)': round(exc_mean, 2),
      'Excess_Median (pp)': round(exc_med, 2),
      'Regions_Obs_gt_Null': (
          f'{n_greater}/{len(valid)} ({n_greater/len(valid)*100:.1f}%)'
      ),
      'Wilcoxon_p': f'{p_val:.3e}',
  })
  print(f'Ολοκληρώθηκε: {label} -> Αποθηκεύτηκε στο {out_path}')

# Εμφάνιση συγκεντρωτικού πίνακα
summary_df = pd.DataFrame(summary_rows)
print('\n=== ΤΕΛΙΚΟΣ ΣΥΓΚΕΝΤΡΩΤΙΚΟΣ ΠΙΝΑΚΑΣ ΓΙΑ ΤΟΝ ΚΡΙΤΗ ===')
print(summary_df.to_string(index=False))