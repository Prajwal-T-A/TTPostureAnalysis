export interface VideoUploadState {
  referenceVideo: File | null;
  userVideo: File | null;
  isUploading: boolean;
  uploadProgress: number;
}

export interface PoseData {
  angles: Record<string, number>;
  alignment: Record<string, number>;
  timestamp: number;
}

export interface MetricResult {
  name: string;
  meanError: number;
  maxError: number;
  stdDev: number;
  plot: string; // base64 image
  description: string;
}

export interface AnalysisResult {
  metrics: MetricResult[];
  feedback: string;
  overallScore: number;
  recommendations: string[];
}

export interface AppState {
  uploadState: VideoUploadState;
  isAnalyzing: boolean;
  analysisResults: AnalysisResult | null;
  realTimePoseData: PoseData | null;
  error: string | null;
}