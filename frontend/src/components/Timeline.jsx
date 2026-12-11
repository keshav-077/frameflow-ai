import { useState, useMemo } from 'react';
import { ZoomIn, ZoomOut, Clock, Layers } from 'lucide-react';
import WaveformDisplay from './WaveformDisplay';
import './Timeline.css';

const TRANSITION_COLORS = {
  cut: '#ff6b6b',
  crossfade: '#7c5cfc',
  fade_in: '#4da6ff',
  fade_out: '#4da6ff',
  dissolve: '#00d4aa',
  wipe: '#ffb84d',
  zoom: '#ff9cf5',
  slide: '#6bffd4',
};

const TRACK_COLORS = [
  'var(--accent-primary)',
  'var(--accent-blue)',
  'var(--accent-secondary)',
  'var(--accent-amber)',
  'var(--accent-warm)',
];

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 10);
  return `${m}:${s.toString().padStart(2, '0')}.${ms}`;
}

export default function Timeline({ timeline, audioAnalysis }) {
  const [zoom, setZoom] = useState(1);
  const [selectedClip, setSelectedClip] = useState(null);

  const totalDuration = timeline?.total_duration || 0;
  const clips = timeline?.clips || [];
  const transitions = timeline?.transitions || [];

  // Group clips by track
  const tracks = useMemo(() => {
    const trackMap = {};
    clips.forEach(clip => {
      const track = clip.track || 0;
      if (!trackMap[track]) trackMap[track] = [];
      trackMap[track].push(clip);
    });
    // Sort each track by start_time
    Object.values(trackMap).forEach(t => t.sort((a, b) => a.start_time - b.start_time));
    return trackMap;
  }, [clips]);

  const trackIds = Object.keys(tracks).sort((a, b) => Number(a) - Number(b));
  const pixelsPerSecond = 60 * zoom;
  const timelineWidth = totalDuration * pixelsPerSecond;

  // Generate time ruler marks
  const rulerMarks = useMemo(() => {
    const marks = [];
    const interval = zoom >= 2 ? 1 : zoom >= 1 ? 2 : 5;
    for (let t = 0; t <= totalDuration; t += interval) {
      marks.push(t);
    }
    return marks;
  }, [totalDuration, zoom]);

  if (!timeline || clips.length === 0) return null;

  return (
    <div className="timeline-container" id="timeline">
      {/* Timeline Header */}
      <div className="timeline-header">
        <div className="timeline-title">
          <Layers size={16} />
          <h3>AI Timeline</h3>
          <span className="timeline-stats">
            {clips.length} clips • {formatTime(totalDuration)} • {transitions.length} transitions
          </span>
        </div>
        <div className="timeline-controls">
          <button className="zoom-btn" onClick={() => setZoom(z => Math.max(0.25, z / 1.5))} id="zoom-out-btn">
            <ZoomOut size={14} />
          </button>
          <span className="zoom-level">{Math.round(zoom * 100)}%</span>
          <button className="zoom-btn" onClick={() => setZoom(z => Math.min(4, z * 1.5))} id="zoom-in-btn">
            <ZoomIn size={14} />
          </button>
        </div>
      </div>

      {/* Waveform */}
      {audioAnalysis && (
        <WaveformDisplay
          waveform={audioAnalysis.waveform}
          beatTimes={audioAnalysis.beat_times}
          duration={audioAnalysis.duration}
          bpm={audioAnalysis.bpm}
        />
      )}

      {/* Timeline Body */}
      <div className="timeline-body">
        {/* Time Ruler */}
        <div className="time-ruler" style={{ width: `${timelineWidth}px` }}>
          {rulerMarks.map(t => (
            <div
              key={t}
              className="ruler-mark"
              style={{ left: `${t * pixelsPerSecond}px` }}
            >
              <div className="ruler-tick" />
              <span className="ruler-time">{formatTime(t)}</span>
            </div>
          ))}
        </div>

        {/* Tracks */}
        <div className="timeline-tracks">
          {trackIds.map((trackId, trackIdx) => (
            <div key={trackId} className="timeline-track">
              <div className="track-label">
                <span className="track-dot" style={{ background: TRACK_COLORS[trackIdx % TRACK_COLORS.length] }} />
                Track {Number(trackId) + 1}
              </div>
              <div className="track-content" style={{ width: `${timelineWidth}px` }}>
                {tracks[trackId].map((clip) => {
                  const left = clip.start_time * pixelsPerSecond;
                  const width = clip.duration * pixelsPerSecond;
                  const isSelected = selectedClip === clip.id;

                  return (
                    <div
                      key={clip.id}
                      className={`timeline-clip ${isSelected ? 'selected' : ''}`}
                      style={{
                        left: `${left}px`,
                        width: `${Math.max(width, 30)}px`,
                        '--clip-color': TRACK_COLORS[trackIdx % TRACK_COLORS.length],
                      }}
                      onClick={() => setSelectedClip(isSelected ? null : clip.id)}
                      title={`${clip.filename}\n${formatTime(clip.start_time)} → ${formatTime(clip.end_time)}`}
                    >
                      <span className="clip-name">{clip.filename || clip.label}</span>
                      <span className="clip-duration">{clip.duration.toFixed(1)}s</span>

                      {/* Transition badges */}
                      {clip.transition_in && (
                        <div
                          className="transition-badge transition-in"
                          style={{ background: TRANSITION_COLORS[clip.transition_in] || '#666' }}
                          title={`In: ${clip.transition_in}`}
                        >
                          {clip.transition_in.substring(0, 3)}
                        </div>
                      )}
                      {clip.transition_out && (
                        <div
                          className="transition-badge transition-out"
                          style={{ background: TRANSITION_COLORS[clip.transition_out] || '#666' }}
                          title={`Out: ${clip.transition_out}`}
                        >
                          {clip.transition_out.substring(0, 3)}
                        </div>
                      )}
                    </div>
                  );
                })}

                {/* Transition connectors */}
                {transitions.map((tr, idx) => {
                  if (!tr.at_time) return null;
                  const x = tr.at_time * pixelsPerSecond;
                  return (
                    <div
                      key={idx}
                      className="transition-marker"
                      style={{
                        left: `${x}px`,
                        '--tr-color': TRANSITION_COLORS[tr.type] || '#666',
                      }}
                      title={`${tr.type} (${tr.duration}s)`}
                    >
                      <div className="transition-diamond" />
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Selected clip details */}
      {selectedClip && (
        <ClipDetail clip={clips.find(c => c.id === selectedClip)} onClose={() => setSelectedClip(null)} />
      )}

      {/* AI Notes */}
      {timeline.ai_notes && (
        <div className="timeline-notes">
          <strong>🤖 AI Notes:</strong> {timeline.ai_notes}
        </div>
      )}
    </div>
  );
}

function ClipDetail({ clip, onClose }) {
  if (!clip) return null;

  return (
    <div className="clip-detail" onClick={(e) => e.stopPropagation()}>
      <div className="clip-detail-header">
        <h4>{clip.filename || clip.label}</h4>
        <button className="clip-detail-close" onClick={onClose}>×</button>
      </div>
      <div className="clip-detail-grid">
        <div className="detail-item">
          <span className="detail-label">Start</span>
          <span className="detail-value">{formatTime(clip.start_time)}</span>
        </div>
        <div className="detail-item">
          <span className="detail-label">End</span>
          <span className="detail-value">{formatTime(clip.end_time)}</span>
        </div>
        <div className="detail-item">
          <span className="detail-label">Duration</span>
          <span className="detail-value">{clip.duration.toFixed(2)}s</span>
        </div>
        <div className="detail-item">
          <span className="detail-label">Track</span>
          <span className="detail-value">{clip.track + 1}</span>
        </div>
        {clip.transition_in && (
          <div className="detail-item">
            <span className="detail-label">Transition In</span>
            <span className="detail-value" style={{ color: TRANSITION_COLORS[clip.transition_in] }}>
              {clip.transition_in}
            </span>
          </div>
        )}
        {clip.transition_out && (
          <div className="detail-item">
            <span className="detail-label">Transition Out</span>
            <span className="detail-value" style={{ color: TRANSITION_COLORS[clip.transition_out] }}>
              {clip.transition_out}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
