/*
 * Raw Piezoelectric Sensor Output
 * Simple program to visualize raw sensor readings
 * 
 * Hardware:
 * - Piezoelectric sensor connected to Analog Pin A0
 * - Optional: LED on pin 13 for visual feedback
 */

const int SENSOR_PIN = A0;
const int LED_PIN = 13;

// Sampling parameters
const int SAMPLE_RATE = 100;  // Samples per second (Hz)
const int SAMPLE_DELAY = 1000 / SAMPLE_RATE;  // Delay in milliseconds

// Buffer for storing samples (optional, for batch output)
const int BUFFER_SIZE = 100;
int sensor_buffer[BUFFER_SIZE];
int buffer_index = 0;

// Output modes
enum OutputMode {
  CONTINUOUS,    // Output each reading immediately
  BATCH          // Collect samples and output in batches
};

OutputMode output_mode = CONTINUOUS;  // Change to BATCH for batch output

void setup() {
  Serial.begin(9600);
  pinMode(LED_PIN, OUTPUT);
  pinMode(SENSOR_PIN, INPUT);
  
  // Initialize buffer
  for (int i = 0; i < BUFFER_SIZE; i++) {
    sensor_buffer[i] = 0;
  }
  
  // Wait for serial connection
  while (!Serial) {
    ; // Wait for serial port to connect
  }
  
  Serial.println("Raw Piezoelectric Sensor Output");
  Serial.println("=================================");
  Serial.print("Sample Rate: ");
  Serial.print(SAMPLE_RATE);
  Serial.println(" Hz");
  Serial.print("Output Mode: ");
  Serial.println(output_mode == CONTINUOUS ? "CONTINUOUS" : "BATCH");
  Serial.println("Ready...\n");
  
  delay(1000);  // Brief delay before starting
}

void loop() {
  if (output_mode == CONTINUOUS) {
    continuousOutput();
  } else {
    batchOutput();
  }
}

void continuousOutput() {
  // Read sensor
  int raw_value = analogRead(SENSOR_PIN);
  
  // Output format: timestamp,raw_value
  // Timestamp in milliseconds since start
  unsigned long timestamp = millis();
  
  Serial.print(timestamp);
  Serial.print(",");
  Serial.println(raw_value);
  
  // Optional: Blink LED when value exceeds threshold
  if (raw_value > 512) {  // Threshold: half of 1023
    digitalWrite(LED_PIN, HIGH);
  } else {
    digitalWrite(LED_PIN, LOW);
  }
  
  delay(SAMPLE_DELAY);
}

void batchOutput() {
  // Collect samples into buffer
  sensor_buffer[buffer_index] = analogRead(SENSOR_PIN);
  buffer_index++;
  
  // When buffer is full, output all samples
  if (buffer_index >= BUFFER_SIZE) {
    Serial.print("BATCH:[");
    for (int i = 0; i < BUFFER_SIZE; i++) {
      Serial.print(sensor_buffer[i]);
      if (i < BUFFER_SIZE - 1) {
        Serial.print(",");
      }
    }
    Serial.print("]");
    Serial.print(" | Timestamp: ");
    Serial.println(millis());
    
    buffer_index = 0;  // Reset buffer
  } else {
    delay(SAMPLE_DELAY);
  }
}
