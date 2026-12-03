//
//  ContentView.swift
//  TestMotion
//
//  Created by Prajwal T A on 03/09/25.
//

import SwiftUI

struct ContentView: View {
    @StateObject private var motionManager = MotionManager()
    @State private var showShareSheet = false
    
    var body: some View {
        VStack {
            ScrollView {
                VStack(spacing: 16) {
                    
                    SensorCard(title: "Accelerometer", values: [
                        "X = \(String(format: "%.2f", motionManager.accelX))",
                        "Y = \(String(format: "%.2f", motionManager.accelY))",
                        "Z = \(String(format: "%.2f", motionManager.accelZ))"
                    ])

                    SensorCard(title: "Gyroscope", values: [
                        "X = \(String(format: "%.2f", motionManager.gyroX))",
                        "Y = \(String(format: "%.2f", motionManager.gyroY))",
                        "Z = \(String(format: "%.2f", motionManager.gyroZ))"
                    ])

                    SensorCard(title: "Orientation", values: [
                        "Pitch = \(String(format: "%.2f", motionManager.pitch))",
                        "Roll = \(String(format: "%.2f", motionManager.roll))",
                        "Yaw = \(String(format: "%.2f", motionManager.yaw))"
                    ])

                    SensorCard(title: "Altimeter", values: [
                        "\(String(format: "%.2f", motionManager.altitude)) cm"
                    ])
                    
                    SensorCard(title: "Steps", values: [
                        "\(motionManager.steps)"
                    ])
                }
                .padding()
            }
            
            // Buttons
            HStack(spacing: 16) {
                Button(action: { motionManager.startLogging() }) {
                    Label("START", systemImage: "play.fill")
                        .padding()
                        .frame(maxWidth: .infinity)
                        .background(Color.green.opacity(0.9))
                        .foregroundColor(.white)
                        .cornerRadius(10)
                }
                
                Button(action: { motionManager.stopLogging() }) {
                    Label("STOP", systemImage: "stop.fill")
                        .padding()
                        .frame(maxWidth: .infinity)
                        .background(Color.red.opacity(0.9))
                        .foregroundColor(.white)
                        .cornerRadius(10)
                }
            }
            .padding(.horizontal)
            
            Button(action: { showShareSheet = true }) {
                Label("EXPORT CSV", systemImage: "square.and.arrow.up")
                    .padding()
                    .frame(maxWidth: .infinity)
                    .background(Color.blue.opacity(0.9))
                    .foregroundColor(.white)
                    .cornerRadius(10)
            }
            .padding()
            .sheet(isPresented: $showShareSheet) {
                if let fileURL = motionManager.getLogFileURL() {
                    ShareSheet(activityItems: [fileURL])
                }
            }
        }
    }
}

// MARK: - Reusable Sensor Card
struct SensorCard: View {
    let title: String
    let values: [String]
    
    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(title)
                .font(.headline)
                .foregroundColor(.blue)
            ForEach(values, id: \.self) { value in
                Text(value).font(.subheadline)
            }
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(.secondarySystemBackground))
        .cornerRadius(12)
        .shadow(radius: 1)
    }
}


