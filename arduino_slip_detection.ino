/*
 * Arduino Uno Slip Detection System
 * Uses decision tree model for real-time slip detection from piezoelectric sensor
 * 
 * Hardware Requirements:
 * - Arduino Uno
 * - Piezoelectric sensor connected to analog pin A0
 * - Optional: LED on pin 13 for slip indication
 */

#include "arduino_model.h"
#include <math.h>
#include <Servo.h>

// Pin configuration
const int SENSOR_PIN = A0;
const int LED_PIN = 13;
const int BAUD_RATE = 9600;

// Servo configuration
Servo servo1;
Servo servo2;
const int SERVO1_PIN = 8;
const int SERVO2_PIN = 9;
const int DEPLOY_1 = 0;   // Swapped - deploy position
const int DEPLOY_2 = 0;   // Swapped - deploy position
const int READY_1 = 90;   // Swapped - ready position
const int READY_2 = 90;   // Swapped - ready position
const int SERVO_DEPLOY_TIME = 500;  // Time to hold deployed position (ms)

// Feature extraction parameters
const int WINDOW_SIZE = 100;  // Number of samples per window
const int SAMPLE_DELAY = 10;  // Delay between samples (ms)
const int SHORT_WINDOW_SIZE = 20;  // Short window for slope calculation

// Output mode: 0 = features only, 1 = features + raw data
const int OUTPUT_MODE = 0;

// Feature storage
float features[N_FEATURES];
float sensor_buffer[WINDOW_SIZE];
int buffer_index = 0;

void setup() {
  Serial.begin(BAUD_RATE);
  pinMode(LED_PIN, OUTPUT);
  pinMode(SENSOR_PIN, INPUT);
  
  // Initialize servos
  servo1.attach(SERVO1_PIN);
  servo2.attach(SERVO2_PIN);
  
  // Start servos in ready position
  servo1.write(READY_1);
  servo2.write(READY_2);
  delay(500);  // Allow servos to reach position
  
  // Initialize buffer
  for (int i = 0; i < WINDOW_SIZE; i++) {
    sensor_buffer[i] = 0.0;
  }
  
  Serial.println("Slip Detection System Initialized");
  Serial.print("Model: ");
  Serial.print(N_NODES);
  Serial.println(" nodes");
  Serial.print("Features: ");
  Serial.println(N_FEATURES);
  Serial.println("Servos initialized in READY position");
  Serial.println("Ready for detection...\n");
}

void loop() {
  // Collect sensor readings
  collectSensorData();
  
  // Extract features from sensor window
  extractFeatures();
  
  // Make prediction
  int prediction = predict_slip(features);
  float probability = predict_slip_probability(features);
  
  // Output results
  printResults(prediction, probability);
  
  // Control LED
  digitalWrite(LED_PIN, prediction == 1 ? HIGH : LOW);
  
  // Control servos based on slip detection
  if (prediction == 1) {
    // Slip detected - deploy servos
    servo1.write(DEPLOY_1);
    servo2.write(DEPLOY_2);
    delay(SERVO_DEPLOY_TIME);
    
    // Retract servos back to ready position
    servo1.write(READY_1);
    servo2.write(READY_2);
  } else {
    // No slip - ensure servos are in ready position
    servo1.write(READY_1);
    servo2.write(READY_2);
  }
  
  delay(100);  // Main loop delay
}

void collectSensorData() {
  // Collect a window of sensor readings
  for (int i = 0; i < WINDOW_SIZE; i++) {
    int raw_value = analogRead(SENSOR_PIN);
    sensor_buffer[i] = (float)raw_value / 1023.0;  // Normalize to [0, 1]
    delay(SAMPLE_DELAY);
  }
}

void extractFeatures() {
  // Calculate mean first (needed for multiple features)
  float mean = 0.0;
  for (int i = 0; i < WINDOW_SIZE; i++) {
    mean += sensor_buffer[i];
  }
  mean /= WINDOW_SIZE;
  
  // Feature 0: Peak amplitude
  float peak = 0.0;
  for (int i = 0; i < WINDOW_SIZE; i++) {
    float diff = sensor_buffer[i] - 0.5;  // Center around 0
    float abs_val = (diff < 0) ? -diff : diff;  // Manual abs for float
    if (abs_val > peak) {
      peak = abs_val;
    }
  }
  features[0] = peak * 2.0;  // Scale to [0, 1]
  
  // Feature 1: RMS value
  float sum_sq = 0.0;
  for (int i = 0; i < WINDOW_SIZE; i++) {
    float diff = sensor_buffer[i] - mean;
    sum_sq += diff * diff;
  }
  features[1] = sqrt(sum_sq / WINDOW_SIZE);
  
  // Feature 2: Frequency domain energy (simplified)
  // Using variance as proxy for frequency energy
  features[2] = sum_sq / WINDOW_SIZE;
  
  // Feature 3: Signal variance
  features[3] = sum_sq / WINDOW_SIZE;
  
  // Feature 4: Zero crossing rate
  int zero_crossings = 0;
  for (int i = 1; i < WINDOW_SIZE; i++) {
    if ((sensor_buffer[i-1] - mean) * (sensor_buffer[i] - mean) < 0) {
      zero_crossings++;
    }
  }
  features[4] = (float)zero_crossings / WINDOW_SIZE;
  
  // Feature 5: Signal range (max - min)
  float min_val = sensor_buffer[0];
  float max_val = sensor_buffer[0];
  for (int i = 1; i < WINDOW_SIZE; i++) {
    if (sensor_buffer[i] < min_val) min_val = sensor_buffer[i];
    if (sensor_buffer[i] > max_val) max_val = sensor_buffer[i];
  }
  features[5] = max_val - min_val;
  
  // Feature 6: Mean Absolute Value (MAV)
  float sum_abs = 0.0;
  for (int i = 0; i < WINDOW_SIZE; i++) {
    float diff = sensor_buffer[i] - mean;
    sum_abs += (diff < 0) ? -diff : diff;  // Manual abs
  }
  features[6] = sum_abs / WINDOW_SIZE;
  
  // Feature 7: Short-window slope / envelope change
  // Calculate slope as difference between first and last short windows
  float first_window_mean = 0.0;
  float last_window_mean = 0.0;
  int short_window_start = WINDOW_SIZE - SHORT_WINDOW_SIZE;
  
  for (int i = 0; i < SHORT_WINDOW_SIZE; i++) {
    first_window_mean += sensor_buffer[i];
    last_window_mean += sensor_buffer[short_window_start + i];
  }
  first_window_mean /= SHORT_WINDOW_SIZE;
  last_window_mean /= SHORT_WINDOW_SIZE;
  
  // Slope as normalized difference
  features[7] = (last_window_mean - first_window_mean);
  // Normalize to [0, 1] range (assuming max change of 1.0)
  features[7] = (features[7] + 1.0) / 2.0;  // Shift and scale
  
  // Normalize features to [0, 1] range
  // Adjust these based on your sensor characteristics
  features[0] = constrain(features[0], 0.0, 1.0);
  features[1] = constrain(features[1] * 2.0, 0.0, 1.0);
  features[2] = constrain(features[2] * 5.0, 0.0, 1.0);
  features[3] = constrain(features[3] * 5.0, 0.0, 1.0);
  features[4] = constrain(features[4], 0.0, 1.0);
  features[5] = constrain(features[5], 0.0, 1.0);  // Range already [0, 1]
  features[6] = constrain(features[6] * 2.0, 0.0, 1.0);  // MAV scaling
  features[7] = constrain(features[7], 0.0, 1.0);  // Slope already normalized
}

void printResults(int prediction, float probability) {
  if (OUTPUT_MODE == 1) {
    // Output raw sensor data first
    Serial.print("RAW: [");
    for (int i = 0; i < WINDOW_SIZE; i++) {
      Serial.print((int)(sensor_buffer[i] * 1023.0));
      if (i < WINDOW_SIZE - 1) Serial.print(", ");
    }
    Serial.print("] | ");
  }
  
  Serial.print("Features: [");
  for (int i = 0; i < N_FEATURES; i++) {
    Serial.print(features[i], 3);
    if (i < N_FEATURES - 1) Serial.print(", ");
  }
  Serial.print("] | ");
  
  Serial.print("Prediction: ");
  Serial.print(prediction == 1 ? "SLIP" : "NO_SLIP");
  Serial.print(" | Probability: ");
  Serial.print(probability, 3);
  Serial.println();
}
