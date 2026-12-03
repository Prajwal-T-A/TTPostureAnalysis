import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Brain, 
  Target, 
  MessageSquare, 
  FileText, 
  Activity,
  ChevronRight,
  Star,
  Trophy,
  Zap,
  Loader2,
  X,
  Clock,
  CheckCircle,
  Play,
  Pause,
  Square,
  Timer
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import ChatWidget from './components/ChatWidget';
import bgImage from './images/background.jpg';

const FLASK_BASE_URL = "http://localhost:5001";

interface PlayerProgress {
  overallAccuracy: number;
  improvementTrend: number;
  sessionsCompleted: number;
  weaknessesAddressed: number;
}

interface DrillRecommendation {
  title: string;
  description: string;
  type: string;
  difficulty: string;
  duration: string;
  equipment: string[];
  priority: number;
  progression_tips: string[];
}

interface OpponentAnalysis {
  session_id: string;
  opponent_name: string;
  posture_accuracy: number;
  total_frames_analyzed: number;
  playing_characteristics: Record<string, number>;
  common_errors: Array<{
    pattern_type: string;
    frequency: number;
    severity: number;
    description: string;
  }>;
  weaknesses_identified: number;
  strategic_recommendations: string[];
}

interface OpponentComparison {
  opponent_name: string;
  player_strengths: string[];
  opponent_weaknesses: string[];
  tactical_advantages: string[];
  recommended_strategies: string[];
  strategy_tips: Array<{
    category: string;
    tip: string;
    priority: string;
    explanation: string;
  }>;
}

interface DrillTimer {
  drillIndex: number;
  totalSeconds: number;
  remainingSeconds: number;
  isActive: boolean;
  isPaused: boolean;
}

export default function CoachingDashboard() {
  const [activeTab, setActiveTab] = useState('overview');
  const [progress, setProgress] = useState<PlayerProgress | null>(null);
  const [recommendations, setRecommendations] = useState<DrillRecommendation[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [selectedDrill, setSelectedDrill] = useState<DrillRecommendation | null>(null);
  const [isDrillModalOpen, setIsDrillModalOpen] = useState(false);
  const [opponentAnalyses, setOpponentAnalyses] = useState<OpponentAnalysis[]>([]);
  const [selectedOpponent, setSelectedOpponent] = useState<string | null>(null);
  const [opponentComparison, setOpponentComparison] = useState<OpponentComparison | null>(null);
  const [isAnalyzingOpponent, setIsAnalyzingOpponent] = useState(false);
  const [selectedModelType, setSelectedModelType] = useState<'backhand' | 'fronthand'>('backhand');
  const [activeTimer, setActiveTimer] = useState<DrillTimer | null>(null);

  useEffect(() => {
    console.log('CoachingDashboard: Component mounted, loading data...');
    loadDashboardData();
    loadOpponentSessions();
  }, []);

  const handleVideoUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsAnalyzing(true);
    try {
      const formData = new FormData();
      formData.append('video', file);

      const response = await fetch(`${FLASK_BASE_URL}/comparison/upload_single`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const result = await response.json();
        if (result.success) {
          // Reload dashboard data to show new recommendations
          await loadDashboardData();
          alert('Video analyzed successfully! Check your new recommendations.');
        } else {
          throw new Error(result.message || 'Analysis failed');
        }
      } else {
        throw new Error('Upload failed');
      }
    } catch (error) {
      console.error('Video upload error:', error);
      alert('Failed to analyze video. Please try again.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const triggerVideoUpload = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'video/*';
    input.onchange = (event: Event) => {
      const target = event.target as HTMLInputElement;
      if (target.files && target.files[0]) {
        handleVideoUpload({ target } as React.ChangeEvent<HTMLInputElement>);
      }
    };
    input.click();
  };

  const handleStartDrill = (drill: DrillRecommendation) => {
    setSelectedDrill(drill);
    setIsDrillModalOpen(true);
  };

  const closeDrillModal = () => {
    setIsDrillModalOpen(false);
    setSelectedDrill(null);
  };

  const analyzeOpponent = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsAnalyzingOpponent(true);
    try {
      const formData = new FormData();
      formData.append('video', file);
      formData.append('opponent_name', `Opponent ${Date.now()}`);
      formData.append('player_id', 'current_player');
      formData.append('model_type', selectedModelType);

      const response = await fetch(`${FLASK_BASE_URL}/coaching/opponent/analyze`, {
        method: 'POST',
        body: formData,
      });

      if (response.ok) {
        const result = await response.json();
        if (result.success) {
          const newAnalysis = result.data;
          setOpponentAnalyses(prev => [newAnalysis, ...prev]);
          alert(`Opponent analysis completed! Found ${newAnalysis.weaknesses_identified} key weaknesses.`);
          await loadOpponentSessions();
        } else {
          throw new Error(result.message || 'Opponent analysis failed');
        }
      } else {
        throw new Error('Opponent analysis failed');
      }
    } catch (error) {
      console.error('Opponent analysis error:', error);
      alert('Failed to analyze opponent video. Please try again.');
    } finally {
      setIsAnalyzingOpponent(false);
    }
  };

  const triggerOpponentAnalysis = () => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'video/*';
    input.onchange = (event: Event) => {
      const target = event.target as HTMLInputElement;
      if (target.files && target.files[0]) {
        analyzeOpponent({ target } as React.ChangeEvent<HTMLInputElement>);
      }
    };
    input.click();
  };

  const compareWithOpponent = async (opponentSessionId: string) => {
    try {
      setLoading(true);
      const response = await fetch(`${FLASK_BASE_URL}/coaching/opponent/compare`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          player_id: 'current_player',
          opponent_session_id: opponentSessionId,
        }),
      });

      if (response.ok) {
        const result = await response.json();
        if (result.success) {
          console.log('Comparison result:', result.data);
          setOpponentComparison(result.data);
          setSelectedOpponent(opponentSessionId);
          // Ensure we stay on the opponent tab to show results
          setActiveTab('opponent');
          // Show success message
          alert(`Strategic analysis complete! Found ${result.data.player_strengths?.length || 0} strengths and ${result.data.opponent_weaknesses?.length || 0} opponent weaknesses.`);
        } else {
          throw new Error(result.message || 'Comparison failed');
        }
      } else {
        throw new Error('Comparison failed');
      }
    } catch (error) {
      console.error('Comparison error:', error);
      alert('Failed to compare with opponent. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const loadOpponentSessions = async () => {
    try {
      const response = await fetch(`${FLASK_BASE_URL}/coaching/opponent/sessions?player_id=current_player`);
      if (response.ok) {
        const result = await response.json();
        if (result.success) {
          setOpponentAnalyses(result.data.sessions);
        }
      }
    } catch (error) {
      console.error('Failed to load opponent sessions:', error);
    }
  };

  const generateReport = async () => {
    // First, prompt user to upload a video for analysis
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'video/*';
    input.onchange = async (event: Event) => {
      const target = event.target as HTMLInputElement;
      const file = target.files?.[0];
      if (!file) return;

      try {
        setLoading(true);
        
        // Step 1: Upload and analyze video with best_checkpoint.pt
        console.log('Uploading video for analysis...');
        const formData = new FormData();
        formData.append('video', file);

        const analysisResponse = await fetch(`${FLASK_BASE_URL}/comparison/upload_single`, {
          method: 'POST',
          body: formData,
        });

        if (!analysisResponse.ok) {
          throw new Error('Video analysis failed');
        }

        const analysisResult = await analysisResponse.json();
        if (!analysisResult.success) {
          throw new Error(analysisResult.message || 'Analysis failed');
        }

        console.log('Video analysis completed:', analysisResult);

        // Step 2: Extract and format analysis data for report generation
        const analysisData = analysisResult.data;
        const postureAnalysis = analysisData.posture_analysis || {};
        
        // Map the analysis data to the expected format for report generation
        const formattedAnalysisData = {
          posture_score: postureAnalysis.model_prediction || 0.5,
          confidence: analysisData.model_confidence || postureAnalysis.confidence_score || 0.0,
          frame_count: postureAnalysis.frame_count || 100,
          summary: `Video analysis using best_checkpoint.pt model. ${postureAnalysis.overall_assessment || 'Analysis completed'}`,
          model_predictions: postureAnalysis,
          technical_details: {
            model_used: 'best_checkpoint.pt',
            session_id: analysisData.session_id,
            player_id: analysisData.player_id
          }
        };

        console.log('Formatted analysis data for report:', formattedAnalysisData);

        // Step 3: Generate report using formatted analysis data and Ollama
        const reportRequest: {
          player_id: string;
          time_period: string;
          analysis_data: typeof formattedAnalysisData;
          video_filename: string;
          opponent_session_id?: string;
        } = {
          player_id: analysisData.player_id || 'current_player',
          time_period: 'current_session',
          analysis_data: formattedAnalysisData,
          video_filename: file.name
        };

        // Include opponent analysis if selected
        if (selectedOpponent) {
          reportRequest.opponent_session_id = selectedOpponent;
        }

        const reportResponse = await fetch(`${FLASK_BASE_URL}/coaching/reports`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(reportRequest),
        });

        if (reportResponse.ok) {
          const result = await reportResponse.json();
          if (result.success) {
            // Create a downloadable report or show it in a modal
            const reportData = result.data;
            const reportText = `
COACHING REPORT - VIDEO ANALYSIS
================================

Video: ${file.name}
Generated: ${new Date(reportData.generated_at).toLocaleDateString()}
Overall Score: ${reportData.overall_score}%

ANALYSIS SUMMARY:
${reportData.summary}

POSTURE ANALYSIS:
${reportData.posture_analysis || 'Analysis completed using AI model'}

RECOMMENDATIONS:
${(reportData.recommendations || []).map((rec: string, i: number) => `${i + 1}. ${rec || 'No recommendation'}`).join('\n')}

PROGRESS METRICS:
${(reportData.progress_metrics || []).map((metric: { metric_name?: string; current_value?: string; unit?: string; trend?: string }) => 
  `- ${metric?.metric_name || 'Unknown'}: ${metric?.current_value || 'N/A'}${metric?.unit || ''} (${metric?.trend || 'stable'})`
).join('\n') || 'No metrics available'}

TECHNICAL DETAILS:
- Model Used: best_checkpoint.pt
- Analysis Type: Posture and technique assessment
- Confidence Score: ${analysisResult.data?.confidence || 'N/A'}
            `;
            
            // Download as text file
            const blob = new Blob([reportText], { type: 'text/plain' });
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `coaching-report-${new Date().toISOString().split('T')[0]}.txt`;
            a.click();
            URL.revokeObjectURL(url);
            
            alert('Video analyzed and report generated successfully!');
            
            // Refresh dashboard data
            await loadDashboardData();
          } else {
            throw new Error(result.message || 'Report generation failed');
          }
        } else {
          throw new Error('Failed to generate report');
        }
      } catch (error) {
        console.error('Report generation error:', error);
        alert(`Failed to generate report: ${error instanceof Error ? error.message : 'Unknown error'}. Please try again.`);
      } finally {
        setLoading(false);
      }
    };
    
    input.click();
  };

  const loadDashboardData = async () => {
    try {
      console.log('CoachingDashboard: Loading dashboard data...');
      setLoading(true);
      setError(null);



      // Load player progress
      console.log('Fetching progress...');
      const progressResponse = await fetch(`${FLASK_BASE_URL}/coaching/progress`);
      if (progressResponse.ok) {
        const progressData = await progressResponse.json();
        console.log('Progress data:', progressData);
        // Handle the API response format with data wrapper
        setProgress(progressData.data || progressData);
      } else {
        console.error('Progress request failed:', progressResponse.status);
      }

      // Load drill recommendations
      console.log('Fetching recommendations...');
      const recommendationsResponse = await fetch(`${FLASK_BASE_URL}/coaching/recommendations`);
      if (recommendationsResponse.ok) {
        const recommendationsData = await recommendationsResponse.json();
        console.log('Recommendations data:', recommendationsData);
        // Handle the API response format with data wrapper
        const recs = recommendationsData.data?.recommendations || [];
        console.log('Parsed recommendations:', recs);
        setRecommendations(recs);
      } else {
        console.error('Recommendations request failed:', recommendationsResponse.status);
      }

      console.log('Dashboard data loaded successfully');

    } catch (err) {
      console.error('Failed to load dashboard data:', err);
      setError(`Failed to load coaching data: ${err}. Please try again.`);
      
      // Set fallback data to prevent crashes
      setRecommendations([]);
      setProgress(null);
    } finally {
      setLoading(false);
    }
  };

  // Timer functionality
  const parseDurationToSeconds = useCallback((duration: string): number => {
    const match = duration.match(/(\d+)(?:-(\d+))?\s*minutes?/i);
    if (match) {
      const min1 = parseInt(match[1]);
      const min2 = match[2] ? parseInt(match[2]) : min1;
      // Use average if range, otherwise use the single value
      const avgMinutes = match[2] ? Math.round((min1 + min2) / 2) : min1;
      return avgMinutes * 60;
    }
    
    // Default to 10 minutes if parsing fails
    return 10 * 60;
  }, []);

  const formatTime = useCallback((seconds: number): string => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }, []);

  const handleTimerComplete = useCallback((drillIndex: number) => {
    const drill = recommendations[drillIndex];
    
    // Play completion sound (optional)
    try {
      const audio = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+DyvmwhBSuBzvLZiTYIG2m98OScTgwOUarm7blmGgU7k9n1unEiBC13yO/eizEIHWq+8+OWT');
      audio.play().catch(() => {
        // Ignore audio errors - not all browsers support this
      });
    } catch {
      // Ignore audio errors
    }
    
    alert(`🎉 Great job! You've completed the "${drill?.title}" drill. Keep up the excellent work!`);
    setActiveTimer(null);
  }, [recommendations]);

  const startDrill = useCallback((drillIndex: number, drill: DrillRecommendation) => {
    const totalSeconds = parseDurationToSeconds(drill.duration);
    
    setActiveTimer({
      drillIndex,
      totalSeconds,
      remainingSeconds: totalSeconds,
      isActive: true,
      isPaused: false
    });
  }, [parseDurationToSeconds]);

  const pauseTimer = useCallback(() => {
    setActiveTimer(prev => prev ? { ...prev, isPaused: true } : null);
  }, []);

  const resumeTimer = useCallback(() => {
    setActiveTimer(prev => prev ? { ...prev, isPaused: false } : null);
  }, []);

  const stopTimer = useCallback(() => {
    setActiveTimer(null);
  }, []);

  // Timer effect
  useEffect(() => {
    let interval: NodeJS.Timeout;
    
    if (activeTimer && activeTimer.isActive && !activeTimer.isPaused) {
      interval = setInterval(() => {
        setActiveTimer(prev => {
          if (!prev || prev.remainingSeconds <= 0) {
            // Timer finished
            handleTimerComplete(prev?.drillIndex || 0);
            return null;
          }
          
          return {
            ...prev,
            remainingSeconds: prev.remainingSeconds - 1
          };
        });
      }, 1000);
    }

    return () => {
      if (interval) {
        clearInterval(interval);
      }
    };
  }, [activeTimer, handleTimerComplete]);

  const getDifficultyColor = (level: string | undefined) => {
    if (!level) return 'text-gray-600 bg-gray-50';
    
    switch (level.toLowerCase()) {
      case 'beginner': return 'text-green-600 bg-green-50';
      case 'intermediate': return 'text-yellow-600 bg-yellow-50';
      case 'advanced': return 'text-red-600 bg-red-50';
      default: return 'text-gray-600 bg-gray-50';
    }
  };

  if (loading) {
    return (
      <div className="fixed inset-0 w-screen h-screen bg-cover bg-center bg-no-repeat flex items-center justify-center" style={{ backgroundImage: `url(${bgImage})` }}>
        <div className="bg-white/80 backdrop-blur-md rounded-2xl p-8 shadow-2xl">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin" />
            <span className="text-lg font-semibold text-gray-800">Loading coaching dashboard...</span>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="fixed inset-0 w-screen h-screen bg-cover bg-center bg-no-repeat flex items-center justify-center" style={{ backgroundImage: `url(${bgImage})` }}>
        <div className="bg-white/80 backdrop-blur-md rounded-2xl p-8 shadow-2xl max-w-md">
          <div className="text-center">
            <div className="text-red-600 text-6xl mb-4">⚠️</div>
            <h2 className="text-xl font-semibold text-gray-800 mb-2">Error Loading Dashboard</h2>
            <p className="text-gray-600 mb-4">{error}</p>
            <Button onClick={loadDashboardData} className="w-full">
              Try Again
            </Button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <>
      {/* Drill Modal */}
      <AnimatePresence>
        {isDrillModalOpen && selectedDrill && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/50 backdrop-blur-sm z-50 flex items-center justify-center p-4"
            onClick={closeDrillModal}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.9, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.9, y: 20 }}
              className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="p-6">
                {/* Header */}
                <div className="flex items-start justify-between mb-6">
                  <div>
                    <h2 className="text-2xl font-bold text-gray-900 mb-2">
                      {selectedDrill.title}
                    </h2>
                    <div className="flex items-center gap-4 text-sm text-gray-600">
                      <div className="flex items-center gap-1">
                        <Clock className="w-4 h-4" />
                        {selectedDrill.duration}
                      </div>
                      <span className={`px-2 py-1 rounded-full text-xs font-medium ${getDifficultyColor(selectedDrill.difficulty)}`}>
                        {selectedDrill.difficulty}
                      </span>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={closeDrillModal}
                    className="text-gray-400 hover:text-gray-600"
                  >
                    <X className="w-5 h-5" />
                  </Button>
                </div>

                {/* Description */}
                <div className="mb-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Description</h3>
                  <p className="text-gray-700 leading-relaxed">
                    {selectedDrill.description}
                  </p>
                </div>

                {/* Equipment */}
                {selectedDrill?.equipment && selectedDrill.equipment.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Equipment Needed</h3>
                    <div className="flex flex-wrap gap-2">
                      {(selectedDrill.equipment || []).map((item, index) => (
                        <span
                          key={index}
                          className="px-3 py-1 bg-blue-50 text-blue-700 rounded-full text-sm font-medium"
                        >
                          {item}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {/* Progression Tips */}
                {selectedDrill?.progression_tips && selectedDrill.progression_tips.length > 0 && (
                  <div className="mb-6">
                    <h3 className="text-lg font-semibold text-gray-900 mb-3">Progression Tips</h3>
                    <div className="space-y-3">
                      {(selectedDrill.progression_tips || []).map((tip, index) => (
                        <div key={index} className="flex items-start gap-3">
                          <CheckCircle className="w-5 h-5 text-green-500 mt-0.5 flex-shrink-0" />
                          <p className="text-gray-700">{tip}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Action Buttons */}
                <div className="flex gap-3 pt-4 border-t">
                  <Button onClick={closeDrillModal} variant="outline" className="flex-1">
                    Close
                  </Button>
                  <Button 
                    onClick={() => {
                      // Find the drill index in recommendations array
                      const drillIndex = recommendations.findIndex(rec => rec.title === selectedDrill.title);
                      if (drillIndex !== -1) {
                        startDrill(drillIndex, selectedDrill);
                        alert(`Timer started for ${selectedDrill.title}! Good luck with your practice session.`);
                      }
                      closeDrillModal();
                    }}
                    className="flex-1"
                    disabled={activeTimer !== null}
                  >
                    {activeTimer !== null ? 'Timer Active' : 'Start Practice Session'}
                  </Button>
                </div>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="fixed inset-0 w-screen h-screen bg-cover bg-center bg-no-repeat overflow-y-auto" style={{ backgroundImage: `url(${bgImage})` }}>
      <ChatWidget 
        isOpen={isChatOpen} 
        onToggle={() => setIsChatOpen(!isChatOpen)} 
      />
      <div className="min-h-full bg-white/50 backdrop-blur-sm">
        <div className="container mx-auto px-4 py-8">
          {/* Header */}
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center mb-8"
          >
            <div className="flex items-center justify-center gap-3 mb-4">
              <Brain className="w-10 h-10 text-blue-600" />
              <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-800 via-cyan-800 to-emerald-700 bg-clip-text text-transparent drop-shadow-md">
                AI Coaching Dashboard
              </h1>
            </div>
            <p className="text-lg text-gray-700 max-w-2xl mx-auto">
              Personalized recommendations and analytics to improve your table tennis performance
            </p>
          </motion.div>

          {error && (
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 text-center"
            >
              {error}
              <Button 
                onClick={loadDashboardData} 
                variant="outline" 
                size="sm" 
                className="ml-4"
              >
                Retry
              </Button>
            </motion.div>
          )}

          {/* Main Dashboard */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            className="bg-white/80 backdrop-blur-md shadow-2xl rounded-2xl p-6"
          >
            <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
              <TabsList className="grid w-full grid-cols-3 mb-6">
                <TabsTrigger value="overview" className="flex items-center gap-2">
                  <Activity className="w-4 h-4" />
                  Overview
                </TabsTrigger>
                <TabsTrigger value="recommendations" className="flex items-center gap-2">
                  <Target className="w-4 h-4" />
                  Drills
                </TabsTrigger>
                <TabsTrigger value="opponent" className="flex items-center gap-2">
                  <Trophy className="w-4 h-4" />
                  Opponent
                </TabsTrigger>
              </TabsList>

              {/* Overview Tab */}
              <TabsContent value="overview" className="space-y-6">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Overall Accuracy</CardTitle>
                      <Trophy className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      <div className="text-2xl font-bold text-blue-600">
                        {progress?.overallAccuracy ? `${progress.overallAccuracy}%` : '--'}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        {progress?.improvementTrend && progress.improvementTrend > 0 
                          ? `+${progress.improvementTrend}% from last week`
                          : 'No recent data'
                        }
                      </p>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Sessions Completed</CardTitle>
                      <Activity className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      <div className="text-2xl font-bold text-green-600">
                        {progress?.sessionsCompleted || 0}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        This month
                      </p>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Active Recommendations</CardTitle>
                      <Target className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      <div className="text-2xl font-bold text-purple-600">
                        {recommendations.length}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Personalized drills
                      </p>
                    </CardContent>
                  </Card>

                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Weaknesses Addressed</CardTitle>
                      <Zap className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      <div className="text-2xl font-bold text-orange-600">
                        {progress?.weaknessesAddressed || 0}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Areas improved
                      </p>
                    </CardContent>
                  </Card>
                </div>

                {/* Quick Actions */}
                <Card>
                  <CardHeader>
                    <CardTitle>Quick Actions</CardTitle>
                    <CardDescription>
                      Jump to key coaching features
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                      <Button 
                        variant="outline" 
                        className="h-auto p-4 flex flex-col items-center gap-2"
                        onClick={() => setActiveTab('recommendations')}
                      >
                        <Target className="w-6 h-6 text-blue-600" />
                        <span className="font-semibold">View Drill Recommendations</span>
                        <span className="text-xs text-muted-foreground">Personalized training</span>
                      </Button>
                      
                      <Button 
                        variant="outline" 
                        className="h-auto p-4 flex flex-col items-center gap-2"
                        onClick={() => setIsChatOpen(true)}
                      >
                        <MessageSquare className="w-6 h-6 text-green-600" />
                        <span className="font-semibold">Chat with AI Coach</span>
                        <span className="text-xs text-muted-foreground">Get instant feedback</span>
                      </Button>
                      
                      <Button 
                        variant="outline" 
                        className="h-auto p-4 flex flex-col items-center gap-2"
                        onClick={generateReport}
                        disabled={loading}
                      >
                        <FileText className="w-6 h-6 text-purple-600" />
                        <span className="font-semibold">Generate Report</span>
                        <span className="text-xs text-muted-foreground">Progress summary</span>
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              </TabsContent>

              {/* Recommendations Tab */}
              <TabsContent value="recommendations" className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-lg font-semibold">Personalized Drill Recommendations</h3>
                  <Button onClick={loadDashboardData} variant="outline" size="sm">
                    Refresh
                  </Button>
                </div>

                {/* Global Timer Status */}
                {activeTimer && (
                  <Card className="border-green-200 bg-gradient-to-r from-green-50 to-emerald-50">
                    <CardContent className="pt-6">
                      <div className="flex items-center justify-between mb-4">
                        <div className="flex items-center gap-3">
                          <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse" />
                          <span className="font-semibold text-green-800">
                            Active Drill: {recommendations[activeTimer.drillIndex]?.title}
                          </span>
                        </div>
                        <div className="text-2xl font-bold text-green-600">
                          {formatTime(activeTimer.remainingSeconds)}
                        </div>
                      </div>
                      
                      {/* Progress Bar */}
                      <div className="w-full bg-green-100 rounded-full h-3 mb-4">
                        <div 
                          className="bg-gradient-to-r from-green-500 to-emerald-500 h-3 rounded-full transition-all duration-1000"
                          style={{ 
                            width: `${((activeTimer.totalSeconds - activeTimer.remainingSeconds) / activeTimer.totalSeconds) * 100}%` 
                          }}
                        />
                      </div>
                      
                      {/* Timer Controls */}
                      <div className="flex items-center gap-3">
                        {activeTimer.isPaused ? (
                          <Button size="sm" onClick={resumeTimer} className="flex items-center gap-1">
                            <Play className="w-4 h-4" />
                            Resume
                          </Button>
                        ) : (
                          <Button size="sm" onClick={pauseTimer} variant="outline" className="flex items-center gap-1">
                            <Pause className="w-4 h-4" />
                            Pause
                          </Button>
                        )}
                        <Button size="sm" onClick={stopTimer} variant="destructive" className="flex items-center gap-1">
                          <Square className="w-4 h-4" />
                          Stop
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                )}

                {/* Helpful tip when no timer is active */}
                {!activeTimer && recommendations && recommendations.length > 0 && (
                  <Card className="border-blue-200 bg-blue-50">
                    <CardContent className="pt-4">
                      <p className="text-sm text-blue-700 text-center">
                        💡 Click "Start Drill" on any recommendation to begin a timed practice session
                      </p>
                    </CardContent>
                  </Card>
                )}
                
                <div className="grid gap-4">
                  <AnimatePresence>
                    {recommendations && recommendations.length > 0 ? recommendations.map((drill, index) => (
                      <motion.div
                        key={index}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.1 }}
                      >
                        <Card className="hover:shadow-lg transition-shadow">
                          <CardHeader>
                            <div className="flex items-start justify-between">
                              <div>
                                <CardTitle className="text-lg">{drill.title || 'Drill'}</CardTitle>
                                <CardDescription className="mt-1">
                                  {drill.description || 'No description available'}
                                </CardDescription>
                              </div>
                              <div className="flex flex-col items-end gap-2">
                                <span className={`px-2 py-1 rounded-full text-xs font-medium ${getDifficultyColor(drill.difficulty)}`}>
                                  {drill.difficulty || 'Unknown'}
                                </span>
                                <span className="text-xs text-muted-foreground">
                                  {drill.duration || 'N/A'}
                                </span>
                              </div>
                            </div>
                          </CardHeader>
                          <CardContent>
                            <p className="text-gray-700 mb-4">{drill.description}</p>
                            
                            {/* Equipment display */}
                            {drill.equipment && drill.equipment.length > 0 && (
                              <div className="mb-4">
                                <p className="text-xs text-gray-500 mb-2">Equipment needed:</p>
                                <div className="flex flex-wrap gap-1">
                                  {drill.equipment.map((item, idx) => (
                                    <span key={idx} className="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs">
                                      {item}
                                    </span>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Timer Display for Active Drill */}
                            {activeTimer && activeTimer.drillIndex === index && (
                              <div className="mb-4 p-3 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg">
                                <div className="flex items-center justify-between mb-2">
                                  <div className="flex items-center gap-2">
                                    <Timer className="w-4 h-4 text-blue-600" />
                                    <span className="font-medium text-blue-800">In Progress</span>
                                  </div>
                                  <div className="text-lg font-bold text-blue-600">
                                    {formatTime(activeTimer.remainingSeconds)}
                                  </div>
                                </div>
                                
                                {/* Mini Progress Bar */}
                                <div className="w-full bg-blue-100 rounded-full h-1.5 mb-2">
                                  <div 
                                    className="bg-gradient-to-r from-blue-500 to-indigo-500 h-1.5 rounded-full transition-all duration-1000"
                                    style={{ 
                                      width: `${((activeTimer.totalSeconds - activeTimer.remainingSeconds) / activeTimer.totalSeconds) * 100}%` 
                                    }}
                                  />
                                </div>
                                
                                {/* Mini Timer Controls */}
                                <div className="flex items-center gap-2">
                                  {activeTimer.isPaused ? (
                                    <Button size="sm" onClick={resumeTimer} className="h-6 px-2 text-xs">
                                      <Play className="w-3 h-3 mr-1" />
                                      Resume
                                    </Button>
                                  ) : (
                                    <Button size="sm" onClick={pauseTimer} variant="outline" className="h-6 px-2 text-xs">
                                      <Pause className="w-3 h-3 mr-1" />
                                      Pause
                                    </Button>
                                  )}
                                  <Button size="sm" onClick={stopTimer} variant="destructive" className="h-6 px-2 text-xs">
                                    <Square className="w-3 h-3 mr-1" />
                                    Stop
                                  </Button>
                                </div>
                              </div>
                            )}
                            
                            <div className="flex items-center justify-between">
                              <div className="flex items-center gap-2">
                                <Star className="w-4 h-4 text-yellow-500" />
                                <span className="text-sm text-muted-foreground">
                                  Recommended for you
                                </span>
                              </div>
                              
                              {activeTimer && activeTimer.drillIndex === index ? (
                                <div className="flex items-center gap-2">
                                  <Timer className="w-4 h-4 text-green-500" />
                                  <span className="text-sm font-medium text-green-600">Active</span>
                                </div>
                              ) : (
                                <div className="flex items-center gap-2">
                                  <Button 
                                    size="sm" 
                                    onClick={() => startDrill(index, drill)}
                                    disabled={activeTimer !== null}
                                    variant="outline"
                                  >
                                    <Clock className="w-4 h-4 mr-1" />
                                    Start Timer
                                  </Button>
                                  <Button size="sm" onClick={() => handleStartDrill(drill)} variant="ghost">
                                    Details
                                    <ChevronRight className="w-4 h-4 ml-1" />
                                  </Button>
                                </div>
                              )}
                            </div>
                          </CardContent>
                        </Card>
                      </motion.div>
                    )) : (
                      <div className="text-center py-8">
                        <p className="text-gray-500">Loading recommendations...</p>
                      </div>
                    )}
                  </AnimatePresence>
                  
                  {recommendations && recommendations.length === 0 && (
                    <Card>
                      <CardContent className="text-center py-8">
                        <Target className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                        <h3 className="text-lg font-semibold text-gray-600 mb-2">
                          No recommendations yet
                        </h3>
                        <p className="text-gray-500 mb-4">
                          Complete a posture analysis to get personalized drill recommendations
                        </p>
                        <Button onClick={triggerVideoUpload} disabled={isAnalyzing}>
                          {isAnalyzing ? (
                            <>
                              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                              Analyzing...
                            </>
                          ) : (
                            'Start Analysis'
                          )}
                        </Button>
                      </CardContent>
                    </Card>
                  )}
                </div>
              </TabsContent>




              {/* Opponent Analysis Tab */}
              <TabsContent value="opponent" className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-lg font-semibold">Opponent Analysis</h3>
                    <p className="text-sm text-gray-600">Analyze opponent videos to identify weaknesses and develop winning strategies</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2">
                      <label className="text-sm font-medium">Model:</label>
                      <select 
                        value={selectedModelType} 
                        onChange={(e) => setSelectedModelType(e.target.value as 'backhand' | 'fronthand')}
                        className="px-3 py-1 border border-gray-300 rounded text-sm"
                      >
                        <option value="backhand">Backhand</option>
                        <option value="fronthand">Fronthand</option>
                      </select>
                    </div>
                    <Button onClick={triggerOpponentAnalysis} disabled={isAnalyzingOpponent}>
                      {isAnalyzingOpponent ? (
                        <>
                          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                          Analyzing...
                        </>
                      ) : (
                        'Analyze Opponent Video'
                      )}
                    </Button>
                  </div>
                </div>

                {/* Opponent Sessions List */}
                <div className="grid gap-4">
                  <AnimatePresence>
                    {opponentAnalyses && opponentAnalyses.length > 0 ? opponentAnalyses.map((analysis, index) => (
                      <motion.div
                        key={analysis.session_id}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.1 }}
                      >
                        <Card className="hover:shadow-lg transition-shadow">
                          <CardHeader>
                            <div className="flex items-start justify-between">
                              <div>
                                <CardTitle className="text-lg">{analysis.opponent_name}</CardTitle>
                                <CardDescription className="mt-1">
                                  Analyzed {analysis.total_frames_analyzed} frames • {analysis.weaknesses_identified} weaknesses identified
                                </CardDescription>
                              </div>
                              <div className="flex flex-col items-end gap-2">
                                <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                                  analysis.posture_accuracy > 0.7 ? 'bg-green-50 text-green-700' :
                                  analysis.posture_accuracy > 0.5 ? 'bg-yellow-50 text-yellow-700' :
                                  'bg-red-50 text-red-700'
                                }`}>
                                  {(analysis.posture_accuracy * 100).toFixed(1)}% Accuracy
                                </span>
                              </div>
                            </div>
                          </CardHeader>
                          <CardContent>
                            <div className="space-y-3">
                              <div>
                                <h4 className="font-medium text-sm text-gray-700 mb-2">Key Weaknesses:</h4>
                                <div className="flex flex-wrap gap-2">
                                  {(analysis.common_errors || []).slice(0, 3).map((error, i) => (
                                    <span key={i} className="px-2 py-1 bg-red-50 text-red-700 rounded text-xs">
                                      {error.pattern_type || 'Unknown Error'}
                                    </span>
                                  ))}
                                </div>
                              </div>
                              
                              <div>
                                <h4 className="font-medium text-sm text-gray-700 mb-2">Strategic Recommendations:</h4>
                                <ul className="text-sm text-gray-600 space-y-1">
                                  {(analysis.strategic_recommendations || []).slice(0, 2).map((rec, i) => (
                                    <li key={i} className="flex items-start gap-2">
                                      <span className="text-blue-500 mt-1">•</span>
                                      {rec}
                                    </li>
                                  ))}
                                </ul>
                              </div>

                              <div className="flex items-center justify-between pt-2 border-t">
                                <div className="flex items-center gap-2">
                                  <Trophy className="w-4 h-4 text-yellow-500" />
                                  <span className="text-sm text-muted-foreground">
                                    Ready for tactical analysis
                                  </span>
                                </div>
                                <Button 
                                  size="sm" 
                                  onClick={() => compareWithOpponent(analysis.session_id)}
                                  disabled={loading}
                                >
                                  Compare & Strategize
                                  <ChevronRight className="w-4 h-4 ml-1" />
                                </Button>
                              </div>
                            </div>
                          </CardContent>
                        </Card>
                      </motion.div>
                    )) : (
                      <Card>
                        <CardContent className="text-center py-8">
                          <Trophy className="w-12 h-12 text-gray-400 mx-auto mb-4" />
                          <h3 className="text-lg font-semibold text-gray-600 mb-2">
                            No opponent analyses yet
                          </h3>
                          <p className="text-gray-500 mb-4">
                            Upload opponent videos to identify weaknesses and develop winning strategies
                          </p>
                          <Button onClick={triggerOpponentAnalysis} disabled={isAnalyzingOpponent}>
                            {isAnalyzingOpponent ? (
                              <>
                                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                                Analyzing...
                              </>
                            ) : (
                              'Analyze First Opponent'
                            )}
                          </Button>
                        </CardContent>
                      </Card>
                    )}
                  </AnimatePresence>
                </div>

                {/* Comparison Results */}
                {opponentComparison && (
                  <Card className="mt-6">
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <Target className="w-5 h-5 text-blue-600" />
                        Strategic Analysis vs {opponentComparison.opponent_name}
                      </CardTitle>
                    </CardHeader>
                    <CardContent>
                      <div className="grid md:grid-cols-2 gap-6">
                        <div>
                          <h4 className="font-semibold text-green-700 mb-3">Your Strengths</h4>
                          <ul className="space-y-2">
                            {(opponentComparison.player_strengths || []).map((strength, i) => (
                              <li key={i} className="flex items-start gap-2 text-sm">
                                <CheckCircle className="w-4 h-4 text-green-500 mt-0.5 flex-shrink-0" />
                                {strength}
                              </li>
                            ))}
                          </ul>
                        </div>
                        
                        <div>
                          <h4 className="font-semibold text-red-700 mb-3">Opponent Weaknesses</h4>
                          <ul className="space-y-2">
                            {(opponentComparison.opponent_weaknesses || []).map((weakness, i) => (
                              <li key={i} className="flex items-start gap-2 text-sm">
                                <X className="w-4 h-4 text-red-500 mt-0.5 flex-shrink-0" />
                                {weakness}
                              </li>
                            ))}
                          </ul>
                        </div>
                      </div>

                      <div className="mt-6">
                        <h4 className="font-semibold text-blue-700 mb-3">Winning Strategies</h4>
                        <div className="grid gap-3">
                          {(opponentComparison.strategy_tips || []).filter(tip => tip.priority === 'high').map((tip, i) => (
                            <div key={i} className="p-3 bg-blue-50 rounded-lg border-l-4 border-blue-500">
                              <div className="flex items-start justify-between">
                                <div>
                                  <p className="font-medium text-blue-900">{tip.tip}</p>
                                  <p className="text-sm text-blue-700 mt-1">{tip.explanation}</p>
                                </div>
                                <span className="px-2 py-1 bg-blue-200 text-blue-800 rounded text-xs font-medium">
                                  {tip.priority.toUpperCase()}
                                </span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                )}
              </TabsContent>
            </Tabs>
          </motion.div>
        </div>
      </div>
      </div>
    </>
  );
}