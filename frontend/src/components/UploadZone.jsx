import { useCallback, useState, useRef } from 'react';
import { Upload, Film, Image, Music } from 'lucide-react';
import './UploadZone.css';

export default function UploadZone({ onFilesAdded, disabled }) {
  const [isDragging, setIsDragging] = useState(false);
  const inputRef = useRef(null);

  const handleDragEnter = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.currentTarget.contains(e.relatedTarget)) return;
    setIsDragging(false);
  }, []);

  const handleDragOver = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    if (disabled) return;
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      onFilesAdded(files);
    }
  }, [onFilesAdded, disabled]);

  const handleClick = () => {
    if (!disabled) inputRef.current?.click();
  };

  const handleInputChange = (e) => {
    if (e.target.files.length > 0) {
      onFilesAdded(e.target.files);
      e.target.value = '';
    }
  };

  return (
    <div
      className={`upload-zone ${isDragging ? 'dragging' : ''} ${disabled ? 'disabled' : ''}`}
      onDragEnter={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDragOver={handleDragOver}
      onDrop={handleDrop}
      onClick={handleClick}
      id="upload-zone"
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept="video/*,image/*,audio/*"
        onChange={handleInputChange}
        className="upload-input"
        id="file-input"
      />

      <div className="upload-content">
        <div className="upload-icon-group">
          <div className="upload-icon upload-icon-video"><Film size={20} /></div>
          <div className="upload-icon upload-icon-main"><Upload size={24} /></div>
          <div className="upload-icon upload-icon-image"><Image size={20} /></div>
        </div>

        <div className="upload-text">
          <p className="upload-title">
            {isDragging ? 'Drop files here' : 'Drop media files or click to browse'}
          </p>
          <p className="upload-subtitle">
            <Film size={12} /> Video
            <span className="upload-divider">•</span>
            <Image size={12} /> Images
            <span className="upload-divider">•</span>
            <Music size={12} /> Audio
          </p>
        </div>
      </div>

      {isDragging && <div className="upload-overlay" />}
    </div>
  );
}
