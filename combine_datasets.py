"""
Combine multiple collected datasets into a single training dataset
"""

import pandas as pd
import argparse
import os

def combine_datasets(input_files, output_file, shuffle=True):
    """
    Combine multiple CSV files into one training dataset
    
    Args:
        input_files: List of input CSV file paths
        output_file: Output CSV file path
        shuffle: Whether to shuffle the combined dataset
    """
    dataframes = []
    
    for file_path in input_files:
        if not os.path.exists(file_path):
            print(f"Warning: File not found: {file_path}")
            continue
        
        print(f"Loading {file_path}...")
        df = pd.read_csv(file_path)
        print(f"  Loaded {len(df)} samples")
        dataframes.append(df)
    
    if len(dataframes) == 0:
        print("Error: No valid files found!")
        return
    
    # Combine all dataframes
    print("\nCombining datasets...")
    combined = pd.concat(dataframes, ignore_index=True)
    
    # Ensure label column exists
    if 'label' not in combined.columns:
        print("Warning: No 'label' column found. Creating from episode_type...")
        if 'episode_type' in combined.columns:
            combined['label'] = combined['episode_type'].map({'normal': 0, 'slip': 1})
        else:
            print("Error: Cannot determine labels!")
            return
    
    # Remove rows without labels
    before = len(combined)
    combined = combined[combined['label'].notna()]
    after = len(combined)
    
    if before != after:
        print(f"Removed {before - after} unlabeled samples")
    
    # Shuffle if requested
    if shuffle:
        print("Shuffling dataset...")
        combined = combined.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Save
    combined.to_csv(output_file, index=False)
    
    # Statistics
    print(f"\n{'='*60}")
    print(f"Combined Dataset Summary:")
    print(f"  Total samples: {len(combined)}")
    print(f"  Normal (0): {len(combined[combined['label'] == 0])}")
    print(f"  Slip (1): {len(combined[combined['label'] == 1])}")
    print(f"\nSaved to: {output_file}")
    print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(description='Combine multiple datasets')
    parser.add_argument('--inputs', type=str, nargs='+', required=True,
                       help='Input CSV files to combine')
    parser.add_argument('--output', type=str, default='data/training_data.csv',
                       help='Output CSV file')
    parser.add_argument('--no-shuffle', action='store_true',
                       help='Do not shuffle the combined dataset')
    
    args = parser.parse_args()
    
    import os
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    combine_datasets(args.inputs, args.output, shuffle=not args.no_shuffle)


if __name__ == '__main__':
    main()
