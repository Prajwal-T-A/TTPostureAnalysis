import React from 'react';
import { motion } from 'framer-motion';
import { Card } from '@/components/ui/card';

interface VideoPlayerProps {
  title: string;
  streamUrl: string;
  isActive: boolean;
}

export const VideoPlayer: React.FC<VideoPlayerProps> = ({
  title,
  streamUrl,
  isActive,
}) => {
  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.3 }}
    >
      <Card className="overflow-hidden">
        <div className="p-4 bg-gradient-to-r from-gray-50 to-gray-100 border-b">
          <div className="flex justify-between items-center">
            <h3 className="font-semibold text-lg">{title}</h3>
          </div>
        </div>
        
        <div className="relative aspect-video bg-black">
          {isActive ? (
            <img
              src={streamUrl}
              alt={`${title} stream`}
              className="w-full h-full object-cover"
              style={{ imageRendering: 'auto' }}
            />
          ) : (
            <div className="flex items-center justify-center h-full">
              <div className="text-center space-y-2">
                <div className="w-12 h-12 mx-auto bg-gray-700 rounded-full flex items-center justify-center">
                  <div className="w-6 h-6 border-l-4 border-white rounded-full animate-spin" />
                </div>
                <p className="text-gray-400">Waiting for stream...</p>
              </div>
            </div>
          )}
        </div>
      </Card>
    </motion.div>
  );
};