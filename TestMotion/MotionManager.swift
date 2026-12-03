//
//  MotionManager.swift
//  TestMotion
//
//  Created by Prajwal T A on 03/09/25.
//

import Foundation
import CoreMotion

class MotionManager: ObservableObject {
    private let motion = CMMotionManager()
    private let altimeter = CMAltimeter()
    private let pedometer = CMPedometer()
    private var timer: Timer?

    // Published sensor data for UI updates
    @Published var accelX: Double = 0
    @Published var accelY: Double = 0
    @Published var accelZ: Double = 0
    
    @Published var gyroX: Double = 0
    @Published var gyroY: Double = 0
    @Published var gyroZ: Double = 0
    
    @Published var pitch: Double = 0
    @Published var roll: Double = 0
    @Published var yaw: Double = 0
    
    @Published var altitude: Double = 0   // in cm
    @Published var steps: Int = 0

    private var isLogging = false
    
    // CSV text buffer
    private var csvText = "Timestamp,AccelX,AccelY,AccelZ,GyroX,GyroY,GyroZ,Pitch,Roll,Yaw,Altitude(cm),Steps\n"

    func startLogging() {
        isLogging = true
        csvText = "Timestamp,AccelX,AccelY,AccelZ,GyroX,GyroY,GyroZ,Pitch,Roll,Yaw,Altitude(cm),Steps\n" // reset

        // Accelerometer & Gyroscope
        if motion.isAccelerometerAvailable { motion.startAccelerometerUpdates() }
        if motion.isGyroAvailable { motion.startGyroUpdates() }
        if motion.isDeviceMotionAvailable { motion.startDeviceMotionUpdates() }

        // Poll sensor data at 60 Hz
        timer = Timer.scheduledTimer(withTimeInterval: 1.0/60.0, repeats: true) { _ in
            self.updateMotionData()
        }

        // Altimeter
        if CMAltimeter.isRelativeAltitudeAvailable() {
            altimeter.startRelativeAltitudeUpdates(to: .main) { data, _ in
                if let alt = data?.relativeAltitude {
                    self.altitude = alt.doubleValue * 100 // meters → cm
                }
            }
        }

        // Pedometer
        if CMPedometer.isStepCountingAvailable() {
            pedometer.startUpdates(from: Date()) { data, _ in
                if let steps = data?.numberOfSteps {
                    DispatchQueue.main.async {
                        self.steps = steps.intValue
                    }
                }
            }
        }
    }

    func stopLogging() {
        isLogging = false
        timer?.invalidate()
        motion.stopAccelerometerUpdates()
        motion.stopGyroUpdates()
        motion.stopDeviceMotionUpdates()
        altimeter.stopRelativeAltitudeUpdates()
        pedometer.stopUpdates()
        print("⏹️ Logging stopped. Data is in memory and ready for export.")
    }

    private func updateMotionData() {
        if let data = motion.accelerometerData {
            accelX = data.acceleration.x
            accelY = data.acceleration.y
            accelZ = data.acceleration.z
        }
        if let data = motion.gyroData {
            gyroX = data.rotationRate.x
            gyroY = data.rotationRate.y
            gyroZ = data.rotationRate.z
        }
        if let data = motion.deviceMotion {
            pitch = data.attitude.pitch
            roll = data.attitude.roll
            yaw = data.attitude.yaw
        }

        guard isLogging else { return }
        
        // Timestamp
        let timestamp = Date().timeIntervalSince1970

        // CSV row
        let row = "\(timestamp),\(accelX),\(accelY),\(accelZ),\(gyroX),\(gyroY),\(gyroZ),\(pitch),\(roll),\(yaw),\(altitude),\(steps)\n"
        csvText.append(row)

        // Debug print
        print(row)
    }

    // Save CSV to Documents folder for sharing
    func getLogFileURL() -> URL? {
        let fileName = "SensorData.csv"
        if let docsDir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first {
            let fileURL = docsDir.appendingPathComponent(fileName)
            do {
                try csvText.write(to: fileURL, atomically: true, encoding: .utf8)
                print("✅ CSV ready for export at \(fileURL)")
                return fileURL
            } catch {
                print("❌ Error writing CSV: \(error)")
                return nil
            }
        }
        return nil
    }
}
