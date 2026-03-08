"""
Test trained model on new data
"""

import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import argparse

def test_model(model_path, test_data_path):
    """Test trained model on test data"""
    
    # Load model
    print(f"Loading model from {model_path}...")
    model = joblib.load(model_path)
    
    # Load test data
    print(f"Loading test data from {test_data_path}...")
    df = pd.read_csv(test_data_path)
    
    feature_names = [col for col in df.columns if col != 'label']
    X_test = df[feature_names].values
    y_test = df['label'].values
    
    print(f"Test set: {len(X_test)} samples")
    print(f"Features: {feature_names}\n")
    
    # Make predictions
    print("Making predictions...")
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    # Evaluate
    accuracy = accuracy_score(y_test, y_pred)
    print(f"\nTest Accuracy: {accuracy:.4f}")
    
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred))
    
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))
    
    # Show some example predictions
    print("\nSample Predictions:")
    print("Index | True Label | Predicted | Probability")
    print("-" * 50)
    for i in range(min(10, len(X_test))):
        print(f"{i:5d} | {y_test[i]:10d} | {y_pred[i]:9d} | {y_pred_proba[i]:.4f}")
    
    return accuracy, y_pred, y_pred_proba


def main():
    parser = argparse.ArgumentParser(description='Test trained slip detection model')
    parser.add_argument('--model', type=str, default='model.pkl',
                       help='Path to trained model')
    parser.add_argument('--data', type=str, default='data/training_data.csv',
                       help='Path to test data CSV')
    
    args = parser.parse_args()
    
    test_model(args.model, args.data)


if __name__ == '__main__':
    main()
