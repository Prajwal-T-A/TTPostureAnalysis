// File: PosturePage.tsx
// ✅ FIX: Restores the full UI including the live video feed.
// ✅ FIX: Correctly reads the model type from the URL and sends it to the backend.

import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Upload, Play, CheckCircle, XCircle, Camera, Brain, ArrowRight, FileText, Download } from "lucide-react";
import { useNavigate, useLocation } from "react-router-dom"; // Import useLocation
import ChatWidget from "./components/ChatWidget";
import CoachingInsights from "./components/CoachingInsights";
import bgImage from "./images/background.jpg";

const DETECT_FRAME_URL = "http://localhost:5001/posture/detect_frame";
const SAVE_RECORDING_URL = "http://localhost:5001/posture/save_recording";
const PREDICT_URL = "http://localhost:5001/posture/predict";

type DetectionStatus = "idle" | "detecting" | "gesture_found" | "recording" | "finished" | "error";

interface AnalysisResult {
  prediction: string;
  confidence: string;
  drill_recommendations?: Array<{
    type: string;
    title: string;
    description: string;
    difficulty: string;
    duration: string;
  }>;
  comprehensive_report?: {
    report_id?: string;
    analysis_summary?: {
      prediction: string;
      confidence: number;
      confidence_level: string;
      overall_assessment: string;
    };
    detailed_insights?: Array<{
      title?: string;
      insight?: string;
      description?: string;
      details?: string;
    }>;
    performance_metrics?: Array<{
      metric_name?: string;
      name?: string;
      value?: string;
      current_value?: string;
      unit?: string;
      description?: string;
      trend?: string;
    }>;
    improvement_areas?: Array<{
      area?: string;
      title?: string;
      priority?: string;
      description?: string;
      recommendation?: string;
    }>;
    technical_analysis?: Record<string, unknown>;
    charts?: Array<{
      title?: string;
      type?: string;
      description?: string;
    }>;
    summary?: string;
  };
  immediate_feedback?: {
    overall_assessment?: string;
    confidence_level?: string;
    key_recommendations?: string[];
    next_steps?: string[];
  };
  session_id?: string;
  analysis_timestamp?: string;
  report_available?: boolean;
}

export default function PostureAnalyzer() {
  const navigate = useNavigate();
  const [csv, setCsv] = useState<File | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [result, setResult] = useState<{ prediction: string; confidence: string } | null>(null);
  const [fullAnalysisResult, setFullAnalysisResult] = useState<AnalysisResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showCsv, setShowCsv] = useState(false);
  const [recordedVideoFilename, setRecordedVideoFilename] = useState<string | null>(null);
  const [detectionStatus, setDetectionStatus] = useState<DetectionStatus>("idle");
  const [detectionMessage, setDetectionMessage] = useState("");
  const [countdown, setCountdown] = useState(5);
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [isGeneratingReport, setIsGeneratingReport] = useState(false);
  
  const [modelType, setModelType] = useState<string>('');
  const location = useLocation();

  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const cancelledRef = useRef<boolean>(false);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const modelFromUrl = params.get('model');
    if (modelFromUrl) {
      setModelType(modelFromUrl);
      console.log(`✅ Model type set from URL: ${modelFromUrl}`);
    } else {
      console.warn('⚠️ No model type found in URL, will use backend default.');
    }
  }, [location.search]);

  useEffect(() => {
    let timer: NodeJS.Timeout;
    if (detectionStatus === "recording") {
      setCountdown(5);
      timer = setInterval(() => {
        setCountdown((prev) => (prev <= 1 ? 0 : prev - 1));
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [detectionStatus]);
  
  const initCamera = async (): Promise<MediaStream | null> => {
    try {
      if (streamRef.current && streamRef.current.getVideoTracks().some(t => t.readyState === "live")) {
        if (videoRef.current && !videoRef.current.srcObject) {
          videoRef.current.srcObject = streamRef.current;
        }
        return streamRef.current;
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 } }
      });
      streamRef.current = stream;
      if (videoRef.current) videoRef.current.srcObject = stream;
      return stream;
    } catch (err) {
      setError("Failed to access camera: " + (err as Error).message);
      return null;
    }
  };

  useEffect(() => {
    cancelledRef.current = false;
    initCamera();

    return () => {
      cancelledRef.current = true;
      if (streamRef.current) {
        streamRef.current.getTracks().forEach(track => track.stop());
        streamRef.current = null;
      }
    };
  }, []);

  const captureFrameBlob = (video: HTMLVideoElement): Promise<Blob | null> => {
    if (!canvasRef.current) {
      canvasRef.current = document.createElement("canvas");
    }
    const canvas = canvasRef.current;
    const width = video.videoWidth || 640;
    const height = video.videoHeight || 480;
    canvas.width = 640;
    canvas.height = Math.round((height / width) * 640) || 480;
    const ctx = canvas.getContext("2d");
    if (!ctx) return Promise.resolve(null);
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
    return new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.8));
  };

  const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

  const startDetection = async () => {
    setError(null); setResult(null); setCsv(null); setShowCsv(false);

    const stream = await initCamera();
    const video = videoRef.current;
    if (!stream || !video) {
      setDetectionStatus("error");
      return;
    }

    // Wait briefly for video metadata if camera just started
    if (video.readyState < 2) {
      for (let i = 0; i < 20; i++) {
        if (video.readyState >= 2) break;
        await sleep(50);
      }
    }
    if (video.readyState < 2) {
      setError("Camera feed is not ready yet. Please check browser camera permissions and try again.");
      setDetectionStatus("error");
      return;
    }

    cancelledRef.current = false;
    setDetectionStatus("detecting");
    const detectionTimeoutMs = 30000;
    const startTime = Date.now();
    let gestureFound = false;

    try {
      while (Date.now() - startTime < detectionTimeoutMs) {
        if (cancelledRef.current) return;
        const remaining = Math.max(0, Math.ceil((detectionTimeoutMs - (Date.now() - startTime)) / 1000));
        setDetectionMessage(`Show open palm to camera... (${remaining}s remaining)`);

        const blob = await captureFrameBlob(video);
        if (blob) {
          const fd = new FormData();
          fd.append("frame", blob, "frame.jpg");
          const res = await fetch(DETECT_FRAME_URL, { method: "POST", body: fd });
          const data = await res.json();
          if (!res.ok) {
            throw new Error(data.error || "Gesture detection failed on server.");
          }
          if (data.gesture_found) {
            gestureFound = true;
            break;
          }
        }

        await sleep(150);
      }

      if (cancelledRef.current) return;

      if (!gestureFound) {
        setError("Gesture not detected. Please ensure good lighting and hold your palm steady with all 5 fingers visible.");
        setDetectionStatus("error");
        return;
      }

      setDetectionStatus("gesture_found");
      setDetectionMessage("Get Ready...");
      await sleep(2000);
      if (cancelledRef.current) return;

      setDetectionStatus("recording");
      setDetectionMessage("Recording...");

      const recordStartTime = Date.now() / 1000;
      const recordedFrames: Blob[] = [];
      const recordDurationMs = 5000;
      const recordStartMs = Date.now();

      while (Date.now() - recordStartMs < recordDurationMs) {
        if (cancelledRef.current) return;
        const frameStart = Date.now();
        const blob = await captureFrameBlob(video);
        if (blob) recordedFrames.push(blob);
        const elapsed = Date.now() - frameStart;
        if (elapsed < 80) {
          await sleep(80 - elapsed);
        }
      }
      const recordEndTime = Date.now() / 1000;

      if (cancelledRef.current) return;
      if (recordedFrames.length === 0) {
        throw new Error("Could not capture frames from webcam.");
      }

      setDetectionMessage("Saving recording...");
      const saveFd = new FormData();
      recordedFrames.forEach((frameBlob, idx) => {
        saveFd.append("frames", frameBlob, `frame_${String(idx).padStart(4, "0")}.jpg`);
      });
      saveFd.append("start_timestamp", String(recordStartTime));
      saveFd.append("end_timestamp", String(recordEndTime));

      const saveRes = await fetch(SAVE_RECORDING_URL, { method: "POST", body: saveFd });
      const saveData = await saveRes.json();
      if (!saveRes.ok) {
        throw new Error(saveData.error || "Failed to save recorded video.");
      }

      setRecordedVideoFilename(saveData.video_filename);
      setDetectionStatus("finished");
      setShowCsv(true);
    } catch (err) {
      if (cancelledRef.current) return;
      setError(err instanceof Error ? err.message : "Connection to server lost during detection.");
      setDetectionStatus("error");
    }
  };

  const analyze = async () => {
    if (!csv || !recordedVideoFilename) {
      setError("Please ensure detection is complete and a CSV is uploaded.");
      return;
    }
    setError(null);
    setAnalysisLoading(true);
    setResult(null);

    const fd = new FormData();
    fd.append("csv", csv);
    fd.append("video_filename", recordedVideoFilename);
    
    if (modelType) {
      fd.append("model_type", modelType);
    }

    try {
      const res = await fetch(PREDICT_URL, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Analysis failed");
      
      setResult({ prediction: data.prediction, confidence: data.confidence });
      setFullAnalysisResult(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Unexpected error during analysis");
    } finally {
      setAnalysisLoading(false);
      setDetectionStatus("idle");
    }
  };
  
  const isDetectionInProgress = ["detecting", "gesture_found", "recording"].includes(detectionStatus);

  const getButtonText = () => {
    if (detectionStatus === 'detecting') return "Detecting...";
    if (detectionStatus === 'gesture_found') return "Get Ready...";
    if (detectionStatus === 'recording') return "Recording...";
    return "Start Detection";
  };

  const generateReport = async () => {
    if (!fullAnalysisResult) {
      alert('No analysis data available. Please complete an analysis first.');
      return;
    }

    setIsGeneratingReport(true);
    try {
      const reportData = fullAnalysisResult.comprehensive_report || {};
      const immediateData = fullAnalysisResult.immediate_feedback || {};
      const drillRecs = fullAnalysisResult.drill_recommendations || [];

      const reportText = `
POSTURE ANALYSIS REPORT
=======================
// ... (report text content is unchanged)
      `;

      const blob = new Blob([reportText], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `posture-analysis-report-${fullAnalysisResult.session_id || Date.now()}.txt`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);

      alert('📄 Report downloaded successfully! Check your downloads folder.');

    } catch (error) {
      console.error('Report generation error:', error);
      alert('Failed to generate report. Please try again.');
    } finally {
      setIsGeneratingReport(false);
    }
  };
  
  return (
    <div className="fixed inset-0 w-screen h-screen bg-cover bg-center bg-no-repeat overflow-y-auto" style={{ backgroundImage: `url(${bgImage})` }}>
      <ChatWidget 
        isOpen={isChatOpen} 
        onToggle={() => setIsChatOpen(!isChatOpen)} 
      />
      <div className="min-h-full flex flex-col px-4 py-8 bg-white/60 backdrop-blur-sm">
        <motion.div /* Header */ className="text-center mb-8">
            <div className="flex items-center justify-center gap-3 mb-4">
                <Upload className="w-10 h-10 text-blue-600" />
                <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-800 via-cyan-800 to-emerald-700 bg-clip-text text-transparent drop-shadow-md">
                Posture Analyzer
                </h1>
            </div>
            <p className="text-xl text-gray-700 max-w-2xl mx-auto">
                Click 'Start Detection', then show an open palm to the camera to begin a 5-second recording.
            </p>
            {modelType && (
              <p className="text-md text-gray-600 mt-2 font-semibold bg-blue-50/50 rounded-full px-4 py-1 inline-block">
                Mode: {modelType.charAt(0).toUpperCase() + modelType.slice(1)} Analysis
              </p>
            )}
        </motion.div>

        <div className="flex-1 flex items-center justify-center">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 w-full max-w-6xl">
            <motion.div className="bg-white/90 backdrop-blur-lg shadow-2xl rounded-3xl p-8 space-y-6 border border-white/30 h-fit">
              <div className="relative">
                <label className="block font-semibold text-gray-800 mb-3 text-lg">Live Video Feed</label>
                <video 
                  ref={videoRef} 
                  autoPlay 
                  playsInline 
                  muted 
                  className="w-full rounded-xl border shadow-md transform scale-x-[-1]" 
                />
                <AnimatePresence>
                  {isDetectionInProgress && (
                    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="absolute inset-0 bg-black/50 flex flex-col items-center justify-center rounded-xl text-white font-bold">
                      <p className="text-2xl drop-shadow-lg">{detectionMessage}</p>
                      {detectionStatus === 'recording' && (
                        <p className="text-7xl drop-shadow-lg">{countdown}</p>
                      )}
                      {detectionStatus === 'gesture_found' && (
                        <div className="w-8 h-8 border-4 border-white border-t-transparent rounded-full animate-spin mt-4" />
                      )}
                    </motion.div>
                  )}
                </AnimatePresence>
              </div>

              <motion.button onClick={startDetection} disabled={isDetectionInProgress || analysisLoading} className="w-full flex items-center justify-center gap-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white py-4 px-6 rounded-xl font-semibold text-lg transition-all duration-300 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed">
                {isDetectionInProgress ? (
                  <><div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" /> {getButtonText()}</>
                ) : (
                  <>Start Detection <Camera className="w-5 h-5" /></>
                )}
              </motion.button>
              
              <AnimatePresence>
                {showCsv && (
                  <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 20 }} className="space-y-4">
                    <label className="block font-semibold text-gray-800 mb-3 text-lg">Upload CSV (IMU Data)</label>
                    <input type="file" accept=".csv" onChange={(e) => e.target.files && setCsv(e.target.files[0])} className="w-full p-4 border-2 border-dashed border-gray-300 rounded-xl bg-gray-50/50 text-gray-700 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 transition-all duration-300"/>
                    {csv && <div className="mt-2 text-sm text-green-600 font-medium">✓ {csv.name}</div>}
                    <motion.button onClick={analyze} disabled={analysisLoading || !csv} className="w-full flex items-center justify-center gap-3 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white py-4 px-6 rounded-xl font-semibold text-lg transition-all duration-300 shadow-lg hover:shadow-xl disabled:opacity-50 disabled:cursor-not-allowed">
                      {analysisLoading ? (<><div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin" />Analyzing...</>) : (<>Analyze Posture<Play className="w-5 h-5" /></>)}
                    </motion.button>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>

            <div className="flex flex-col space-y-6">
              {error && (<motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }} className="p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 font-medium text-center">{error}</motion.div>)}
              {result && (
                <motion.div initial={{ scale: 0.8, opacity: 0, x: 20 }} animate={{ scale: 1, opacity: 1, x: 0 }} transition={{ duration: 0.5, type: "spring", bounce: 0.3 }} className="space-y-6">
                  <div className={`p-8 rounded-3xl shadow-2xl text-center backdrop-blur-sm border border-white/20 ${result.prediction === "Correct Posture" ? "bg-gradient-to-br from-green-100/80 to-emerald-50/80" : "bg-gradient-to-br from-red-100/80 to-pink-50/80"}`}>
                    {result.prediction === "Correct Posture" ? <CheckCircle className="w-16 h-16 text-green-600 mx-auto mb-6" /> : <XCircle className="w-16 h-16 text-red-600 mx-auto mb-6" />}
                    <h2 className="text-3xl font-bold mb-4">{result.prediction}</h2>
                    <p className="text-gray-700 text-lg font-medium">Confidence: {result.confidence}</p>
                  </div>
                  
                  <div className="bg-white/90 backdrop-blur-sm rounded-3xl p-6 shadow-xl border border-white/50">
                    <h3 className="text-lg font-semibold text-gray-800 mb-4 flex items-center gap-2">
                      <Brain className="w-5 h-5 text-purple-600" />
                      AI Coaching Insights
                    </h3>
                    <CoachingInsights analysisData={{ prediction: result.prediction, confidence: result.confidence }} />
                  </div>
                  
                  <div className="bg-gradient-to-r from-purple-50/80 to-pink-50/80 backdrop-blur-sm p-6 rounded-3xl border border-purple-200/50 shadow-xl">
                    <div className="text-center">
                      <h3 className="text-lg font-semibold text-gray-800 mb-2 flex items-center justify-center gap-2">
                        <FileText className="w-5 h-5 text-purple-600" />
                        Comprehensive Analysis Report
                      </h3>
                      <p className="text-gray-600 mb-4">
                        Download a detailed report with insights, recommendations, and performance metrics
                      </p>
                      <button
                        onClick={generateReport}
                        disabled={!fullAnalysisResult || isGeneratingReport}
                        className="px-6 py-3 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 text-white font-semibold rounded-lg shadow-md transition-all duration-300 flex items-center gap-2 mx-auto disabled:opacity-50 disabled:cursor-not-allowed"
                      >
                        {isGeneratingReport ? (
                          <>
                            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                            Generating...
                          </>
                        ) : (
                          <>
                            <Download className="w-4 h-4" />
                            Generate Report
                          </>
                        )}
                      </button>
                    </div>
                  </div>

                  <div className="bg-gradient-to-r from-blue-50/80 to-purple-50/80 backdrop-blur-sm p-6 rounded-3xl border border-blue-200/50 shadow-xl">
                    <div className="text-center">
                      <h3 className="text-lg font-semibold text-gray-800 mb-2 flex items-center justify-center gap-2">
                        <Brain className="w-5 h-5 text-blue-600" />
                        Get More Coaching Features
                      </h3>
                      <p className="text-gray-600 mb-4">
                        Access comprehensive coaching dashboard with progress tracking and advanced analytics
                      </p>
                      <button
                        onClick={() => navigate('/coaching')}
                        className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white font-semibold rounded-lg shadow-md transition-all duration-300 flex items-center gap-2 mx-auto"
                      >
                        Open Coaching Dashboard
                        <ArrowRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </motion.div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}