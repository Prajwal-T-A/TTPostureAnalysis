import React from 'react';
import { motion } from 'framer-motion';
import { Card } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { MessageSquare, Download, Share2 } from 'lucide-react';

interface FeedbackPanelProps {
  feedback: string;
  overallScore: number;
  onDownload?: () => void;
  onShare?: () => void;
}

export const FeedbackPanel: React.FC<FeedbackPanelProps> = ({
  feedback,
  overallScore,
  onDownload,
  onShare,
}) => {
  const getPerformanceLevel = (score: number) => {
    if (score >= 85) return { label: 'Excellent', color: 'bg-green-500' };
    if (score >= 70) return { label: 'Good', color: 'bg-blue-500' };
    if (score >= 55) return { label: 'Fair', color: 'bg-yellow-500' };
    return { label: 'Needs Improvement', color: 'bg-red-500' };
  };

  const performance = getPerformanceLevel(overallScore);

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ type: 'spring', stiffness: 300, damping: 30 }}
      className="fixed bottom-6 right-6 w-96 max-w-[calc(100vw-3rem)] z-50"
    >
      <Card className="p-6 bg-white/95 backdrop-blur-sm border-2 border-gray-200 shadow-2xl">
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <MessageSquare className="w-5 h-5 text-blue-500" />
              <h3 className="font-semibold">AI Feedback</h3>
            </div>
            <Badge className={`${performance.color} text-white`}>
              {performance.label}
            </Badge>
          </div>

          <div className="space-y-3">
            <div className="text-center">
              <motion.div
                initial={{ scale: 0 }}
                animate={{ scale: 1 }}
                transition={{ delay: 0.2 }}
                className="text-3xl font-bold text-blue-600"
              >
                {overallScore}%
              </motion.div>
              <p className="text-sm text-gray-600">Overall Performance</p>
            </div>

            <div className="border-t pt-3">
              <p className="text-sm text-gray-700 leading-relaxed">
                {feedback}
              </p>
            </div>
          </div>

          <div className="flex space-x-2 pt-2">
            <Button
              variant="outline"
              size="sm"
              onClick={onDownload}
              className="flex-1"
            >
              <Download className="w-4 h-4 mr-1" />
              Export
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={onShare}
              className="flex-1"
            >
              <Share2 className="w-4 h-4 mr-1" />
              Share
            </Button>
          </div>
        </div>
      </Card>
    </motion.div>
  );
};