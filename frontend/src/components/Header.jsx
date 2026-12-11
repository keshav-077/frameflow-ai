import { Clapperboard, Sparkles } from 'lucide-react';
import './Header.css';

export default function Header({ onReset }) {
  return (
    <header className="header" id="app-header">
      <div className="header-left">
        <div className="header-logo">
          <div className="logo-icon">
            <Clapperboard size={22} />
          </div>
          <div className="logo-text">
            <h1 className="logo-title">FrameFlow</h1>
            <span className="logo-badge">
              <Sparkles size={10} />
              AI
            </span>
          </div>
        </div>
        <p className="header-subtitle">Intelligent Video Editor</p>
      </div>
      <div className="header-right">
        <button className="header-btn" onClick={onReset} id="new-project-btn">
          New Project
        </button>
      </div>
    </header>
  );
}
