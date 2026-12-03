import { useState } from 'react';
import { motion } from 'framer-motion';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue, // Import SelectValue
} from '@/components/ui/select';
import { useNavigate } from 'react-router-dom';
import { Button } from '@/components/ui/button';

function LandingPage() {
  const navigate = useNavigate();
  const [analysisType, setAnalysisType] = useState<string>('');
  const [modelType, setModelType] = useState<string>('');

  const handleAnalysisSelection = (value: string) => {
    setAnalysisType(value);
    setModelType(''); // Reset model type when analysis type changes
  };

  const handleProceed = () => {
    if (analysisType === 'pose-comparison') {
      navigate('/app');
    } else if (analysisType === 'posture-analysis') {
      if (modelType) {
        navigate(`/posture?model=${modelType}`);
      } else {
        alert('Please select a model type.');
      }
    } else if (analysisType === 'coaching-dashboard') {
      navigate('/coaching');
    } else if (analysisType === 'stroke-timing') {
      navigate('/stroke-timing');
    }
  };

  return (
    <div className="fixed inset-0 w-screen h-screen bg-cover bg-center bg-no-repeat flex items-center justify-center text-center" style={{ backgroundImage: "url('src/images/background.jpg')" }}>
      <div className="absolute inset-0 bg-black bg-opacity-50"></div>
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.8, ease: 'easeInOut' }}
        className="relative z-10 w-full max-w-3xl px-4 py-8 space-y-8"
      >
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: 'easeOut' }}
          className="text-center space-y-4"
        >
          <h1 className="text-5xl font-bold text-white drop-shadow-lg">
            Table Tennis Posture Analysis
          </h1>
          <p className="text-xl text-gray-200 max-w-2xl mx-auto drop-shadow-md">
            Choose your analysis type below to get started with AI-powered insights.
          </p>
        </motion.div>

        {/* Dropdown Menus & Button */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, ease: 'easeOut' }}
          className="flex flex-col items-center space-y-6"
        >
          {/* Analysis Type Dropdown */}
          {/* ✅ FIX: Added value prop and used SelectValue for placeholder */}
          <Select value={analysisType} onValueChange={handleAnalysisSelection}>
            <SelectTrigger className="w-full max-w-md mx-auto bg-white text-gray-800 rounded-lg shadow-lg focus:outline-none focus:ring-2 focus:ring-yellow-400">
              <SelectValue placeholder="Select Analysis Type" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="posture-analysis">
                Posture Analysis
              </SelectItem>
              <SelectItem value="pose-comparison">
                Pose Comparison and Feedback
              </SelectItem>
              <SelectItem value="stroke-timing">
                Stroke Timing Analyzer
              </SelectItem>
              <SelectItem value="coaching-dashboard">
                AI Coaching Dashboard
              </SelectItem>
            </SelectContent>
          </Select>

          {/* Conditional Model Type Dropdown */}
          {analysisType === 'posture-analysis' && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              transition={{ duration: 0.4, ease: 'easeOut' }}
              className="w-full max-w-md"
            >
              {/* ✅ FIX: Added value prop and used SelectValue for placeholder */}
              <Select value={modelType} onValueChange={setModelType}>
                <SelectTrigger className="w-full bg-white text-gray-800 rounded-lg shadow-lg focus:outline-none focus:ring-2 focus:ring-yellow-400">
                  <SelectValue placeholder="Select Model Type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="fronthand">Fronthand Model</SelectItem>
                  <SelectItem value="backhand">Backhand Model</SelectItem>
                </SelectContent>
              </Select>
            </motion.div>
          )}

          {/* Proceed Button */}
          {analysisType && (
            <motion.div
              initial={{ opacity: 0, scale: 0.8 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.4, ease: 'easeOut' }}
            >
              <Button
                onClick={handleProceed}
                className="px-8 py-3 bg-gradient-to-r from-yellow-400 to-orange-500 text-white font-bold rounded-lg shadow-lg hover:scale-105 transition-transform"
                disabled={analysisType === 'posture-analysis' && !modelType} 
              >
                Proceed to Analysis
              </Button>
            </motion.div>
          )}
        </motion.div>
      </motion.div>
    </div>
  );
}

export default LandingPage;