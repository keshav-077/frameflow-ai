import { FileSearch, Music, ImageIcon, Wand2, CheckCircle2, AlertCircle, Loader2, Mic, Sparkles, Crop, Type } from 'lucide-react';
import './ProgressPanel.css';

const STAGES = [
  { key: 'metadata', label: 'Metadata', icon: FileSearch, color: 'var(--accent-blue)' },
  { key: 'audio', label: 'Audio', icon: Music, color: 'var(--accent-amber)' },
  { key: 'thumbnails', label: 'Thumbnails', icon: ImageIcon, color: 'var(--accent-secondary)' },
  { key: 'transcription', label: 'Transcription', icon: Mic, color: '#ff9cf5' },
  { key: 'highlights', label: 'Highlights', icon: Sparkles, color: 'var(--accent-warm)' },
  { key: 'smart_crop', label: 'Smart Crop', icon: Crop, color: '#6bffd4' },
  { key: 'ai_timeline', label: 'AI Timeline', icon: Wand2, color: 'var(--accent-primary)' },
  { key: 'complete', label: 'Complete', icon: CheckCircle2, color: 'var(--accent-secondary)' },
];

export default function ProgressPanel({ status, progress, stage, message }) {
  if (!status || status === 'idle' || status === 'queued') return null;

  const isError = status === 'failed';
  const isComplete = status === 'completed';
  const currentStageIdx = STAGES.findIndex(s => s.key === stage);

  return (
    <div className={`progress-panel ${isError ? 'error' : ''} ${isComplete ? 'complete' : ''}`} id="progress-panel">
      <div className="progress-header">
        <h3 className="progress-title">
          {isError ? (
            <><AlertCircle size={16} /> Analysis Failed</>
          ) : isComplete ? (
            <><CheckCircle2 size={16} /> Analysis Complete</>
          ) : (
            <><Loader2 size={16} className="spinning" /> Analyzing...</>
          )}
        </h3>
        <span className="progress-percent">{progress}%</span>
      </div>

      {/* Progress bar */}
      <div className="progress-bar-container">
        <div
          className="progress-bar-fill"
          style={{ width: `${progress}%` }}
        >
          <div className="progress-bar-shine" />
        </div>
      </div>

      {/* Stage message */}
      <p className="progress-message">{message}</p>

      {/* Stage indicators */}
      <div className="progress-stages">
        {STAGES.map((s, idx) => {
          const Icon = s.icon;
          const isActive = s.key === stage;
          const isDone = idx < currentStageIdx || isComplete;

          return (
            <div
              key={s.key}
              className={`progress-stage ${isActive ? 'active' : ''} ${isDone ? 'done' : ''}`}
            >
              <div
                className="stage-icon"
                style={{
                  '--stage-color': s.color,
                  background: isDone || isActive ? s.color : 'var(--bg-tertiary)'
                }}
              >
                <Icon size={14} />
              </div>
              <span className="stage-label">{s.label}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
