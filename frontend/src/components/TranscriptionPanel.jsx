import { Mic, Clock, Scissors, Play } from 'lucide-react';
import './TranscriptionPanel.css';

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export default function TranscriptionPanel({ transcription, highlight }) {
  if (!transcription || !transcription.segments || transcription.segments.length === 0) {
    return null;
  }

  const segments = transcription.segments;

  return (
    <div className="transcription-panel" id="transcription-panel">
      {/* Header */}
      <div className="trans-header">
        <div className="trans-title">
          <Mic size={16} />
          <h3>Whisper Transcription</h3>
          <span className="trans-meta">
            {segments.length} segments • {transcription.language?.toUpperCase()}
          </span>
        </div>
      </div>

      {/* Highlight callout */}
      {highlight && (
        <div className="highlight-callout">
          <div className="highlight-badge">
            <Scissors size={14} />
            AI Highlight
          </div>
          <div className="highlight-info">
            <span className="highlight-time">
              <Clock size={12} />
              {formatTime(highlight.start)} → {formatTime(highlight.end)}
              <span className="highlight-duration">{highlight.duration?.toFixed(0)}s</span>
            </span>
            {highlight.content && (
              <p className="highlight-content">"{highlight.content.substring(0, 200)}..."</p>
            )}
          </div>
        </div>
      )}

      {/* Segments list */}
      <div className="trans-segments">
        {segments.map((seg, idx) => {
          const isHighlighted = highlight &&
            seg.start >= highlight.start && seg.end <= highlight.end;

          return (
            <div
              key={idx}
              className={`trans-segment ${isHighlighted ? 'highlighted' : ''}`}
            >
              <span className="seg-time">
                {formatTime(seg.start)}
              </span>
              <span className="seg-text">{seg.text}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
