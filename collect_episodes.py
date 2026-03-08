"""
Enhanced data collection script for episode-based collection
Makes it easier to mark and label episodes during collection
"""

import serial
import serial.tools.list_ports
import csv
import argparse
import re
from datetime import datetime
import time
import sys
import threading

class EpisodeCollector:
    def __init__(self, port, baud_rate, output_file):
        self.port = port
        self.baud_rate = baud_rate
        self.output_file = output_file
        self.serial_conn = None
        self.samples = []
        self.current_episode = None
        self.episode_count = 0
        self.running = True
        
    def connect(self):
        """Connect to Arduino"""
        try:
            self.serial_conn = serial.Serial(self.port, self.baud_rate, timeout=1)
            print(f"✓ Connected to {self.port} at {self.baud_rate} baud")
            return True
        except serial.SerialException as e:
            print(f"✗ Error connecting: {e}")
            print("\nAvailable ports:")
            for p in serial.tools.list_ports.comports():
                print(f"  - {p.device}: {p.description}")
            return False
    
    def parse_line(self, line):
        """Parse serial line"""
        try:
            # Extract raw data if available
            raw_data = None
            raw_match = re.search(r'RAW:\s*\[(.*?)\]', line)
            if raw_match:
                raw_str = raw_match.group(1)
                raw_data = [int(x.strip()) for x in raw_str.split(',')]
            
            # Extract features
            features_match = re.search(r'Features:\s*\[(.*?)\]', line)
            if not features_match:
                return None
            features_str = features_match.group(1)
            features = [float(x.strip()) for x in features_str.split(',')]
            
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
            return None
    
    def keyboard_listener(self):
        """Listen for keyboard input to mark episodes"""
        print("\n" + "="*60)
        print("EPISODE MARKING:")
        print("  Press ENTER to mark start of episode")
        print("  Type 'n' + ENTER for NORMAL episode")
        print("  Type 's' + ENTER for SLIP episode")
        print("  Type 'q' + ENTER to quit")
        print("="*60 + "\n")
        
        while self.running:
            try:
                user_input = input().strip().lower()
                
                if user_input == 'q':
                    print("\nStopping collection...")
                    self.running = False
                    break
                elif user_input == 'n':
                    self.start_episode('normal', 0)
                elif user_input == 's':
                    self.start_episode('slip', 1)
                elif user_input == '':
                    # Just mark episode boundary
                    if self.current_episode:
                        self.end_episode()
                    else:
                        print("No active episode. Type 'n' for normal or 's' for slip first.")
            except (EOFError, KeyboardInterrupt):
                self.running = False
                break
    
    def start_episode(self, episode_type, label):
        """Start a new episode"""
        if self.current_episode:
            self.end_episode()
        
        self.episode_count += 1
        self.current_episode = {
            'type': episode_type,
            'label': label,
            'start_time': datetime.now(),
            'samples': []
        }
        print(f"\n▶ Episode {self.episode_count} started: {episode_type.upper()}")
        print("   (Press ENTER when episode ends, or 'n'/'s' for next episode)")
    
    def end_episode(self):
        """End current episode"""
        if self.current_episode:
            duration = (datetime.now() - self.current_episode['start_time']).total_seconds()
            sample_count = len(self.current_episode['samples'])
            print(f"◼ Episode {self.episode_count} ended: {self.current_episode['type']} "
                  f"({sample_count} samples, {duration:.1f}s)")
            self.current_episode = None
    
    def collect(self):
        """Main collection loop"""
        if not self.connect():
            return
        
        # Start keyboard listener in separate thread
        keyboard_thread = threading.Thread(target=self.keyboard_listener, daemon=True)
        keyboard_thread.start()
        
        print("\nWaiting for data from Arduino...")
        print("Start by typing 'n' for normal episode or 's' for slip episode\n")
        
        sample_count = 0
        
        try:
            while self.running:
                if self.serial_conn and self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                    
                    if line and 'Features:' in line:
                        data = self.parse_line(line)
                        if data:
                            sample_count += 1
                            
                            # Add episode label if active
                            if self.current_episode:
                                data['episode_id'] = self.episode_count
                                data['episode_type'] = self.current_episode['type']
                                data['label'] = self.current_episode['label']
                                self.current_episode['samples'].append(data)
                            else:
                                data['episode_id'] = None
                                data['episode_type'] = None
                                data['label'] = None
                            
                            self.samples.append(data)
                            
                            if sample_count % 10 == 0:
                                print(f"  Collected {sample_count} samples...", end='\r')
                else:
                    time.sleep(0.01)
        
        except KeyboardInterrupt:
            print("\n\nCollection interrupted by user")
        finally:
            self.running = False
            if self.current_episode:
                self.end_episode()
            
            if self.serial_conn:
                self.serial_conn.close()
            
            self.save_data()
    
    def save_data(self):
        """Save collected data to CSV"""
        if len(self.samples) == 0:
            print("\nNo data collected!")
            return
        
        # Determine columns
        has_raw = self.samples[0]['raw_data'] is not None
        n_features = len(self.samples[0]['features'])
        
        with open(self.output_file, 'w', newline='') as f:
            writer = csv.writer(f)
            
            # Write header
            header = []
            if has_raw:
                header.extend([f'raw_{i}' for i in range(len(self.samples[0]['raw_data']))])
            header.extend([f'feature_{i}' for i in range(n_features)])
            header.extend(['prediction', 'probability', 'episode_id', 'episode_type', 'label', 'timestamp'])
            writer.writerow(header)
            
            # Write data
            for sample in self.samples:
                row = []
                if has_raw:
                    row.extend(sample['raw_data'] if sample['raw_data'] else [])
                row.extend(sample['features'])
                row.extend([
                    sample['prediction'],
                    sample['probability'],
                    sample.get('episode_id', ''),
                    sample.get('episode_type', ''),
                    sample.get('label', ''),
                    sample['timestamp']
                ])
                writer.writerow(row)
        
        # Statistics
        labeled_samples = [s for s in self.samples if s.get('label') is not None]
        normal_samples = [s for s in labeled_samples if s.get('label') == 0]
        slip_samples = [s for s in labeled_samples if s.get('label') == 1]
        
        print(f"\n{'='*60}")
        print(f"Collection Summary:")
        print(f"  Total samples: {len(self.samples)}")
        print(f"  Labeled samples: {len(labeled_samples)}")
        print(f"  Normal episodes: {len(normal_samples)} samples")
        print(f"  Slip episodes: {len(slip_samples)} samples")
        print(f"  Episodes collected: {self.episode_count}")
        print(f"\nData saved to: {self.output_file}")
        print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(description='Collect sensor data with episode marking')
    parser.add_argument('--port', type=str, default='COM3', help='Serial port')
    parser.add_argument('--baud', type=int, default=9600, help='Baud rate')
    parser.add_argument('--output', type=str, default='data/collected_episodes.csv',
                       help='Output CSV file')
    
    args = parser.parse_args()
    
    import os
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    
    collector = EpisodeCollector(args.port, args.baud, args.output)
    collector.collect()


if __name__ == '__main__':
    main()
