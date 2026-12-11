import { useEffect } from 'react';
import Header from './components/Header';
import UploadZone from './components/UploadZone';
import MediaQueue from './components/MediaQueue';
import ProgressPanel from './components/ProgressPanel';
import Timeline from './components/Timeline';
import TranscriptionPanel from './components/TranscriptionPanel';
import SmartCropPreview from './components/SmartCropPreview';
import ApprovalPanel from './components/ApprovalPanel';
import { useProject } from './hooks/useProject';
import { useWebSocket } from './hooks/useWebSocket';
import { Zap, Upload, Sparkles } from 'lucide-react';
import './App.css';

function App() {
  const project = useProject();
  const ws = useWebSocket(project.taskId);

  // When WebSocket receives completed data, update project
  useEffect(() => {
    if (ws.status === 'completed' && ws.data?.timeline) {
      project.handleTimelineData(ws.data.timeline);
      project.setStatus('completed');
    } else if (ws.status === 'failed') {
      project.setStatus('failed');
      project.setError(ws.message);
    }
  }, [ws.status, ws.data]);

  const handleAnalyze = async () => {
    if (project.queuedFiles.length > 0 && !project.projectId) {
      const uploadResult = await project.upload();
      if (uploadResult) {
        setTimeout(async () => {
          await project.analyze();
        }, 300);
      }
    } else if (project.projectId) {
      await project.analyze();
    }
  };

  const handleRegenerate = async () => {
    project.setStatus('queued');
    await project.analyze();
  };

  const isAnalyzing = ['analyzing', 'extracting_metadata', 'analyzing_audio',
    'generating_thumbnails', 'generating_timeline', 'transcribing',
    'selecting_highlights', 'smart_cropping', 'adding_subtitles'].includes(project.status) ||
    ['extracting_metadata', 'analyzing_audio', 'generating_thumbnails',
      'generating_timeline', 'transcription', 'highlights',
      'smart_crop'].includes(ws.status);

  const showTimeline = project.timeline || (project.status === 'completed') || (project.status === 'approved');
  const canAnalyze = (project.queuedFiles.length > 0 || project.status === 'queued') && !isAnalyzing;

  // Extract transcription/highlight from timeline data
  const timelineData = project.timeline;
  const transcription = timelineData?.transcription;
  const highlight = timelineData?.highlight;
  const smartCrop = timelineData?.smart_crop;

  return (
    <div className="app">
      <Header onReset={project.reset} />

      <main className="app-main">
        <div className="bg-glow" />

        <div className="app-layout">
          {/* ── Left Panel: Upload & Queue ── */}
          <aside className="panel-left">
            <div className="panel-section">
              <h2 className="section-title">
                <Upload size={16} />
                Media Files
              </h2>

              <UploadZone
                onFilesAdded={project.addToQueue}
                disabled={isAnalyzing || project.status === 'approved'}
              />

              <MediaQueue
                files={project.queuedFiles}
                onRemove={project.removeFromQueue}
                disabled={isAnalyzing}
              />

              {/* Uploaded files list */}
              {project.files.length > 0 && project.queuedFiles.length === 0 && (
                <div className="uploaded-files">
                  <h4 className="uploaded-title">Uploaded Files</h4>
                  {project.files.map(f => (
                    <div key={f.id} className="uploaded-file">
                      <span className={`file-type-dot ${f.file_type}`} />
                      <span className="uploaded-name">{f.original_name}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Analyze button */}
              {canAnalyze && (
                <button
                  className="btn-analyze"
                  onClick={handleAnalyze}
                  disabled={project.isLoading}
                  id="analyze-btn"
                >
                  <Zap size={18} />
                  {project.isLoading ? 'Processing...' : 'Analyze & Generate Timeline'}
                </button>
              )}

              {/* Error */}
              {project.error && (
                <div className="error-banner">
                  {project.error}
                </div>
              )}
            </div>
          </aside>

          {/* ── Right Panel: Timeline & Results ── */}
          <section className="panel-right">
            {/* Progress */}
            {isAnalyzing && (
              <ProgressPanel
                status={ws.status || project.status}
                progress={ws.progress}
                stage={ws.stage}
                message={ws.message || project.status}
              />
            )}

            {/* Timeline */}
            {showTimeline && project.timeline && (
              <>
                <Timeline
                  timeline={project.timeline}
                  audioAnalysis={project.timeline.audio_analysis || project.audioAnalysis}
                />

                {/* Transcription + Highlight */}
                {transcription && (
                  <TranscriptionPanel
                    transcription={transcription}
                    highlight={highlight}
                  />
                )}

                {/* Smart Crop Preview */}
                {smartCrop && (
                  <SmartCropPreview
                    smartCrop={smartCrop}
                    projectId={project.projectId}
                  />
                )}

                <ApprovalPanel
                  timeline={project.timeline}
                  status={project.status}
                  onApprove={project.approve}
                  onRegenerate={handleRegenerate}
                />
              </>
            )}

            {/* Empty state */}
            {!isAnalyzing && !showTimeline && (
              <div className="empty-state">
                <div className="empty-icon">
                  <Sparkles size={48} />
                </div>
                <h3 className="empty-title">AI-Powered Video Editor</h3>
                <p className="empty-desc">
                  Upload your media files and click <strong>Analyze</strong> to trigger the full
                  AI pipeline — transcription, highlight detection, smart cropping, and timeline generation.
                </p>
                <div className="empty-features">
                  <div className="feature">
                    <span className="feature-dot" style={{ background: 'var(--accent-blue)' }} />
                    Audio BPM Detection
                  </div>
                  <div className="feature">
                    <span className="feature-dot" style={{ background: '#ff9cf5' }} />
                    Whisper Transcription
                  </div>
                  <div className="feature">
                    <span className="feature-dot" style={{ background: 'var(--accent-warm)' }} />
                    AI Highlight Selection
                  </div>
                  <div className="feature">
                    <span className="feature-dot" style={{ background: '#6bffd4' }} />
                    Smart 9:16 Crop
                  </div>
                  <div className="feature">
                    <span className="feature-dot" style={{ background: 'var(--accent-primary)' }} />
                    AI Timeline Generation
                  </div>
                  <div className="feature">
                    <span className="feature-dot" style={{ background: 'var(--accent-amber)' }} />
                    Auto Subtitles
                  </div>
                </div>
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}

export default App;
