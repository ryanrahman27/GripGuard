"""
Prepare training data by combining datasets and filtering out unlabeled samples
"""

import pandas as pd
import argparse
import os
import glob

def prepare_data(normal_files, slip_files, output_file, shuffle=True):
    """
    Combine normal and slip datasets, filter unlabeled samples
    
    Args:
        normal_files: List of normal walking CSV files (can include wildcards)
        slip_files: List of slip CSV files (can include wildcards)
        output_file: Output CSV file path
        shuffle: Whether to shuffle the combined dataset
    """
    all_dataframes = []
    
    # Expand wildcards in file lists
    expanded_normal = []
    for pattern in normal_files:
        expanded_normal.extend(glob.glob(pattern))
    
    expanded_slip = []
    for pattern in slip_files:
        expanded_slip.extend(glob.glob(pattern))
    
    # Load normal files
    print("Loading normal walking data...")
    for file_path in expanded_normal:
        if not os.path.exists(file_path):
            print(f"  Warning: File not found: {file_path}")
            continue
        df = pd.read_csv(file_path)
        # Filter to only labeled samples
        df_labeled = df[df['label'].notna()].copy()
        if len(df_labeled) > 0:
            print(f"  Loaded {len(df_labeled)} labeled samples from {os.path.basename(file_path)}")
            all_dataframes.append(df_labeled)
    
    # Load slip files
    if expanded_slip:
        print("\nLoading slip data...")
        for file_path in expanded_slip:
            if not os.path.exists(file_path):
                print(f"  Warning: File not found: {file_path}")
                continue
            df = pd.read_csv(file_path)
            # Filter to only labeled samples
            df_labeled = df[df['label'].notna()].copy()
            if len(df_labeled) > 0:
                print(f"  Loaded {len(df_labeled)} labeled samples from {os.path.basename(file_path)}")
                all_dataframes.append(df_labeled)
    
    if len(all_dataframes) == 0:
        print("\nError: No valid data found!")
        return
    
    # Combine all dataframes
    print("\nCombining datasets...")
    combined = pd.concat(all_dataframes, ignore_index=True)
    
    # Ensure label column exists and is numeric
    if 'label' not in combined.columns:
        print("Error: No 'label' column found!")
        return
    
    # Convert label to int
    combined['label'] = pd.to_numeric(combined['label'], errors='coerce')
    
    # Remove rows without labels
    before = len(combined)
    combined = combined[combined['label'].notna()]
    after = len(combined)
    
    if before != after:
        print(f"Removed {before - after} unlabeled samples")
    
    # Select only feature columns and label
    feature_cols = [col for col in combined.columns if col.startswith('feature_')]
    cols_to_keep = feature_cols + ['label']
    combined = combined[cols_to_keep]
    
    # Shuffle if requested
    if shuffle:
        print("Shuffling dataset...")
        combined = combined.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Save
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    combined.to_csv(output_file, index=False)
    
    # Statistics
    print(f"\n{'='*60}")
    print(f"Training Dataset Summary:")
    print(f"  Total samples: {len(combined)}")
    print(f"  Features: {len(feature_cols)} ({', '.join(feature_cols)})")
    
    if len(combined) > 0:
        normal_count = len(combined[combined['label'] == 0])
        slip_count = len(combined[combined['label'] == 1])
        print(f"  Normal (0): {normal_count}")
        print(f"  Slip (1): {slip_count}")
        
        if slip_count == 0:
            print(f"\n  WARNING: No slip samples found!")
            print(f"  You need to collect slip episodes before training.")
        elif normal_count == 0:
            print(f"\n  WARNING: No normal samples found!")
        elif abs(normal_count - slip_count) / max(normal_count, slip_count) > 0.3:
            print(f"\n  WARNING: Class imbalance detected!")
            print(f"  Consider collecting more samples of the minority class.")
        else:
            print(f"\n  OK: Classes are reasonably balanced")
    
    print(f"\nSaved to: {output_file}")
    print(f"{'='*60}")

def main():
    parser = argparse.ArgumentParser(description='Prepare training data from collected episodes')
    parser.add_argument('--normal', type=str, nargs='+', required=True,
                       help='Normal walking CSV files')
    parser.add_argument('--slip', type=str, nargs='+', default=[],
                       help='Slip CSV files (optional)')
    parser.add_argument('--output', type=str, default='data/training_data.csv',
                       help='Output CSV file')
    parser.add_argument('--no-shuffle', action='store_true',
                       help='Do not shuffle the combined dataset')
    
    args = parser.parse_args()
    
    prepare_data(args.normal, args.slip, args.output, shuffle=not args.no_shuffle)

if __name__ == '__main__':
    main()
