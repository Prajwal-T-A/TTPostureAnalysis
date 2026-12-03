import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { 
  Target, 
  TrendingUp, 
  AlertTriangle, 
  CheckCircle, 
  Star, 
  Clock,
  Users,
  Zap,
  ChevronRight,
  RefreshCw,
  Play,
  Pause,
  Square,
  Timer
} from 'lucide-react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

const FLASK_BASE_URL = "http://localhost:5001";

interface DrillRecommendation {
  title: string;
  description: string;
  type: string;
  difficulty: string;
  duration: string;
  equipment?: string[];
  priority: number;
  progression_tips?: string[];
}

interface OpponentAnalysis {
  strengths: string[];
  weaknesses: string[];
  recommendedStrategies: string[];
  confidenceLevel: number;
}

interface CoachingInsightsProps {
  analysisData?: {
    prediction?: string;
    confidence?: string;
    overallScore?: string;
    [key: string]: unknown;
  };
  className?: string;
}

interface DrillTimer {
  drillIndex: number;
  totalSeconds: number;
  remainingSeconds: number;
  isActive: boolean;
  isPaused: boolean;
}

export default function CoachingInsights({ analysisData, className = '' }: CoachingInsightsProps) {
  const [drillRecommendations, setDrillRecommendations] = useState<DrillRecommendation[]>([]);
  const [opponentAnalysis, setOpponentAnalysis] = useState<OpponentAnalysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTimer, setActiveTimer] = useState<DrillTimer | null>(null);

  useEffect(() => {
    if (analysisData) {
      loadCoachingInsights();
    }
  }, [analysisData]); // eslint-disable-line react-hooks/exhaustive-deps

  // Parse duration string to seconds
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
    const drill = drillRecommendations[drillIndex];
    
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
  }, [drillRecommendations]);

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

  const loadCoachingInsights = async () => {
    try {
      setLoading(true);
      setError(null);

      // Load drill recommendations based on analysis
      const recommendationsResponse = await fetch(`${FLASK_BASE_URL}/coaching/recommendations`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          analysis_data: analysisData
        })
      });

      if (recommendationsResponse.ok) {
        const recommendationsData = await recommendationsResponse.json();
        console.log('Recommendations response:', recommendationsData);
        // Handle both direct array and nested data structure
        const recommendations = recommendationsData.recommendations || recommendationsData.data?.recommendations || [];
        console.log('Parsed recommendations:', recommendations);
        setDrillRecommendations(recommendations);
      } else {
        console.warn('Failed to load recommendations:', recommendationsResponse.status);
      }

      // Load opponent analysis if available
      const opponentResponse = await fetch(`${FLASK_BASE_URL}/coaching/opponent-analysis`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          analysis_data: analysisData
        })
      });

      if (opponentResponse.ok) {
        const opponentData = await opponentResponse.json();
        console.log('Opponent analysis response:', opponentData);
        // Handle the response format from backend
        const analysis = opponentData.data || opponentData;
        setOpponentAnalysis(analysis);
      } else {
        console.warn('Failed to load opponent analysis:', opponentResponse.status);
      }

    } catch (err) {
      console.error('Failed to load coaching insights:', err);
      setError('Failed to load coaching insights. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const getPriorityColor = (priority: number | string) => {
    const priorityLevel = typeof priority === 'number' 
      ? (priority >= 8 ? 'high' : priority >= 5 ? 'medium' : 'low')
      : priority;
    
    switch (priorityLevel) {
      case 'high': return 'bg-red-100 text-red-800 border-red-200';
      case 'medium': return 'bg-yellow-100 text-yellow-800 border-yellow-200';
      case 'low': return 'bg-green-100 text-green-800 border-green-200';
      default: return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getDifficultyColor = (level: string) => {
    switch (level.toLowerCase()) {
      case 'beginner': return 'bg-green-100 text-green-800';
      case 'intermediate': return 'bg-yellow-100 text-yellow-800';
      case 'advanced': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  if (loading) {
    return (
      <div className={`space-y-6 ${className}`}>
        <Card>
          <CardContent className="flex items-center justify-center py-8">
            <div className="flex items-center gap-3">
              <RefreshCw className="w-6 h-6 animate-spin text-blue-600" />
              <span className="text-lg font-medium text-gray-700">Loading coaching insights...</span>
            </div>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className={`space-y-6 ${className}`}>
      {error && (
        <Card className="border-red-200 bg-red-50">
          <CardContent className="pt-6">
            <div className="flex items-center gap-2 text-red-700">
              <AlertTriangle className="w-5 h-5" />
              <span>{error}</span>
              <Button 
                onClick={loadCoachingInsights} 
                variant="outline" 
                size="sm" 
                className="ml-auto"
              >
                Retry
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Drill Recommendations */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Target className="w-5 h-5 text-blue-600" />
            Personalized Drill Recommendations
          </CardTitle>
          <CardDescription>
            Based on your performance analysis, here are targeted exercises to improve your technique
          </CardDescription>
        </CardHeader>
        <CardContent>
          {/* Global Timer Status */}
          {activeTimer && (
            <div className="mb-6 p-4 bg-gradient-to-r from-green-50 to-emerald-50 border border-green-200 rounded-lg">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse" />
                  <span className="font-semibold text-green-800">
                    Active Drill: {drillRecommendations[activeTimer.drillIndex]?.title}
                  </span>
                </div>
                <div className="text-lg font-bold text-green-600">
                  {formatTime(activeTimer.remainingSeconds)}
                </div>
              </div>
            </div>
          )}
          
          {!activeTimer && drillRecommendations.length > 0 && (
            <div className="mb-4 p-3 bg-blue-50 border border-blue-200 rounded-lg">
              <p className="text-sm text-blue-700 text-center">
                💡 Click "Start Drill" on any recommendation to begin a timed practice session
              </p>
            </div>
          )}
          
          {drillRecommendations.length > 0 ? (
            <div className="space-y-4">
              <AnimatePresence>
                {drillRecommendations.slice(0, 3).map((drill, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="border rounded-lg p-4 hover:shadow-md transition-shadow"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <h4 className="font-semibold text-gray-800">{drill.title}</h4>
                        <p className="text-sm text-gray-600 mt-1">Type: {drill.type}</p>
                      </div>
                      <div className="flex flex-col items-end gap-2">
                        <Badge className={getPriorityColor(drill.priority)}>
                          {typeof drill.priority === 'number' 
                            ? (drill.priority >= 8 ? 'high' : drill.priority >= 5 ? 'medium' : 'low')
                            : drill.priority
                          } priority
                        </Badge>
                        <Badge variant="outline" className={getDifficultyColor(drill.difficulty)}>
                          {drill.difficulty}
                        </Badge>
                      </div>
                    </div>
                    
                    <p className="text-gray-700 text-sm mb-3">{drill.description}</p>
                    
                    {drill.equipment && drill.equipment.length > 0 && (
                      <div className="mb-3">
                        <p className="text-xs text-gray-500 mb-1">Equipment needed:</p>
                        <div className="flex flex-wrap gap-1">
                          {drill.equipment.map((item, idx) => (
                            <span key={idx} className="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs">
                              {item}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    
                    {/* Timer Display */}
                    {activeTimer && activeTimer.drillIndex === index && (
                      <div className="mb-4 p-4 bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-lg">
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-2">
                            <Timer className="w-5 h-5 text-blue-600" />
                            <span className="font-semibold text-blue-800">Drill in Progress</span>
                          </div>
                          <div className="text-2xl font-bold text-blue-600">
                            {formatTime(activeTimer.remainingSeconds)}
                          </div>
                        </div>
                        
                        {/* Progress Bar */}
                        <div className="w-full bg-blue-100 rounded-full h-2 mb-3">
                          <div 
                            className="bg-gradient-to-r from-blue-500 to-indigo-500 h-2 rounded-full transition-all duration-1000"
                            style={{ 
                              width: `${((activeTimer.totalSeconds - activeTimer.remainingSeconds) / activeTimer.totalSeconds) * 100}%` 
                            }}
                          />
                        </div>
                        
                        {/* Timer Controls */}
                        <div className="flex items-center gap-2">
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
                      </div>
                    )}
                    
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-4 text-sm text-gray-500">
                        <div className="flex items-center gap-1">
                          <Clock className="w-4 h-4" />
                          <span>{drill.duration}</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <Star className="w-4 h-4 text-yellow-500" />
                          <span>Recommended</span>
                        </div>
                      </div>
                      
                      {activeTimer && activeTimer.drillIndex === index ? (
                        <Badge variant="secondary" className="flex items-center gap-1">
                          <Timer className="w-3 h-3" />
                          Active
                        </Badge>
                      ) : (
                        <Button 
                          size="sm" 
                          variant="outline"
                          onClick={() => startDrill(index, drill)}
                          disabled={activeTimer !== null}
                        >
                          Start Drill
                          <ChevronRight className="w-4 h-4 ml-1" />
                        </Button>
                      )}
                    </div>
                  </motion.div>
                ))}
              </AnimatePresence>
              
              {drillRecommendations.length > 3 && (
                <div className="text-center pt-2">
                  <Button variant="outline" size="sm">
                    View All Recommendations ({drillRecommendations.length})
                  </Button>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-6">
              <Target className="w-12 h-12 text-gray-400 mx-auto mb-3" />
              <p className="text-gray-600">No specific drill recommendations available yet.</p>
              <p className="text-sm text-gray-500 mt-1">Complete more analysis sessions to get personalized recommendations.</p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Opponent Analysis */}
      {opponentAnalysis && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Users className="w-5 h-5 text-purple-600" />
              Opponent Analysis & Strategy
            </CardTitle>
            <CardDescription>
              Strategic insights based on opponent playing patterns
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-6">
              {/* Opponent Strengths */}
              <div>
                <h4 className="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-green-600" />
                  Opponent Strengths
                </h4>
                <ul className="space-y-2">
                  {opponentAnalysis.strengths.map((strength, index) => (
                    <li key={index} className="flex items-start gap-2 text-sm">
                      <CheckCircle className="w-4 h-4 text-green-600 mt-0.5 flex-shrink-0" />
                      <span className="text-gray-700">{strength}</span>
                    </li>
                  ))}
                </ul>
              </div>

              {/* Opponent Weaknesses */}
              <div>
                <h4 className="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                  <Zap className="w-4 h-4 text-orange-600" />
                  Exploit These Weaknesses
                </h4>
                <ul className="space-y-2">
                  {opponentAnalysis.weaknesses.map((weakness, index) => (
                    <li key={index} className="flex items-start gap-2 text-sm">
                      <AlertTriangle className="w-4 h-4 text-orange-600 mt-0.5 flex-shrink-0" />
                      <span className="text-gray-700">{weakness}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Recommended Strategies */}
            <div className="mt-6">
              <h4 className="font-semibold text-gray-800 mb-3 flex items-center gap-2">
                <Target className="w-4 h-4 text-blue-600" />
                Recommended Strategies
              </h4>
              <div className="grid gap-3">
                {opponentAnalysis.recommendedStrategies.map((strategy, index) => (
                  <div key={index} className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                    <p className="text-sm text-blue-800">{strategy}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Confidence Level */}
            <div className="mt-4 pt-4 border-t">
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-600">Analysis Confidence</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-gradient-to-r from-blue-500 to-green-500 transition-all duration-500"
                      style={{ width: `${opponentAnalysis.confidenceLevel}%` }}
                    />
                  </div>
                  <span className="text-sm font-medium text-gray-700">
                    {opponentAnalysis.confidenceLevel}%
                  </span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}


    </div>
  );
}