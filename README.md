# iPhone Motion Data Collector

A SwiftUI iOS application for collecting comprehensive motion sensor data from iPhone devices, specifically designed for the Table Tennis Posture Analysis project. This app captures real-time sensor data and exports it in CSV format for further analysis in the main Python pipeline.

## 📱 Features

### Motion Sensors
- **Accelerometer**: 3-axis linear acceleration (X, Y, Z)
- **Gyroscope**: 3-axis rotation rate (X, Y, Z) 
- **Device Motion**: Orientation data (Pitch, Roll, Yaw)
- **Altimeter**: Relative altitude changes (in centimeters)
- **Pedometer**: Step counting during data collection

### Data Collection
- **High-frequency sampling**: 60Hz data collection rate
- **Real-time display**: Live sensor values with intuitive UI
- **CSV export**: Structured data format compatible with Python analysis
- **Timestamped entries**: Precise timing for each sensor reading

### User Interface
- Clean, modern SwiftUI interface
- Start/Stop logging controls
- Real-time sensor value cards
- One-tap CSV export with native share sheet

## 🏗️ Architecture

### Core Components

#### `ContentView.swift`
- Main UI interface built with SwiftUI
- Real-time sensor data display using `SensorCard` components
- Control buttons for starting/stopping data collection
- Share sheet integration for CSV export

#### `MotionManager.swift`
- **ObservableObject** for reactive UI updates
- Manages all CoreMotion sensors:
  - `CMMotionManager` for accelerometer, gyroscope, and device motion
  - `CMAltimeter` for altitude measurements
  - `CMPedometer` for step counting
- CSV data buffering and file generation
- 60Hz timer-based data collection

#### `ShareSheet.swift`
- UIKit bridge for native iOS share functionality
- Enables sharing CSV files via AirDrop, email, cloud storage, etc.

## 📊 Data Output Format

The app generates CSV files with the following structure:

```csv
Timestamp,AccelX,AccelY,AccelZ,GyroX,GyroY,GyroZ,Pitch,Roll,Yaw,Altitude(cm),Steps
1694781234.567,-0.12,0.98,-0.03,0.02,-0.01,0.05,0.15,-0.08,1.23,125.45,847
```

### Column Descriptions
- **Timestamp**: Unix timestamp (seconds since epoch)
- **AccelX/Y/Z**: Acceleration in g-forces (-1 to 1)
- **GyroX/Y/Z**: Rotation rate in radians per second
- **Pitch**: Device pitch in radians
- **Roll**: Device roll in radians  
- **Yaw**: Device yaw in radians
- **Altitude(cm)**: Relative altitude change in centimeters
- **Steps**: Cumulative step count since logging started

## 🚀 Getting Started

### Prerequisites
- **iOS 14.0+** or later
- **Xcode 13.0+** or later
- iPhone with motion sensors (iPhone 5s or newer)

### Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/pkheria7/TableTennisPostureAnalysis.git
   cd TableTennisPostureAnalysis
   git checkout data_extraction
   ```

2. **Open in Xcode**:
   ```bash
   open TestMotion.xcodeproj
   ```

3. **Configure Project**:
   - Set your development team in project settings
   - Update bundle identifier if needed
   - Ensure deployment target is iOS 14.0+

4. **Add Required Capabilities**:
   Add these entries to `Info.plist`:
   ```xml
   <key>NSMotionUsageDescription</key>
   <string>This app collects motion data for table tennis analysis</string>
   ```

### Building & Running

1. **Build the project**: `Cmd + B`
2. **Run on device**: `Cmd + R` (Physical device recommended for accurate sensor data)

## 📱 Usage

### Data Collection Workflow

1. **Launch the app** on your iPhone
2. **Position the device** as needed for your analysis
3. **Tap START** to begin data collection
   - All sensors activate simultaneously
   - Real-time values display on screen
   - Data logs at 60Hz frequency
4. **Perform your movements** (table tennis strokes, etc.)
5. **Tap STOP** when finished
6. **Tap EXPORT CSV** to share the data file

### Best Practices

- **Device placement**: Consistent mounting/holding for repeatable results
- **Data session length**: Keep sessions reasonable (< 10 minutes) for manageable file sizes
- **Battery consideration**: Motion sensors can drain battery during extended use
- **Storage**: Each minute of logging ≈ 3600 data points ≈ ~200KB file size

## 🔧 Technical Details

### Sensor Specifications
- **Sample Rate**: 60Hz (16.67ms intervals)
- **Accelerometer Range**: ±2g, ±4g, ±8g, or ±16g (device dependent)
- **Gyroscope Range**: ±250°/s to ±2000°/s (device dependent)
- **Altitude Precision**: Relative measurements in cm
- **Step Detection**: Uses built-in pedometer algorithms

### Performance Considerations
- **Memory Usage**: CSV data stored in memory during collection
- **Battery Impact**: Continuous sensor polling requires power management
- **Background Mode**: App pauses collection when backgrounded
- **File Size**: ~3.6KB per second of data collection

### Integration with Python Pipeline

The CSV output is designed to integrate seamlessly with the main analysis pipeline:

```python
import pandas as pd

# Load sensor data
data = pd.read_csv('SensorData.csv')

# Convert timestamp to datetime
data['timestamp'] = pd.to_datetime(data['Timestamp'], unit='s')

# Access sensor channels
accel_data = data[['AccelX', 'AccelY', 'AccelZ']]
gyro_data = data[['GyroX', 'GyroY', 'GyroZ']]
orientation = data[['Pitch', 'Roll', 'Yaw']]
```

## 🤝 Contributing

When adding features or modifications:

1. Maintain the 60Hz sampling rate for consistency
2. Preserve CSV format compatibility
3. Update this README for any new sensors or features
4. Test on multiple device models if possible

## 📝 File Structure

```
TestMotion/
├── ContentView.swift      # Main UI interface
├── MotionManager.swift    # Core sensor management
├── ShareSheet.swift       # iOS share functionality  
├── Info.plist            # App configuration
└── README.md             # This documentation
```

## 🔗 Related

- **Main Project**: Switch to `main` branch for Python analysis pipeline
- **Data Processing**: See main branch for video analysis and ML models
- **Integration**: CSV files from this app work directly with the Python scripts

## 📄 License

Part of the Table Tennis Posture Analysis project. See main branch for license details.