import { Crop, User, Monitor, Download } from 'lucide-react';
import './SmartCropPreview.css';

export default function SmartCropPreview({ smartCrop, projectId }) {
  if (!smartCrop) return null;

  const isFace = smartCrop.crop_mode === 'face_centered';

  return (
    <div className="smartcrop-panel" id="smartcrop-preview">
      <div className="smartcrop-header">
        <Crop size={16} />
        <h3>Smart Crop</h3>
        <span className={`crop-mode-badge ${isFace ? 'face' : 'motion'}`}>
          {isFace ? <><User size={11} /> Face Centered</> : <><Monitor size={11} /> Motion Tracking</>}
        </span>
      </div>

      <div className="smartcrop-details">
        <div className="crop-stat">
          <span className="crop-stat-label">Output</span>
          <span className="crop-stat-value">
            {smartCrop.output_width}×{smartCrop.output_height}
          </span>
        </div>
        <div className="crop-stat">
          <span className="crop-stat-label">Format</span>
          <span className="crop-stat-value">9:16 Vertical</span>
        </div>
        <div className="crop-stat">
          <span className="crop-stat-label">Mode</span>
          <span className="crop-stat-value">
            {isFace ? 'Static crop' : 'Smooth panning'}
          </span>
        </div>
        {smartCrop.face_detected && smartCrop.face_position_x && (
          <div className="crop-stat">
            <span className="crop-stat-label">Face @ X</span>
            <span className="crop-stat-value">{smartCrop.face_position_x}px</span>
          </div>
        )}
      </div>

      {smartCrop.output_path && (
        <div className="smartcrop-actions">
          <a
            href={`/api/projects/${projectId}/file/${smartCrop.output_path}`}
            className="crop-download-btn"
            download
          >
            <Download size={14} />
            Download 9:16 Video
          </a>
        </div>
      )}
    </div>
  );
}
