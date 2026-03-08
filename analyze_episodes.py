"""
Analyze episode structure to see if normal steps are labeled as slip
"""

import pandas as pd
import sys

def analyze_episodes(file_path):
    """Analyze episodes to see labeling structure"""
    df = pd.read_csv(file_path)
    
    # Get labeled samples
    labeled = df[df['label'].notna()].copy()
    
    print(f"Analyzing: {file_path}")
    print(f"="*60)
    print(f"Total labeled samples: {len(labeled)}")
    print(f"Unique labels: {labeled['label'].unique()}")
    
    # Group by episode
    if 'episode_id' in labeled.columns:
        episodes = labeled['episode_id'].dropna().unique()
        print(f"\nEpisodes: {len(episodes)}")
        
        print(f"\nSample episode structure (Episode 1):")
        ep1 = labeled[labeled['episode_id'] == 1].sort_values('timestamp')
        print(f"  Samples in episode: {len(ep1)}")
        print(f"  All labeled as: {ep1['label'].unique()}")
        print(f"\n  First few samples:")
        for idx, row in ep1.head(5).iterrows():
            feat1 = row['feature_1']
            label = row['label']
            print(f"    Sample: feature_1={feat1:.3f}, label={label}")
        
        print(f"\n  Last few samples:")
        for idx, row in ep1.tail(5).iterrows():
            feat1 = row['feature_1']
            label = row['label']
            print(f"    Sample: feature_1={feat1:.3f}, label={label}")
        
        # Check if feature patterns suggest normal vs slip
        print(f"\n  Feature analysis:")
        print(f"    feature_1 (RMS) - first 3 samples: {ep1.head(3)['feature_1'].values}")
        print(f"    feature_1 (RMS) - last 3 samples: {ep1.tail(3)['feature_1'].values}")
        print(f"    (Higher RMS typically indicates slip)")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python analyze_episodes.py <csv_file>")
        sys.exit(1)
    
    analyze_episodes(sys.argv[1])
