export function TitleBar() {
  const toggleFullscreen = () => {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen().catch(() => {});
    } else {
      document.exitFullscreen().catch(() => {});
    }
  };

  return (
    <div className="titlebar">
      <div className="titlebar-logo">
        <div className="titlebar-logo-icon">V</div>
        <span className="titlebar-title">Vibe-Trading</span>
        <span className="titlebar-dot">·</span>
        <span className="titlebar-title">Swarm</span>
      </div>
      <span className="titlebar-version">v1.0.0</span>
      <span className="titlebar-status">auto mode on</span>
      <span className="titlebar-spacer" />
      <div className="titlebar-controls">
        <button className="titlebar-btn" title="Minimize">⊡</button>
        <button className="titlebar-btn" title="Maximize" onClick={toggleFullscreen}>⊞</button>
        <button className="titlebar-btn" title="Settings">⊕</button>
      </div>
    </div>
  );
}
