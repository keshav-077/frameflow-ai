import { CheckCircle2, RefreshCw, Clock, Film, ArrowRightLeft, Sparkles, Mic, Crop } from 'lucide-react';
import './ApprovalPanel.css';

export default function ApprovalPanel({ timeline, status, onApprove, onRegenerate }) {
  if (!timeline) return null;

  const clips = timeline.clips || [];
  const transitions = timeline.transitions || [];
  const isApproved = status === 'approved';
  const hasTranscription = timeline.transcription && timeline.transcription.segments?.length > 0;
  const hasSmartCrop = timeline.smart_crop && timeline.smart_crop.output_path;
  const hasHighlight = timeline.highlight && timeline.highlight.start !== undefined;

  // Count transition types
  const transitionCounts = {};
  clips.forEach(clip => {
    if (clip.transition_in) transitionCounts[clip.transition_in] = (transitionCounts[clip.transition_in] || 0) + 1;
    if (clip.transition_out) transitionCounts[clip.transition_out] = (transitionCounts[clip.transition_out] || 0) + 1;
  });

  return (
    <div className={`approval-panel ${isApproved ? 'approved' : ''}`} id="approval-panel">
      <div className="approval-header">
        <Sparkles size={18} className="approval-icon" />
        <h3 className="approval-title">
          {isApproved ? 'Timeline Approved' : 'Review Timeline'}
        </h3>
      </div>

      {/* Summary stats */}
      <div className="approval-stats">
        <div className="stat-card">
          <Film size={16} />
          <div className="stat-info">
            <span className="stat-value">{clips.length}</span>
            <span className="stat-label">Clips</span>
          </div>
        </div>
        <div className="stat-card">
          <Clock size={16} />
          <div className="stat-info">
            <span className="stat-value">{(timeline.total_duration || 0).toFixed(1)}s</span>
            <span className="stat-label">Duration</span>
          </div>
        </div>
        <div className="stat-card">
          <ArrowRightLeft size={16} />
          <div className="stat-info">
            <span className="stat-value">{Object.values(transitionCounts).reduce((a, b) => a + b, 0)}</span>
            <span className="stat-label">Transitions</span>
          </div>
        </div>
        {hasTranscription && (
          <div className="stat-card">
            <Mic size={16} />
            <div className="stat-info">
              <span className="stat-value">{timeline.transcription.segments.length}</span>
              <span className="stat-label">Captions</span>
            </div>
          </div>
        )}
        {hasSmartCrop && (
          <div className="stat-card">
            <Crop size={16} />
            <div className="stat-info">
              <span className="stat-value">9:16</span>
              <span className="stat-label">Vertical</span>
            </div>
          </div>
        )}
      </div>

      {/* Pipeline features used */}
      <div className="pipeline-badges">
        <span className="pipeline-badge active">🎵 BPM</span>
        {hasTranscription && <span className="pipeline-badge active">🎤 Whisper</span>}
        {hasHighlight && <span className="pipeline-badge active">✂️ Highlight</span>}
        {hasSmartCrop && <span className="pipeline-badge active">📱 9:16 Crop</span>}
        <span className="pipeline-badge active">🤖 AI Timeline</span>
      </div>

      {/* Transition breakdown */}
      {Object.keys(transitionCounts).length > 0 && (
        <div className="transition-breakdown">
          {Object.entries(transitionCounts).map(([type, count]) => (
            <span key={type} className="transition-tag">
              {type.replace('_', ' ')} ×{count}
            </span>
          ))}
        </div>
      )}

      {/* Actions */}
      <div className="approval-actions">
        {!isApproved ? (
          <>
            <button className="btn-approve" onClick={onApprove} id="approve-btn">
              <CheckCircle2 size={16} />
              Approve Timeline
            </button>
            <button className="btn-regenerate" onClick={onRegenerate} id="regenerate-btn">
              <RefreshCw size={16} />
              Regenerate
            </button>
          </>
        ) : (
          <div className="approved-badge">
            <CheckCircle2 size={20} />
            <span>Timeline Approved & Ready for Export</span>
          </div>
        )}
      </div>
    </div>
  );
}
