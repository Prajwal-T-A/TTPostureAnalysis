import React, { useCallback } from 'react';
import { motion } from 'framer-motion';
import { Upload, Film, CheckCircle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card } from '@/components/ui/card';
import { Progress } from '@/components/ui/progress';
import { VideoUploadState } from '@/types';

interface VideoUploadProps {
  uploadState: VideoUploadState;
  onFileUpload: (file: File, type: 'reference' | 'user') => void;
}

export const VideoUpload: React.FC<VideoUploadProps> = ({
  uploadState,
  onFileUpload,
}) => {
  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent, type: 'reference' | 'user') => {
      e.preventDefault();
      const files = Array.from(e.dataTransfer.files);
      const videoFile = files.find((file) =>
        file.type.startsWith('video/')
      );
      if (videoFile) {
        onFileUpload(videoFile, type);
      }
    },
    [onFileUpload]
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>, type: 'reference' | 'user') => {
      const file = e.target.files?.[0];
      if (file) {
        onFileUpload(file, type);
      }
    },
    [onFileUpload]
  );

  const UploadCard = ({ 
    type, 
    file, 
    title 
  }: { 
    type: 'reference' | 'user'; 
    file: File | null; 
    title: string;
  }) => (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card className="p-6 border-2 border-dashed border-gray-300 hover:border-blue-400 transition-colors">
        <div
          onDragOver={handleDragOver}
          onDrop={(e) => handleDrop(e, type)}
          className="flex flex-col items-center justify-center min-h-[200px] space-y-4"
        >
          {file ? (
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              className="flex flex-col items-center space-y-2"
            >
              <CheckCircle className="w-12 h-12 text-green-500" />
              <p className="font-medium text-green-700">{file.name}</p>
              <p className="text-sm text-gray-500">
                {(file.size / 1024 / 1024).toFixed(2)} MB
              </p>
            </motion.div>
          ) : (
            <>
              <Film className="w-12 h-12 text-gray-400" />
              <div className="text-center space-y-2">
                <h3 className="font-semibold text-lg">{title}</h3>
                <p className="text-gray-600">
                  Drag and drop your video here, or click to browse
                </p>
              </div>
              <Button variant="outline" className="relative">
                <Upload className="w-4 h-4 mr-2" />
                Choose File
                <input
                  type="file"
                  accept="video/*"
                  onChange={(e) => handleFileSelect(e, type)}
                  className="absolute inset-0 opacity-0 cursor-pointer"
                />
              </Button>
            </>
          )}
        </div>
      </Card>
    </motion.div>
  );

  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        className="text-center space-y-2"
      >
        <h2 className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-teal-600 bg-clip-text text-transparent">
          Upload Videos for Analysis
        </h2>
        <p className="text-gray-600">
          Upload both reference and user performance videos to begin comparison
        </p>
      </motion.div>

      <div className="grid md:grid-cols-2 gap-6">
        <UploadCard
          type="reference"
          file={uploadState.referenceVideo}
          title="Reference Video"
        />
        <UploadCard
          type="user"
          file={uploadState.userVideo}
          title="Your Performance"
        />
      </div>

      {uploadState.isUploading && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="space-y-2"
        >
          <div className="flex justify-between text-sm">
            <span>Uploading videos...</span>
            <span>{uploadState.uploadProgress}%</span>
          </div>
          <Progress value={uploadState.uploadProgress} className="w-full" />
        </motion.div>
      )}
    </div>
  );
};