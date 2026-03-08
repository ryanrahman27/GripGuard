"""
Collect and save sensor data from Arduino for training dataset creation
Useful for labeling your own dataset
"""

import serial
import serial.tools.list_ports
import csv
import argparse
import re
from datetime import datetime
import time

def parse_serial_line(line):
    """Parse a line from serial output"""
    try:
        # Extract raw data if available
        raw_data = None
        raw_match = re.search(r'RAW:\s*\[(.*?)\]', line)
        if raw_match:
            raw_str = raw_match.group(1)
            raw_data = [int(x.strip()) for x in raw_str.split(',')]
        
        # Extract features
        features_match = re.search(r'Features:\s*\[(.*?)\]', line)
        if features_match:
            features_str = features_match.group(1)
            features = [float(x.strip()) for x in features_str.split(',')]
        else:
            return None
        
        # Extract prediction
        pred_match = re.search(r'Prediction:\s*(SLIP|NO_SLIP)', line)
        prediction = 1 if (pred_match and pred_match.group(1) == 'SLIP') else 0
        
        # Extract probability
        prob_match = re.search(r'Probability:\s*([\d.]+)', line)
        probability = float(prob_match.group(1)) if prob_match else 0.0
        
        return {
            'raw_data': raw_data,
            'features': features,
            'prediction': prediction,
            'probability': probability,
            'timestamp': datetime.now().isoformat()
        }
    except Exception as e:
        print(f"Error parsing line: {e}")
        return None

def collect_data(port, baud_rate, output_file, duration=None, max_samples=None):
    """
    Collect sensor data from Arduino
    
    Args:
        port: Serial port
        baud_rate: Baud rate
        output_file: Output CSV file path
        duration: Duration in seconds (None = until interrupted)
        max_samples: Maximum number of samples (None = unlimited)
    """
    try:
        ser = serial.Serial(port, baud_rate, timeout=1)
        print(f"Connected to {port} at {baud_rate} baud")
        print(f"Collecting data... (Press Ctrl+C to stop)")
        if duration:
            print(f"Will collect for {duration} seconds")
        if max_samples:
            print(f"Will collect up to {max_samples} samples")
    except serial.SerialException as e:
        print(f"Error connecting to serial port: {e}")
        print("\nAvailable ports:")
        for p in serial.tools.list_ports.comports():
            print(f"  - {p.device}: {p.description}")
        return
    
    samples = []
    start_time = time.time()
    sample_count = 0
    
    try:
        while True:
            # Check duration limit
            if duration and (time.time() - start_time) >= duration:
                break
            
            # Check sample limit
            if max_samples and sample_count >= max_samples:
                break
            
            if ser.in_waiting:
                line = ser.readline().decode('utf-8', errors='ignore').strip()
                
                if line and 'Features:' in line:
                    data = parse_serial_line(line)
                    if data:
                        samples.append(data)
                        sample_count += 1
                        
                        if sample_count % 10 == 0:
                            print(f"Collected {sample_count} samples...")
                        
    except KeyboardInterrupt:
        print("\nCollection stopped by user")
    finally:
        ser.close()
        print(f"\nTotal samples collected: {len(samples)}")
    
    # Save to CSV
    if len(samples) == 0:
        print("No data collected!")
        return
    
    # Determine if we have raw data
    has_raw = samples[0]['raw_data'] is not None
    n_features = len(samples[0]['features'])
    
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        
        # Write header
        header = []
        if has_raw:
            header.extend([f'raw_{i}' for i in range(len(samples[0]['raw_data']))])
        header.extend([f'feature_{i}' for i in range(n_features)])
        header.extend(['prediction', 'probability', 'timestamp'])
        writer.writerow(header)
        
        # Write data
        for sample in samples:
            row = []
            if has_raw:
                row.extend(sample['raw_data'])
            row.extend(sample['features'])
            row.extend([sample['prediction'], sample['probability'], sample['timestamp']])
            writer.writerow(row)
    
    print(f"Data saved to {output_file}")
    print(f"Columns: {len(header)}")
    print(f"Rows: {len(samples)}")
    
    # Print statistics
    slip_count = sum(1 for s in samples if s['prediction'] == 1)
    print(f"\nStatistics:")
    print(f"  Slip predictions: {slip_count}")
    print(f"  No-slip predictions: {len(samples) - slip_count}")

def main():
    parser = argparse.ArgumentParser(description='Collect sensor data from Arduino for dataset creation')
    parser.add_argument('--port', type=str, default='COM3',
                       help='Serial port (e.g., COM3 on Windows, /dev/ttyUSB0 on Linux)')
    parser.add_argument('--baud', type=int, default=9600,
                       help='Baud rate (default: 9600)')
    parser.add_argument('--output', type=str, default='data/collected_data.csv',
                       help='Output CSV file path')
    parser.add_argument('--duration', type=int, default=None,
                       help='Collection duration in seconds (default: until interrupted)')
    parser.add_argument('--max-samples', type=int, default=None,
                       help='Maximum number of samples to collect')
    
    args = parser.parse_args()
    
    import os
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    collect_data(args.port, args.baud, args.output, args.duration, args.max_samples)

if __name__ == '__main__':
    main()
