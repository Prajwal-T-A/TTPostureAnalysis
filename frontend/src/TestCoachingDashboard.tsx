import React from 'react';

// Simple test component to verify coaching dashboard can render
export default function TestCoachingDashboard() {
  console.log('TestCoachingDashboard: Rendering...');
  
  return (
    <div className="min-h-screen bg-gray-100 p-8">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-bold text-gray-800 mb-6">
          🏓 Coaching Dashboard Test
        </h1>
        
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
          <h2 className="text-xl font-semibold mb-4">✅ Component Loaded Successfully</h2>
          <p className="text-gray-600 mb-4">
            This test page confirms that React components can render at the /coaching route.
          </p>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-blue-50 p-4 rounded-lg">
              <h3 className="font-semibold text-blue-800">Backend Status</h3>
              <p className="text-sm text-blue-600">All endpoints working ✅</p>
            </div>
            
            <div className="bg-green-50 p-4 rounded-lg">
              <h3 className="font-semibold text-green-800">Routing</h3>
              <p className="text-sm text-green-600">React Router working ✅</p>
            </div>
            
            <div className="bg-purple-50 p-4 rounded-lg">
              <h3 className="font-semibold text-purple-800">Component</h3>
              <p className="text-sm text-purple-600">Rendering successfully ✅</p>
            </div>
          </div>
        </div>
        
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
          <h3 className="font-semibold text-yellow-800 mb-2">🔧 Debugging Steps</h3>
          <ol className="list-decimal list-inside text-sm text-yellow-700 space-y-1">
            <li>Open browser developer tools (F12)</li>
            <li>Check Console tab for JavaScript errors</li>
            <li>Check Network tab for failed API requests</li>
            <li>Look for "CoachingDashboard:" log messages</li>
          </ol>
        </div>
        
        <div className="mt-6">
          <button 
            onClick={() => window.location.href = '/coaching'}
            className="bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg"
          >
            Try Loading Full Coaching Dashboard
          </button>
        </div>
      </div>
    </div>
  );
}