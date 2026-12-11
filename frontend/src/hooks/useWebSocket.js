import { useState, useEffect, useRef, useCallback } from 'react';

export function useWebSocket(taskId) {
  const [status, setStatus] = useState('idle');
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState('');
  const [message, setMessage] = useState('');
  const [data, setData] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef(null);

  const connect = useCallback((tid) => {
    if (wsRef.current) {
      wsRef.current.close();
    }

    const configuredUrl = import.meta.env.VITE_WS_URL;
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsBase = configuredUrl || `${protocol}//${window.location.host}`;
    const wsUrl = `${wsBase.replace(/\/$/, '')}/ws/${tid}`;

    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
      setStatus('connected');
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        setStatus(msg.status || 'unknown');
        setProgress(msg.progress || 0);
        setStage(msg.stage || '');
        setMessage(msg.message || '');
        setData(msg.data || null);

        // Auto-close on completion
        if (msg.status === 'completed' || msg.status === 'failed') {
          setTimeout(() => ws.close(), 1000);
        }
      } catch (e) {
        console.error('WebSocket parse error:', e);
      }
    };

    ws.onerror = () => {
      setStatus('error');
      setIsConnected(false);
    };

    ws.onclose = () => {
      setIsConnected(false);
    };
  }, []);

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  }, []);

  useEffect(() => {
    if (taskId) {
      connect(taskId);
    }

    return () => disconnect();
  }, [taskId, connect, disconnect]);

  return { status, progress, stage, message, data, isConnected, connect, disconnect };
}
