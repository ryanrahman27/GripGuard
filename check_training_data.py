"""Quick check of training data"""
import pandas as pd

df = pd.read_csv('data/training_data.csv')
print('Training Dataset Summary:')
print('='*60)
print(f'Total samples: {len(df)}')
print(f'\nClass distribution:')
print(df['label'].value_counts().sort_index())
print(f'\nNormal (0): {len(df[df["label"]==0])}')
print(f'Slip (1): {len(df[df["label"]==1])}')
print(f'\nFeatures: {len([c for c in df.columns if c.startswith("feature_")])}')
print(f'Feature columns: {[c for c in df.columns if c.startswith("feature_")]}')

# Check balance
normal_count = len(df[df["label"]==0])
slip_count = len(df[df["label"]==1])
ratio = min(normal_count, slip_count) / max(normal_count, slip_count)
print(f'\nClass balance ratio: {ratio:.2f} (1.0 = perfectly balanced)')
if ratio > 0.7:
    print('✓ Classes are well balanced!')
elif ratio > 0.5:
    print('⚠ Classes are reasonably balanced')
else:
    print('⚠ Significant class imbalance - consider collecting more of minority class')
