import { useState, useEffect } from 'react';

const FLASK_BASE_URL = "http://localhost:5001";

export default function DebugDashboard() {
  const [status, setStatus] = useState('Loading...');
  const [data, setData] = useState<any>({});

  useEffect(() => {
    testConnection();
  }, []);

  const testConnection = async () => {
    try {
      setStatus('Testing connection...');
      
      // Test health endpoint
      const healthResponse = await fetch(`${FLASK_BASE_URL}/coaching/health`);
      if (!healthResponse.ok) {
        throw new Error(`Health check failed: ${healthResponse.status}`);
      }
      
      setStatus('Health check OK, testing recommendations...');
      
      // Test recommendations
      const recsResponse = await fetch(`${FLASK_BASE_URL}/coaching/recommendations`);
      if (!recsResponse.ok) {
        throw new Error(`Recommendations failed: ${recsResponse.status}`);
      }
      
      const recsData = await recsResponse.json();
      setData(recsData);
      setStatus('All tests passed!');
      
    } catch (error) {
      setStatus(`Error: ${error}`);
      console.error('Connection test failed:', error);
    }
  };

  return (
    <div style={{ padding: '20px', fontFamily: 'monospace' }}>
      <h1>Debug Dashboard</h1>
      <p><strong>Status:</strong> {status}</p>
      
      {data.data && (
        <div>
          <h2>Recommendations Data:</h2>
          <pre style={{ background: '#f5f5f5', padding: '10px', overflow: 'auto' }}>
            {JSON.stringify(data, null, 2)}
          </pre>
        </div>
      )}
      
      <button onClick={testConnection} style={{ marginTop: '10px', padding: '10px' }}>
        Test Again
      </button>
    </div>
  );
}