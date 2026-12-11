import { useRef, useEffect } from 'react';
import './WaveformDisplay.css';

export default function WaveformDisplay({ waveform, beatTimes, duration, bpm }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    if (!canvasRef.current || !waveform || waveform.length === 0) return;

    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;

    // Set canvas size
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);

    const width = rect.width;
    const height = rect.height;
    const centerY = height / 2;
    const barWidth = Math.max(1, width / waveform.length);

    // Clear
    ctx.clearRect(0, 0, width, height);

    // Draw centerline
    ctx.beginPath();
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.05)';
    ctx.lineWidth = 1;
    ctx.moveTo(0, centerY);
    ctx.lineTo(width, centerY);
    ctx.stroke();

    // Draw waveform bars
    const gradient = ctx.createLinearGradient(0, 0, width, 0);
    gradient.addColorStop(0, '#7c5cfc');
    gradient.addColorStop(0.5, '#4da6ff');
    gradient.addColorStop(1, '#00d4aa');

    waveform.forEach((value, i) => {
      const x = i * barWidth;
      const barHeight = value * (height * 0.8);

      ctx.fillStyle = gradient;
      ctx.globalAlpha = 0.7;

      // Top half
      ctx.fillRect(x, centerY - barHeight / 2, Math.max(1, barWidth - 0.5), barHeight / 2);
      // Bottom half (mirror)
      ctx.fillRect(x, centerY, Math.max(1, barWidth - 0.5), barHeight / 2);
    });

    ctx.globalAlpha = 1;

    // Draw beat markers
    if (beatTimes && beatTimes.length > 0 && duration > 0) {
      ctx.strokeStyle = 'rgba(255, 184, 77, 0.4)';
      ctx.lineWidth = 1;

      beatTimes.forEach(t => {
        const x = (t / duration) * width;
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      });
    }
  }, [waveform, beatTimes, duration]);

  return (
    <div className="waveform-container" id="waveform-display">
      <div className="waveform-header">
        <span className="waveform-label">Audio Waveform</span>
        {bpm > 0 && (
          <span className="waveform-bpm">
            ♩ {bpm} BPM
          </span>
        )}
        {duration > 0 && (
          <span className="waveform-duration">
            {duration.toFixed(1)}s
          </span>
        )}
      </div>
      <canvas ref={canvasRef} className="waveform-canvas" />
      {beatTimes && beatTimes.length > 0 && (
        <p className="waveform-beats">{beatTimes.length} beats detected</p>
      )}
    </div>
  );
}
