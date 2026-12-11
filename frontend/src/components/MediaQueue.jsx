import { Film, Image, Music, X, FileText } from 'lucide-react';
import './MediaQueue.css';

function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function getTypeIcon(type) {
  if (type?.startsWith('video/')) return <Film size={16} />;
  if (type?.startsWith('image/')) return <Image size={16} />;
  if (type?.startsWith('audio/')) return <Music size={16} />;
  return <FileText size={16} />;
}

function getTypeClass(type) {
  if (type?.startsWith('video/')) return 'type-video';
  if (type?.startsWith('image/')) return 'type-image';
  if (type?.startsWith('audio/')) return 'type-audio';
  return 'type-other';
}

export default function MediaQueue({ files, onRemove, disabled }) {
  if (!files || files.length === 0) return null;

  return (
    <div className="media-queue" id="media-queue">
      <div className="queue-header">
        <h3 className="queue-title">Media Queue</h3>
        <span className="queue-count">{files.length} file{files.length !== 1 ? 's' : ''}</span>
      </div>

      <div className="queue-list">
        {files.map((file) => (
          <div key={file.id} className={`queue-item ${getTypeClass(file.type)}`}>
            <div className="queue-item-preview">
              {file.preview ? (
                file.type?.startsWith('video/') ? (
                  <video src={file.preview} className="queue-thumb" muted />
                ) : (
                  <img src={file.preview} className="queue-thumb" alt={file.name} />
                )
              ) : (
                <div className="queue-thumb-placeholder">
                  {getTypeIcon(file.type)}
                </div>
              )}
            </div>

            <div className="queue-item-info">
              <span className="queue-item-name" title={file.name}>
                {file.name}
              </span>
              <span className="queue-item-meta">
                {getTypeIcon(file.type)}
                {formatSize(file.size)}
              </span>
            </div>

            {!disabled && (
              <button
                className="queue-item-remove"
                onClick={() => onRemove(file.id)}
                aria-label={`Remove ${file.name}`}
              >
                <X size={14} />
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
