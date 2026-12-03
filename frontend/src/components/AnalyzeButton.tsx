import React from 'react';
import { motion } from 'framer-motion';
import { Button } from '@/components/ui/button';
import { Play, Loader2 } from 'lucide-react';

interface AnalyzeButtonProps {
  onAnalyze: () => void;
  isAnalyzing: boolean;
  disabled: boolean;
}

export const AnalyzeButton: React.FC<AnalyzeButtonProps> = ({
  onAnalyze,
  isAnalyzing,
  disabled,
}) => {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      className="flex justify-center"
    >
      <Button
        onClick={onAnalyze}
        disabled={disabled || isAnalyzing}
        className="px-8 py-3 text-lg font-semibold bg-gradient-to-r from-blue-600 to-teal-600 hover:from-blue-700 hover:to-teal-700 transform transition-all duration-200 hover:scale-105"
      >
        {isAnalyzing ? (
          <>
            <Loader2 className="w-5 h-5 mr-2 animate-spin" />
            Analyzing Performance...
          </>
        ) : (
          <>
            <Play className="w-5 h-5 mr-2" />
            Analyze Performance
          </>
        )}
      </Button>
    </motion.div>
  );
};