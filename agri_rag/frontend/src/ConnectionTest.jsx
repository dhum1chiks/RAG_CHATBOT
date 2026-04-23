import { useState } from 'react';

const ConnectionTest = () => {
  const [testResult, setTestResult] = useState(null);
  const [testing, setTesting] = useState(false);

  const API_KEY = 'J3YMOgU17l-Jk8qJHau2aCzhG4ISLvFALfZDb9wLHVk';
  const API_BASE = 'http://localhost:8001';

  const testConnection = async () => {
    setTesting(true);
    setTestResult(null);

    try {
      console.log('Testing connection to:', `${API_BASE}/api/health`);
      
      const response = await fetch(`${API_BASE}/api/health`, {
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${API_KEY}`,
          'Content-Type': 'application/json'
        }
      });

      console.log('Response status:', response.status);
      console.log('Response headers:', [...response.headers.entries()]);

      if (response.ok) {
        const data = await response.json();
        setTestResult({
          success: true,
          status: response.status,
          data: data
        });
      } else {
        setTestResult({
          success: false,
          status: response.status,
          error: `HTTP ${response.status}: ${response.statusText}`
        });
      }
    } catch (error) {
      console.error('Connection test failed:', error);
      setTestResult({
        success: false,
        error: error.message,
        type: error.name
      });
    } finally {
      setTesting(false);
    }
  };

  return (
    <div style={{ 
      position: 'fixed', 
      top: '10px', 
      right: '10px', 
      background: 'white', 
      padding: '16px', 
      border: '1px solid #ccc', 
      borderRadius: '8px',
      boxShadow: '0 2px 8px rgba(0,0,0,0.1)',
      zIndex: 1000,
      maxWidth: '300px'
    }}>
      <h4>Connection Test</h4>
      <button 
        onClick={testConnection} 
        disabled={testing}
        style={{
          padding: '8px 16px',
          background: testing ? '#ccc' : '#007bff',
          color: 'white',
          border: 'none',
          borderRadius: '4px',
          cursor: testing ? 'not-allowed' : 'pointer'
        }}
      >
        {testing ? 'Testing...' : 'Test Backend Connection'}
      </button>
      
      {testResult && (
        <div style={{ 
          marginTop: '12px', 
          padding: '8px', 
          background: testResult.success ? '#d4edda' : '#f8d7da',
          border: `1px solid ${testResult.success ? '#c3e6cb' : '#f5c6cb'}`,
          borderRadius: '4px',
          fontSize: '0.9em'
        }}>
          {testResult.success ? (
            <div>
              <div style={{ color: '#155724', fontWeight: 'bold' }}>✅ Success!</div>
              <div>Status: {testResult.status}</div>
              <div>RAG: {testResult.data.rag_initialized ? '✅' : '❌'}</div>
              <div>Ollama: {testResult.data.ollama_available ? '✅' : '❌'}</div>
            </div>
          ) : (
            <div>
              <div style={{ color: '#721c24', fontWeight: 'bold' }}>❌ Failed</div>
              <div>Error: {testResult.error}</div>
              {testResult.status && <div>Status: {testResult.status}</div>}
              {testResult.type && <div>Type: {testResult.type}</div>}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ConnectionTest;