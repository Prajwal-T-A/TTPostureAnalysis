import React, { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible';
import { AnalysisResult } from '@/types';
import { ChevronDown, ChevronUp, TrendingUp, Target, Activity } from 'lucide-react';

interface ResultsDashboardProps {
  results: AnalysisResult;
}

export const ResultsDashboard: React.FC<ResultsDashboardProps> = ({
  results,
}) => {
  const [expandedCards, setExpandedCards] = useState<Set<string>>(new Set());

  const toggleCard = (metricName: string) => {
    const newExpanded = new Set(expandedCards);
    if (newExpanded.has(metricName)) {
      newExpanded.delete(metricName);
    } else {
      newExpanded.add(metricName);
    }
    setExpandedCards(newExpanded);
  };

  const getScoreColor = (score: number) => {
    if (score >= 80) return 'text-green-600 bg-green-100';
    if (score >= 60) return 'text-yellow-600 bg-yellow-100';
    return 'text-red-600 bg-red-100';
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="space-y-6"
    >
      {/* Overall Score Card */}
      <Card className="p-6">
        <div className="text-center space-y-4">
          <h2 className="text-2xl font-bold">Performance Analysis</h2>
          <div className="flex justify-center">
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.2, type: 'spring', stiffness: 200 }}
              className={`text-6xl font-bold px-6 py-3 rounded-full ${getScoreColor(results.overallScore)}`}
            >
              {results.overallScore}%
            </motion.div>
          </div>
          <p className="text-gray-600 max-w-2xl mx-auto">
            {results.feedback}
          </p>
        </div>
      </Card>

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {results.metrics.map((metric, index) => (
          <motion.div
            key={metric.name}
            initial={{ opacity: 0, x: index % 2 === 0 ? -20 : 20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <Card className="overflow-hidden">
              <Collapsible 
                open={expandedCards.has(metric.name)}
                onOpenChange={() => toggleCard(metric.name)}
              >
                <CollapsibleTrigger asChild>
                  <Button 
                    variant="ghost" 
                    className="w-full p-6 justify-between text-left"
                  >
                    <div className="flex items-center space-x-3">
                      <Activity className="w-5 h-5 text-blue-500" />
                      <div>
                        <h3 className="font-semibold">{metric.name}</h3>
                        <p className="text-sm text-gray-600">{metric.description}</p>
                      </div>
                    </div>
                    {expandedCards.has(metric.name) ? 
                      <ChevronUp className="w-5 h-5" /> : 
                      <ChevronDown className="w-5 h-5" />
                    }
                  </Button>
                </CollapsibleTrigger>

                <CollapsibleContent>
                  <div className="p-6 pt-0 space-y-4">
                    {/* Statistics */}
                    <div className="grid grid-cols-3 gap-4">
                      <div className="text-center">
                        <p className="text-2xl font-bold text-blue-600">
                          {metric.meanError.toFixed(1)}°
                        </p>
                        <p className="text-sm text-gray-600">Mean Error</p>
                      </div>
                      <div className="text-center">
                        <p className="text-2xl font-bold text-red-600">
                          {metric.maxError.toFixed(1)}°
                        </p>
                        <p className="text-sm text-gray-600">Max Error</p>
                      </div>
                      <div className="text-center">
                        <p className="text-2xl font-bold text-green-600">
                          {metric.stdDev.toFixed(1)}°
                        </p>
                        <p className="text-sm text-gray-600">Std Dev</p>
                      </div>
                    </div>

                    {/* Plot */}
                    <AnimatePresence>
                      {metric.plot && (
                        <motion.div
                          initial={{ opacity: 0, height: 0 }}
                          animate={{ opacity: 1, height: 'auto' }}
                          exit={{ opacity: 0, height: 0 }}
                          className="bg-gray-50 p-4 rounded-lg"
                        >
                          <img
                            src={`data:image/png;base64,${metric.plot}`}
                            alt={`${metric.name} comparison plot`}
                            className="w-full h-auto rounded"
                          />
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                </CollapsibleContent>
              </Collapsible>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Recommendations */}
      {results.recommendations.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <Card className="p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center">
              <TrendingUp className="w-5 h-5 mr-2 text-blue-500" />
              Improvement Recommendations
            </h3>
            <div className="space-y-3">
              {results.recommendations.map((recommendation, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, x: -20 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.5 + index * 0.1 }}
                  className="flex items-start space-x-3"
                >
                  <Badge variant="outline" className="mt-1">
                    {index + 1}
                  </Badge>
                  <p className="text-gray-700">{recommendation}</p>
                </motion.div>
              ))}
            </div>
          </Card>
        </motion.div>
      )}
    </motion.div>
  );
};