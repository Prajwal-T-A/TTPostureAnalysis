// File: App.tsx
// ✅ FIX: The handleAnalyze function now sends the correct JSON headers and body.

import { useState, useEffect, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Activity, UploadCloud, Video, BarChart2, MessageSquare, Star, ArrowRight, Hourglass, Brain } from "lucide-react";
import { Toaster, toast } from "sonner";
import { useNavigate } from "react-router-dom";
import ChatWidget from "./components/ChatWidget";
import CoachingInsights from "./components/CoachingInsights";
import bgImage from "./images/background.jpg"; // Import the background image

const FLASK_BASE_URL = "http://localhost:5001";

// --- Sub-components for a cleaner structure ---

const VideoDropzone = ({ title, video, onFileUpload }: { title: string; video: File | null; onFileUpload: (file: File) => void; }) => {
  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      onFileUpload(e.dataTransfer.files[0]);
    }
  };

  return (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={handleDrop}
      className="bg-slate-50/50 rounded-xl p-4 border-2 border-dashed border-gray-300 hover:border-blue-500 hover:bg-slate-50 transition-all duration-300 text-center"
    >
      <label className="cursor-pointer w-full h-full flex flex-col items-center justify-center space-y-3 py-4">
        <UploadCloud className="w-10 h-10 text-gray-400" />
        <h3 className="text-base font-semibold text-gray-800">{title}</h3>
        <AnimatePresence>
          {video ? (
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.8 }}
              className="flex items-center gap-2 px-3 py-1 bg-green-100 text-green-800 rounded-full text-xs font-medium"
            >
              <Video className="w-4 h-4" />
              <span>{video.name}</span>
            </motion.div>
          ) : (
            <p className="text-xs text-gray-500">Drag & drop or click</p>
          )}
        </AnimatePresence>
        <input type="file" accept="video/*" className="hidden" onChange={(e) => e.target.files && onFileUpload(e.target.files[0])} />
      </label>
    </div>
  );
};

const VideoPlayer = ({ title, streamUrl }: { title: string; streamUrl: string; }) => (
  <div className="rounded-xl p-1 border border-gray-200 bg-gray-50">
    <h3 className="text-base font-semibold text-gray-700 mb-2 text-center">{title}</h3>
    <img src={streamUrl} alt={`${title} Stream`} className="w-full rounded-lg bg-gray-900 aspect-video" />
  </div>
);

const AnalysisResults = ({ analysis, navigate }: { analysis: any, navigate: any }) => (
  <motion.div
    initial={{ opacity: 0 }}
    animate={{ opacity: 1 }}
    className="space-y-8"
  >
    <div className="grid md:grid-cols-2 gap-8 items-center bg-slate-50/50 p-6 rounded-xl border border-gray-200">
      <div className="flex flex-col items-center justify-center text-center">
        <h3 className="text-lg font-semibold text-gray-800">Overall Score</h3>
        <p className="text-7xl font-bold bg-gradient-to-r from-blue-600 to-teal-500 bg-clip-text text-transparent my-1">{analysis.overallScore}</p>
        <div className="flex text-yellow-400">
          {[...Array(5)].map((_, i) => <Star key={i} fill={i < Math.round(parseFloat(analysis.overallScore) / 20) ? "currentColor" : "none"} className="w-6 h-6" />)}
        </div>
      </div>
      <div>
        <h3 className="text-lg font-semibold text-gray-800 mb-2 flex items-center gap-2"><MessageSquare className="w-5 h-5 text-gray-500" /> AI Feedback</h3>
        <ul className="list-disc list-inside space-y-2 text-gray-700 pl-2">
          {analysis.feedback.map((item: string, index: number) => <li key={index}>{item}</li>)}
        </ul>
      </div>
    </div>
    
    {/* Coaching Features Navigation */}
    <div className="bg-gradient-to-r from-blue-50 to-purple-50 p-6 rounded-xl border border-blue-200">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-800 mb-2 flex items-center gap-2">
            <Brain className="w-5 h-5 text-blue-600" />
            Get Personalized Coaching
          </h3>
          <p className="text-gray-600">
            Access AI-powered coaching insights, drill recommendations, and progress tracking
          </p>
        </div>
        <button
          onClick={() => navigate('/coaching')}
          className="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white font-semibold rounded-lg shadow-md transition-all duration-300 flex items-center gap-2"
        >
          Open Coaching Dashboard
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
    </div>
    
    <div>
      <h3 className="text-xl font-semibold text-gray-800 mb-4 flex items-center gap-2"><BarChart2 className="w-5 h-5 text-gray-500" /> Detailed Comparison</h3>
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
        {analysis.results.map((result: any) => (
          <div key={result.label} className="bg-gray-50/50 p-3 rounded-lg border border-gray-200">
            <h4 className="font-semibold text-center text-gray-700 capitalize mb-2">{result.label.replace(/_/g, " ")}</h4>
            <img src={`data:image/png;base64,${result.plot}`} alt={`${result.label} plot`} className="w-full rounded-md shadow-sm" />
          </div>
        ))}
      </div>
    </div>
    
    {/* Coaching Insights */}
    <div>
      <h3 className="text-xl font-semibold text-gray-800 mb-4 flex items-center gap-2">
        <Brain className="w-5 h-5 text-purple-600" /> 
        AI Coaching Insights
      </h3>
      <CoachingInsights analysisData={analysis} />
    </div>
  </motion.div>
);

const Step = ({ num, title, isComplete }: { num: number, title: string, isComplete: boolean }) => (
    <div className={`flex items-center gap-4 transition-opacity duration-500 ${isComplete ? 'opacity-100' : 'opacity-40'}`}>
        <div className={`flex items-center justify-center w-10 h-10 text-white font-bold rounded-full transition-colors ${isComplete ? 'bg-gradient-to-r from-blue-600 to-indigo-600' : 'bg-gray-400'}`}>{num}</div>
        <h2 className="text-2xl font-bold text-gray-800">{title}</h2>
    </div>
);


// --- Main App Component ---
function App() {
  const navigate = useNavigate();
  const [refVideo, setRefVideo] = useState<File | null>(null);
  const [userVideo, setUserVideo] = useState<File | null>(null);
  const [isUploading, setUploading] = useState(false);
  const [isUploaded, setUploaded] = useState(false);
  const [isAnalyzing, setAnalyzing] = useState(false);
  const [analysis, setAnalysis] = useState<any | null>(null);
  const [streamsFinished, setStreamsFinished] = useState(false);
  const [isChatOpen, setIsChatOpen] = useState(false);
  const pollingRef = useRef<NodeJS.Timeout>();

  useEffect(() => {
    const checkStatus = async () => {
      try {
        const res = await fetch(`${FLASK_BASE_URL}/comparison/stream_status`);
        const data = await res.json();
        if (data.stream1_finished && data.stream2_finished) {
          setStreamsFinished(true);
          if (pollingRef.current) clearInterval(pollingRef.current);
        }
      } catch (error) {
        console.error("Failed to poll stream status:", error);
        if (pollingRef.current) clearInterval(pollingRef.current);
      }
    };

    if (isUploaded) {
      setStreamsFinished(false);
      pollingRef.current = setInterval(checkStatus, 1000);
    }

    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
      }
    };
  }, [isUploaded]);


  const handleFileUpload = (file: File, type: "reference" | "user") => {
    if (type === "reference") setRefVideo(file); else setUserVideo(file);
    setUploaded(false); setAnalysis(null); setStreamsFinished(false);
  };

  const handleUpload = async () => {
    if (!refVideo || !userVideo) { toast.error("Please select both a reference and a user video."); return; }
    setUploading(true);
    const fd = new FormData(); fd.append("video1", refVideo); fd.append("video2", userVideo);
    try {
      const res = await fetch(`${FLASK_BASE_URL}/comparison/upload`, { method: "POST", body: fd });
      const data = await res.json(); if (!res.ok) throw new Error(data.error || "Upload failed");
      toast.success("Videos uploaded successfully!");
      setUploaded(true);
    } catch (e: any) {
      toast.error("Upload failed", { description: e.message });
    } finally {
      setUploading(false);
    }
  };

  const handleAnalyze = async () => {
    setAnalyzing(true);
    try {
      // ✅ FIX: Added headers and a JSON body to the fetch request
      const res = await fetch(`${FLASK_BASE_URL}/comparison/analyze`, { 
        method: "POST",
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ model_type: 'backhand' }) // Sending a default model_type
      });

      const data = await res.json(); 
      if (!res.ok) throw new Error(data.error || "Analysis failed");

      setAnalysis(data);
      toast.success("Analysis complete!");
    } catch (err: unknown) {
      toast.error("Analysis Error", { 
        description: err instanceof Error ? err.message : "Unknown error occurred" 
      });
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="fixed inset-0 w-screen h-screen bg-cover bg-center bg-no-repeat overflow-y-auto" style={{ backgroundImage: `url(${bgImage})` }}>
      <Toaster position="top-center" richColors />
      <ChatWidget 
        isOpen={isChatOpen} 
        onToggle={() => setIsChatOpen(!isChatOpen)} 
      />
      <div className="min-h-full flex flex-col items-center justify-center px-4 py-12 bg-white/50 backdrop-blur-sm">

        <header className="text-center mb-8">
            <div className="flex justify-center items-center gap-3">
                <Activity className="w-10 h-10 text-blue-600" />
                <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-800 via-cyan-800 to-emerald-700 bg-clip-text text-transparent drop-shadow-md">
                    Pose Comparison & Feedback
                </h1>
            </div>
            <p className="text-lg text-gray-700 mt-2">Get AI-powered insights into your table tennis form.</p>
        </header>

        <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5 }}
            className="w-full max-w-5xl bg-white/80 backdrop-blur-md shadow-2xl rounded-2xl p-8 space-y-8"
        >
            <section>
                <Step num={1} title="Upload Your Videos" isComplete={true} />
                <div className="grid md:grid-cols-2 gap-6 mt-6">
                    <VideoDropzone title="Reference Video (Pro)" video={refVideo} onFileUpload={(file) => handleFileUpload(file, 'reference')} />
                    <VideoDropzone title="Your Video" video={userVideo} onFileUpload={(file) => handleFileUpload(file, 'user')} />
                </div>
                {!isUploaded && (
                    <div className="text-center mt-6">
                        <button onClick={handleUpload} disabled={isUploading || !refVideo || !userVideo} className="px-8 py-3 flex items-center justify-center gap-3 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white font-semibold rounded-lg shadow-md disabled:opacity-50 disabled:cursor-not-allowed transition-all">
                            {isUploading ? "Uploading..." : "Confirm Uploads"}
                        </button>
                    </div>
                )}
            </section>
            
            <AnimatePresence>
            {isUploaded && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="space-y-8">
                    <hr className="border-gray-300 border-dashed" />
                    <section>
                        <Step num={2} title="Preview & Analyze" isComplete={isUploaded} />
                        <div className="grid md:grid-cols-2 gap-6 my-6">
                            <VideoPlayer title="Reference Video" streamUrl={`${FLASK_BASE_URL}/comparison/video_feed_1`} />
                            <VideoPlayer title="Your Video" streamUrl={`${FLASK_BASE_URL}/comparison/video_feed_2`} />
                        </div>
                        {!analysis && (
                            <div className="text-center">
                                <button 
                                  onClick={handleAnalyze} 
                                  disabled={isAnalyzing || !streamsFinished} 
                                  className="px-10 py-4 flex items-center justify-center gap-3 bg-gradient-to-r from-teal-600 to-emerald-600 hover:from-teal-700 hover:to-emerald-700 text-white text-lg font-bold rounded-lg shadow-lg disabled:opacity-50 disabled:cursor-wait transition-all duration-300"
                                >
                                  {isAnalyzing ? "Analyzing..." : 
                                    !streamsFinished ? (
                                      <>
                                        <Hourglass className="w-5 h-5 animate-spin" />
                                        Playing Videos...
                                      </>
                                    ) : (
                                      <>
                                        Analyze Performance
                                        <ArrowRight className="w-5 h-5" />
                                      </>
                                    )
                                  }
                                </button>
                                <AnimatePresence>
                                  {!streamsFinished && (
                                    <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="text-sm text-gray-600 mt-3">
                                      The analyze button will be enabled after the videos finish playing.
                                    </motion.p>
                                  )}
                                </AnimatePresence>
                            </div>
                        )}
                    </section>
                </motion.div>
            )}
            </AnimatePresence>
            
            <AnimatePresence>
            {analysis && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                     <hr className="border-gray-300 border-dashed" />
                     <section className="mt-8">
                        <Step num={3} title="Review Your Results" isComplete={!!analysis} />
                        <div className="mt-6"><AnalysisResults analysis={analysis} navigate={navigate} /></div>
                     </section>
                </motion.div>
            )}
            </AnimatePresence>
        </motion.div>
      </div>
    </div>
  );
}

export default App;