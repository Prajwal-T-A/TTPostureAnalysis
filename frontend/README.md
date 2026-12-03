# 🏓 Table Tennis Posture Analysis - Frontend

A comprehensive React-based web application for analyzing table tennis posture using AI-powered computer vision and IMU data integration. This application provides two main analysis modes: real-time posture validation and pose comparison with feedback.

[![React](https://img.shields.io/badge/React-18.3.1-blue.svg)](https://reactjs.org/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5.3-blue.svg)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-5.4.8-purple.svg)](https://vitejs.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-3.4.13-38B2AC.svg)](https://tailwindcss.com/)

## 🚀 Features

### 🏠 Landing Page
- **Beautiful UI**: Custom background image with overlay effects
- **Navigation**: Smooth routing between analysis modes
- **Animations**: Framer Motion powered transitions
- **Dropdown Selection**: Choose between analysis types

### 🔍 Posture Analysis Mode
- **Real-time Camera**: Live webcam feed for posture detection
- **AI Detection**: Computer vision-based gesture recognition with gesture detection workflow
- **IMU Integration**: CSV file upload for sensor data analysis
- **Instant Results**: Immediate feedback on posture correctness with confidence scoring
- **Side-by-side Layout**: Upload form and results displayed simultaneously
- **Model Selection**: Choose between backhand and fronthand analysis models

### 📊 Pose Comparison & Feedback Mode
- **Dual Video Upload**: Reference and user performance comparison with drag-and-drop interface
- **Video Streaming**: Real-time video feed processing and preview
- **Advanced Analytics**: Detailed metrics and performance scoring with visual charts
- **Interactive Dashboard**: Rich data visualization with step-by-step workflow
- **AI Coaching Integration**: Direct access to coaching dashboard from results

### 🧠 AI Coaching Dashboard
- **Personalized Insights**: AI-generated coaching recommendations and progress tracking
- **Drill Recommendations**: Customized training drills with difficulty levels and equipment requirements
- **Opponent Analysis**: Upload opponent videos to identify weaknesses and develop strategies
- **Strategic Comparisons**: Player vs opponent analysis with tactical advantages
- **Progress Metrics**: Track overall accuracy, sessions completed, and improvement trends
- **Report Generation**: Comprehensive coaching reports with AI analysis
- **Interactive Chat**: AI coaching assistant for real-time feedback

### Stroke Timing Analyzer

Upload a single-stroke video to estimate **Preparation → Backswing → Forward swing → Follow-through → Recovery**. The results show phase start and end times, individual and total durations, peak wrist speed, and elbow and shoulder angle changes.

The analyzer reads MediaPipe pose landmarks and uses video timestamps, falling back to the reported frame rate when needed. It corrects for image aspect ratio, normalizes movement to torso size, and smooths frame-to-frame noise. Wrist direction changes, the main speed peak, and steady intervals help locate the phase boundaries.

**Run locally.** Use the project's installed frontend dependencies and a Python environment with OpenCV, NumPy, Flask, and MediaPipe's `mp.solutions` API. From the repository root, start the backend and frontend in separate terminals.

```sh
cd backend
python app.py
```

```sh
cd frontend
npm run dev
```

Open `http://localhost:5173`, select **Stroke Timing Analyzer**, choose the dominant hand, and upload an MP4, MOV, WebM, or AVI clip of up to 50 MB and 3,600 decoded frames. The UI sends multipart `video` and `dominant_hand` to `POST /stroke-timing/analyze`. It uses Flask at `http://localhost:5001` by default. Set `VITE_API_BASE_URL` before starting Vite to use a different API address.

**Known limits.** Use a fixed camera and keep the playing arm, shoulders, and hips visible throughout the stroke. Wrist speed is a camera-plane estimate in body lengths per second. Exact racket–ball contact is outside scope. Clips with insufficient landmarks or ambiguous movement return a low-quality result without phase timings. Accuracy on labeled table-tennis footage remains unverified.

### 🎯 Advanced Features
- **Multi-Model Support**: Different AI models for backhand and fronthand analysis
- **Real-time Streaming**: Live video processing and analysis
- **Interactive Modals**: Detailed drill instructions and progression tips
- **Responsive Design**: Optimized for desktop and mobile devices
- **Error Handling**: Comprehensive error messages and retry mechanisms

## 🏗️ Project Structure

```
src/
├── components/           # Reusable UI components
│   ├── ui/              # Shadcn/ui component library (40+ components)
│   ├── AnalyzeButton.tsx    # Analysis trigger component
│   ├── ChatWidget.tsx       # AI coaching chat interface
│   ├── CoachingInsights.tsx # Coaching recommendations display
│   ├── FeedbackPanel.tsx    # Results feedback display
│   ├── ProgressSection.tsx  # Real-time progress indicators
│   ├── ResultsDashboard.tsx # Analytics dashboard
│   ├── VideoPlayer.tsx      # Video streaming component
│   └── VideoUpload.tsx      # File upload interface
├── hooks/               # Custom React hooks
│   └── use-toast.ts     # Toast notification hook
├── images/              # Static assets
│   └── background.jpg   # Landing page background
├── lib/                 # Utility functions
│   └── utils.ts         # Common utilities and helpers
├── types/               # TypeScript type definitions
│   └── index.ts         # Application interfaces
├── App.tsx              # Pose comparison main component
├── CoachingDashboard.tsx    # AI coaching dashboard
├── DebugDashboard.tsx       # Development debugging interface
├── ErrorBoundary.tsx        # Error handling component
├── LandingPage.tsx          # Application entry point
├── PosturePage.tsx          # Posture analysis component
├── TestCoachingDashboard.tsx # Testing component
└── main.tsx             # React application bootstrap
```

## 🎨 UI Components Library

Built with **Shadcn/ui** and **Radix UI** primitives:

- **Layout**: Cards, Separators, Scroll Areas
- **Forms**: Inputs, Buttons, Selects, Checkboxes
- **Feedback**: Alerts, Toasts, Progress, Badges
- **Navigation**: Tabs, Accordion, Context Menus
- **Data Display**: Tables, Charts (Recharts integration)
- **Overlays**: Dialogs, Popovers, Tooltips, Sheets

## 🛠 Technical Architecture

### Frontend Architecture
```
Frontend (React + TypeScript)
├── 🎨 UI Layer
│   ├── Shadcn/UI Components
│   ├── Tailwind CSS Styling
│   ├── Framer Motion Animations
│   └── Responsive Design System
├── 🔄 State Management
│   ├── React Context API
│   ├── Local State with Hooks
│   └── Form State Management
├── 🌐 Routing
│   ├── React Router DOM
│   ├── Protected Routes
│   └── Navigation Components
├── 📡 API Integration
│   ├── RESTful API Calls
│   ├── Real-time Streaming
│   ├── File Upload Handling
│   └── Error Handling
└── 🎯 Core Features
    ├── Video Processing
    ├── Camera Integration
    ├── AI Model Interface
    └── Data Visualization
```

### Backend Integration
```
Flask Backend (localhost:5001)
├── 🤖 AI Models
│   ├── Posture Analysis Model
│   ├── Pose Comparison Model
│   ├── Coaching AI Engine
│   └── Opponent Analysis Model
├── 📹 Video Processing
│   ├── Real-time Streaming
│   ├── Frame Analysis
│   ├── Motion Detection
│   └── Format Conversion
├── 💾 Data Management
│   ├── IMU Sensor Data
│   ├── Video Storage
│   ├── Analysis Results
│   └── User Progress
└── 🔌 API Endpoints
    ├── Analysis Endpoints
    ├── Streaming Endpoints
    ├── Coaching Endpoints
    └── Chat Endpoints
```

### Data Flow Architecture
```
User Input → Frontend Processing → API Request → Backend Analysis → ML Model → Results → UI Update
     ↓              ↓                 ↓              ↓              ↓          ↓         ↓
Video/IMU → Validation/Preview → HTTP/WebSocket → Video Processing → AI Analysis → JSON Response → Real-time UI
```

## 🧩 Component Architecture

### Core Pages
- **`LandingPage.tsx`**: Main entry point with navigation and feature overview
- **`PosturePage.tsx`**: Real-time posture analysis with webcam integration
- **`App.tsx`**: Pose comparison with video upload and AI analysis
- **`CoachingDashboard.tsx`**: Comprehensive AI coaching system
- **`TestCoachingDashboard.tsx`**: Development testing environment
- **`DebugDashboard.tsx`**: Debugging and development tools

### Feature Components
- **`VideoPlayer.tsx`**: Advanced video playback with controls and streaming
- **`VideoUpload.tsx`**: Drag-and-drop video upload with validation
- **`AnalyzeButton.tsx`**: Smart analysis trigger with loading states
- **`ResultsDashboard.tsx`**: Interactive data visualization and metrics
- **`FeedbackPanel.tsx`**: AI-generated recommendations and insights
- **`ProgressSection.tsx`**: Performance tracking and improvement metrics
- **`CoachingInsights.tsx`**: AI coaching recommendations and drill suggestions
- **`ChatWidget.tsx`**: Real-time AI coaching chat interface

### UI Infrastructure
- **`ui/`**: 40+ Shadcn/UI components for consistent design
- **`hooks/`**: Custom React hooks for state management
- **`lib/`**: Utility functions and helper modules
- **`types/`**: TypeScript type definitions and interfaces

### State Management
- **Local State**: React hooks for component-level state
- **Context API**: Shared state for video processing and analysis
- **Props Flow**: Efficient data passing between components
- **Event Handling**: User interactions and API responses

## 🚀 Getting Started

### Prerequisites
- Node.js 16+ 
- npm or yarn package manager

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/pkheria7/TableTennisPostureAnalysis.git
   cd TableTennisPostureAnalysis
   git checkout frontend
   ```

2. **Install dependencies**
   ```bash
   npm install
   # or
   yarn install
   ```

3. **Start the development server**
   ```bash
   npm run dev
   # or
   yarn dev
   ```

4. **Open your browser**
   Navigate to `http://localhost:5173`

### Build for Production

```bash
npm run build
# or
yarn build
```

## 🔌 Backend Integration

The frontend communicates with a Flask backend server running on `http://localhost:5001`:

### API Endpoints

#### Posture Analysis
- `POST /detect` - Trigger gesture detection from webcam
- `POST /predict` - Analyze uploaded IMU data with model selection

#### Pose Comparison  
- `POST /comparison/upload` - Upload reference and user videos
- `POST /comparison/upload_single` - Upload single video for analysis
- `POST /comparison/analyze` - Compare poses and generate feedback
- `GET /comparison/video_feed_1` - Reference video stream
- `GET /comparison/video_feed_2` - User video stream
- `GET /comparison/stream_status` - Check streaming status

#### AI Coaching
- `GET /coaching/insights` - Retrieve AI-generated coaching insights
- `GET /coaching/progress` - Get player progress metrics
- `GET /coaching/recommendations` - Fetch personalized drill recommendations
- `POST /coaching/reports` - Generate comprehensive coaching reports
- `GET /coaching/health` - Health check endpoint

#### Opponent Analysis
- `POST /coaching/opponent/analyze` - Analyze opponent videos
- `GET /coaching/opponent/sessions` - List opponent analysis sessions
- `POST /coaching/opponent/compare` - Compare player vs opponent strategies

#### Chat & Support
- `POST /chat` - AI coaching chat interactions
- `GET /chat/history` - Retrieve chat conversation history

### Data Flow
1. **File Upload**: Videos/CSV files sent via FormData with drag-and-drop support
2. **Processing**: Backend performs AI analysis with multiple model options
3. **Real-time Streaming**: Live video feeds processed and displayed
4. **Results**: JSON response with metrics, feedback, and coaching insights
5. **Visualization**: Frontend renders interactive charts and progress tracking
6. **Coaching Integration**: AI-powered recommendations and strategic analysis
7. **Report Generation**: Comprehensive analysis reports with downloadable content

## 📱 Responsive Design

- **Mobile-first**: Optimized for all screen sizes
- **Grid Layouts**: CSS Grid for flexible layouts  
- **Breakpoints**: Tailwind responsive utilities
- **Touch-friendly**: Large buttons and touch targets

## 🎯 Key Features Deep Dive

### 🔍 Posture Analysis Workflow
1. **Camera Access**: Request webcam permissions with error handling
2. **Live Feed**: Display real-time video stream with status indicators
3. **Gesture Detection**: AI-powered posture recognition with detection phases
4. **Data Upload**: IMU sensor data integration with CSV validation
5. **Model Selection**: Choose between backhand/fronthand analysis models
6. **Analysis**: Machine learning prediction with confidence scoring
7. **Results**: Instant feedback with detailed recommendations

### 📊 Pose Comparison Workflow  
1. **Video Upload**: Reference and performance videos with drag-and-drop
2. **Step-by-step Process**: Guided workflow with progress indicators
3. **Real-time Preview**: Live video streaming during analysis
4. **Metrics Calculation**: Joint angles, alignment, and movement analysis
5. **Interactive Visualization**: Charts, graphs, and comparison overlays
6. **AI Feedback**: Generated recommendations and improvement suggestions
7. **Coaching Integration**: Direct access to advanced coaching features

### 🧠 AI Coaching Workflow
1. **Performance Analysis**: Automated video analysis and pattern recognition
2. **Insight Generation**: AI-powered coaching recommendations
3. **Drill Customization**: Personalized training programs with progression
4. **Opponent Analysis**: Strategic analysis of opponent videos
5. **Progress Tracking**: Comprehensive metrics and improvement trends
6. **Report Generation**: Detailed coaching reports with actionable insights
7. **Interactive Chat**: Real-time AI coaching assistance

### 🎮 Opponent Analysis Workflow
1. **Video Upload**: Upload opponent match footage
2. **AI Analysis**: Identify weaknesses and playing patterns
3. **Strategic Comparison**: Player strengths vs opponent weaknesses
4. **Tactical Recommendations**: Specific strategies for competitive advantage
5. **Historical Tracking**: Maintain database of analyzed opponents
6. **Report Integration**: Include opponent analysis in coaching reports

## 🎨 Design System

### Color Palette
- **Primary**: Blue gradient (`from-blue-600 to-teal-600`)
- **Success**: Green (`text-green-600`)
- **Error**: Red (`text-red-600`) 
- **Neutral**: Gray scale (`gray-50` to `gray-900`)

### Typography
- **Headings**: Font weights 600-800
- **Body**: Clean, readable sans-serif
- **Code**: Monospace for technical content

### Animations
- **Page Transitions**: Smooth enter/exit animations
- **Hover Effects**: Subtle scale and shadow changes
- **Loading States**: Spinning indicators and skeletons
- **Results**: Spring-based reveal animations

## 🔧 Development

### Available Scripts

```bash
npm run dev      # Start development server
npm run build    # Build for production  
npm run preview  # Preview production build
npm run lint     # Run ESLint
```

### Code Style
- **ESLint**: Enforced code standards
- **Prettier**: Code formatting (recommended)
- **TypeScript**: Strict type checking enabled

### Project Conventions
- **Components**: PascalCase naming
- **Files**: camelCase for utilities, PascalCase for components
- **Imports**: Absolute imports using `@/` alias
- **Styling**: Tailwind classes, avoid custom CSS

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

