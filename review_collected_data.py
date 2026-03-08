"""
Review and analyze collected CSV data files
Provides statistics and quality checks
"""

import pandas as pd
import numpy as np
import argparse
import os
from pathlib import Path

def analyze_file(file_path):
    """Analyze a single CSV file"""
    if not os.path.exists(file_path):
        print(f"✗ File not found: {file_path}")
        return None
    
    df = pd.read_csv(file_path)
    
    # Basic info
    total_samples = len(df)
    
    # Check for labeled samples
    labeled = df[df['label'].notna()]
    labeled_count = len(labeled)
    
    # Check episodes
    episodes = labeled['episode_id'].dropna().unique() if 'episode_id' in labeled.columns else []
    episode_count = len(episodes)
    
    # Samples per episode
    samples_per_episode = []
    if episode_count > 0:
        for ep_id in episodes:
            ep_samples = len(labeled[labeled['episode_id'] == ep_id])
            samples_per_episode.append(ep_samples)
    
    # Feature statistics
    feature_cols = [col for col in df.columns if col.startswith('feature_')]
    n_features = len(feature_cols)
    
    # Check for missing features
    missing_features = []
    for i in range(8):  # We expect 8 features
        if f'feature_{i}' not in feature_cols:
            missing_features.append(i)
    
    # Check for anomalies
    anomalies = []
    
    # Check for slip predictions in normal data
    if 'prediction' in df.columns:
        slip_predictions = df[df['prediction'] == 1]
        if len(slip_predictions) > 0:
            anomalies.append(f"Found {len(slip_predictions)} samples with prediction=1 (slip) in normal data")
    
    # Check feature ranges
    feature_ranges = {}
    for col in feature_cols:
        values = pd.to_numeric(df[col], errors='coerce').dropna()
        if len(values) > 0:
            feature_ranges[col] = {
                'min': values.min(),
                'max': values.max(),
                'mean': values.mean(),
                'std': values.std()
            }
    
    # Check for zero/constant features
    constant_features = []
    for col in feature_cols:
        values = pd.to_numeric(df[col], errors='coerce').dropna()
        if len(values) > 0 and values.std() < 0.001:
            constant_features.append(col)
    
    return {
        'file': file_path,
        'total_samples': total_samples,
        'labeled_samples': labeled_count,
        'unlabeled_samples': total_samples - labeled_count,
        'episode_count': episode_count,
        'samples_per_episode': samples_per_episode,
        'n_features': n_features,
        'missing_features': missing_features,
        'feature_cols': feature_cols,
        'feature_ranges': feature_ranges,
        'anomalies': anomalies,
        'constant_features': constant_features
    }

def print_analysis(results):
    """Print analysis results"""
    if results is None:
        return
    
    print(f"\n{'='*70}")
    print(f"File: {os.path.basename(results['file'])}")
    print(f"{'='*70}")
    
    # Basic statistics
    print(f"\n[Basic Statistics]")
    print(f"  Total samples: {results['total_samples']}")
    print(f"  Labeled samples: {results['labeled_samples']}")
    print(f"  Unlabeled samples: {results['unlabeled_samples']}")
    print(f"  Episodes: {results['episode_count']}")
    
    # Episode details
    if results['episode_count'] > 0:
        print(f"\n[Episode Details]")
        samples_per_ep = results['samples_per_episode']
        print(f"  Samples per episode:")
        print(f"    Min: {min(samples_per_ep)}")
        print(f"    Max: {max(samples_per_ep)}")
        print(f"    Mean: {np.mean(samples_per_ep):.1f}")
        print(f"    Median: {np.median(samples_per_ep):.1f}")
        
        # Episodes by size
        short_eps = [s for s in samples_per_ep if s < 3]
        if short_eps:
            print(f"  WARNING: {len(short_eps)} episodes have < 3 samples (may be too short)")
    
    # Feature information
    print(f"\n[Feature Information]")
    print(f"  Number of features: {results['n_features']}")
    if results['missing_features']:
        print(f"  WARNING: Missing features: {results['missing_features']}")
        print(f"     (Expected 8 features: 0-7, but only found {results['n_features']})")
    else:
        print(f"  OK: All expected features present")
    
    # Feature ranges
    if results['feature_ranges']:
        print(f"\n  Feature Ranges:")
        for col in sorted(results['feature_cols']):
            r = results['feature_ranges'][col]
            print(f"    {col}: [{r['min']:.3f}, {r['max']:.3f}] mean={r['mean']:.3f} std={r['std']:.3f}")
    
    # Constant features
    if results['constant_features']:
        print(f"\n  WARNING: Constant features (no variation): {results['constant_features']}")
    
    # Anomalies
    if results['anomalies']:
        print(f"\n[Anomalies]")
        for anomaly in results['anomalies']:
            print(f"  - {anomaly}")
    
    # Quality assessment
    print(f"\n[Quality Assessment]")
    issues = []
    if results['episode_count'] == 0:
        issues.append("No episodes found - all samples are unlabeled")
    if results['labeled_samples'] < results['total_samples'] * 0.5:
        issues.append(f"Less than 50% of samples are labeled ({results['labeled_samples']}/{results['total_samples']})")
    if results['missing_features']:
        issues.append(f"Missing features: {results['missing_features']}")
    if results['constant_features']:
        issues.append(f"Constant features detected: {results['constant_features']}")
    if results['anomalies']:
        issues.append("Anomalies detected (see above)")
    
    if not issues:
        print("  OK: Data looks good!")
    else:
        print("  Issues found:")
        for issue in issues:
            print(f"    - {issue}")

def main():
    parser = argparse.ArgumentParser(description='Review collected CSV data files')
    parser.add_argument('files', nargs='+', help='CSV files to review')
    parser.add_argument('--summary', action='store_true', help='Show summary only')
    
    args = parser.parse_args()
    
    print("Data Review Report")
    print("="*70)
    
    all_results = []
    for file_path in args.files:
        results = analyze_file(file_path)
        if results:
            all_results.append(results)
            if not args.summary:
                print_analysis(results)
    
    # Summary across all files
    if len(all_results) > 1:
        print(f"\n{'='*70}")
        print("Summary Across All Files")
        print(f"{'='*70}")
        
        total_samples = sum(r['labeled_samples'] for r in all_results)
        total_episodes = sum(r['episode_count'] for r in all_results)
        
        print(f"\nTotal labeled samples: {total_samples}")
        print(f"Total episodes: {total_episodes}")
        print(f"Average samples per episode: {total_samples/total_episodes:.1f}" if total_episodes > 0 else "No episodes")
        
        # Check consistency
        print(f"\n[Consistency Check]")
        n_features_list = [r['n_features'] for r in all_results]
        if len(set(n_features_list)) == 1:
            print(f"  OK: All files have {n_features_list[0]} features")
        else:
            print(f"  WARNING: Inconsistent feature counts: {n_features_list}")
        
        # Recommendations
        print(f"\n[Recommendations]")
        if total_episodes < 50:
            print(f"  - Consider collecting more episodes (currently {total_episodes}, recommend 50-100+)")
        if any(r['missing_features'] for r in all_results):
            print(f"  - Some files are missing features 5-7 (temporal features)")
            print(f"    Make sure Arduino code includes all 8 features")
        if any(len(r['samples_per_episode']) > 0 and min(r['samples_per_episode']) < 3 for r in all_results):
            print(f"  - Some episodes are very short (< 3 samples)")
            print(f"    Aim for 5-10 samples per episode for better quality")
        if any(r['anomalies'] for r in all_results):
            print(f"  - Review anomalies above - may need to clean data")

if __name__ == '__main__':
    main()
