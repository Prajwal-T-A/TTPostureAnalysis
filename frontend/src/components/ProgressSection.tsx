import React from 'react';
import { motion } from 'framer-motion';
import { Card } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { Badge } from '@/components/ui/badge';
import { PoseData } from '@/types';
import { Activity, Target, TrendingUp } from 'lucide-react';

interface ProgressSectionProps {
  poseData: PoseData | null;
  isAnalyzing: boolean;
}

export const ProgressSection: React.FC<ProgressSectionProps> = ({
  poseData,
  isAnalyzing,
}) => {
  if (!poseData && !isAnalyzing) return null;

  const MetricCard = ({ 
    title, 
    value, 
    unit, 
    icon: Icon, 
    color 
  }: {
    title: string;
    value: number;
    unit: string;
    icon: any;
    color: string;
  }) => (
    <Card className="p-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-2">
          <Icon className={`w-5 h-5 ${color}`} />
          <span className="font-medium">{title}</span>
        </div>
        <Badge variant="outline">
          {value.toFixed(1)}{unit}
        </Badge>
      </div>
      <div className="mt-2">
        <Progress 
          value={Math.min(value, 100)} 
          className="h-2"
        />
      </div>
    </Card>
  );

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-4"
    >
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Real-time Analysis</h3>
        {isAnalyzing && (
          <Badge className="bg-green-100 text-green-800">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse mr-2" />
            Processing
          </Badge>
        )}
      </div>

      {poseData && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {Object.entries(poseData.angles).slice(0, 3).map(([key, value]) => (
            <MetricCard
              key={key}
              title={key.replace(/([A-Z])/g, ' $1').trim()}
              value={value}
              unit="°"
              icon={Activity}
              color="text-blue-500"
            />
          ))}
        </div>
      )}

      {poseData && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
          {Object.entries(poseData.alignment).slice(0, 2).map(([key, value]) => (
            <MetricCard
              key={key}
              title={`${key.replace(/([A-Z])/g, ' $1').trim()} Alignment`}
              value={value * 100}
              unit="%"
              icon={Target}
              color="text-teal-500"
            />
          ))}
        </div>
      )}
    </motion.div>
  );
};