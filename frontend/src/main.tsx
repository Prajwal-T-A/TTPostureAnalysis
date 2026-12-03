import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import LandingPage from './LandingPage';
import App from './App';
import PosturePage from './PosturePage';
import StrokeTimingPage from './StrokeTimingPage';
import CoachingDashboard from './CoachingDashboard';
import TestCoachingDashboard from './TestCoachingDashboard';
import ErrorBoundary from './ErrorBoundary';
import './index.css';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/app" element={<App />} />
        <Route path="/posture" element={<PosturePage />} />
        <Route path="/stroke-timing" element={<StrokeTimingPage />} />
        <Route path="/coaching" element={
          <ErrorBoundary>
            <CoachingDashboard />
          </ErrorBoundary>
        } />
        <Route path="/coaching-test" element={<TestCoachingDashboard />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>
);
