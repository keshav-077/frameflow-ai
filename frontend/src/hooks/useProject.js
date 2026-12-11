import { useState, useCallback } from 'react';
import { uploadFiles, analyzeProject, getProject, approveTimeline } from '../utils/api';

export function useProject() {
  const [projectId, setProjectId] = useState(null);
  const [taskId, setTaskId] = useState(null);
  const [files, setFiles] = useState([]);
  const [queuedFiles, setQueuedFiles] = useState([]);
  const [status, setStatus] = useState('idle'); // idle | uploading | queued | analyzing | completed | approved | failed
  const [timeline, setTimeline] = useState(null);
  const [audioAnalysis, setAudioAnalysis] = useState(null);
  const [error, setError] = useState(null);
  const [isLoading, setIsLoading] = useState(false);

  const addToQueue = useCallback((newFiles) => {
    const fileArray = Array.from(newFiles).map((file, i) => ({
      id: `local_${Date.now()}_${i}`,
      file,
      name: file.name,
      type: file.type,
      size: file.size,
      preview: file.type.startsWith('image/') ? URL.createObjectURL(file) :
               file.type.startsWith('video/') ? URL.createObjectURL(file) : null,
    }));
    setQueuedFiles(prev => [...prev, ...fileArray]);
  }, []);

  const removeFromQueue = useCallback((id) => {
    setQueuedFiles(prev => {
      const file = prev.find(f => f.id === id);
      if (file?.preview) URL.revokeObjectURL(file.preview);
      return prev.filter(f => f.id !== id);
    });
  }, []);

  const clearQueue = useCallback(() => {
    queuedFiles.forEach(f => {
      if (f.preview) URL.revokeObjectURL(f.preview);
    });
    setQueuedFiles([]);
  }, [queuedFiles]);

  const upload = useCallback(async () => {
    if (queuedFiles.length === 0) return;

    setIsLoading(true);
    setStatus('uploading');
    setError(null);

    try {
      const rawFiles = queuedFiles.map(f => f.file);
      const response = await uploadFiles(rawFiles);

      setProjectId(response.project_id);
      setFiles(response.files);
      setStatus('queued');
      clearQueue();

      return response;
    } catch (err) {
      setError(err.message);
      setStatus('failed');
    } finally {
      setIsLoading(false);
    }
  }, [queuedFiles, clearQueue]);

  const analyze = useCallback(async () => {
    if (!projectId) return;

    setIsLoading(true);
    setStatus('analyzing');
    setError(null);

    try {
      const response = await analyzeProject(projectId);
      setTaskId(response.task_id);
      return response;
    } catch (err) {
      setError(err.message);
      setStatus('failed');
    } finally {
      setIsLoading(false);
    }
  }, [projectId]);

  const refreshProject = useCallback(async () => {
    if (!projectId) return;

    try {
      const project = await getProject(projectId);
      setFiles(project.files || []);
      setStatus(project.status);
      setTimeline(project.timeline || null);
      setAudioAnalysis(project.audio_analysis || null);
      return project;
    } catch (err) {
      console.error('Failed to refresh project:', err);
    }
  }, [projectId]);

  const approve = useCallback(async () => {
    if (!projectId) return;

    try {
      await approveTimeline(projectId);
      setStatus('approved');
    } catch (err) {
      setError(err.message);
    }
  }, [projectId]);

  const reset = useCallback(() => {
    setProjectId(null);
    setTaskId(null);
    setFiles([]);
    clearQueue();
    setStatus('idle');
    setTimeline(null);
    setAudioAnalysis(null);
    setError(null);
    setIsLoading(false);
  }, [clearQueue]);

  const handleTimelineData = useCallback((timelineData) => {
    setTimeline(timelineData);
    setAudioAnalysis(timelineData?.audio_analysis || null);
  }, []);

  return {
    projectId, taskId, files, queuedFiles, status, timeline,
    audioAnalysis, error, isLoading,
    addToQueue, removeFromQueue, clearQueue,
    upload, analyze, refreshProject, approve, reset,
    setStatus, handleTimelineData, setError,
  };
}
