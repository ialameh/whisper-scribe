import { useState, useEffect, useRef } from 'react';

export default function ProgressBar({ status, progress, stage, startTime }) {
  const [elapsed, setElapsed] = useState(0);
  const [dots, setDots] = useState('');
  const [simulatedProgress, setSimulatedProgress] = useState(progress);
  const lastRealProgress = useRef(progress);

  // Update elapsed time and dots animation
  useEffect(() => {
    if (status === 'complete' || status === 'error') return;

    const timer = setInterval(() => {
      if (startTime) {
        setElapsed(Math.floor((Date.now() - startTime) / 1000));
      }
      setDots(prev => prev.length >= 3 ? '' : prev + '.');
    }, 500);

    return () => clearInterval(timer);
  }, [status, startTime]);

  // Simulate progress during transcription when real progress is stuck
  useEffect(() => {
    // If real progress changed, update simulated to match
    if (progress !== lastRealProgress.current) {
      lastRealProgress.current = progress;
      setSimulatedProgress(progress);
      return;
    }

    // Only simulate during transcribing stage when progress seems stuck
    if (status !== 'transcribing') {
      setSimulatedProgress(progress);
      return;
    }

    // Slowly increment simulated progress (max 89% to leave room for real completion)
    const timer = setInterval(() => {
      setSimulatedProgress(prev => {
        if (prev >= 89) return prev;
        // Slow down as we approach 89%
        const increment = prev < 60 ? 0.5 : prev < 75 ? 0.3 : 0.1;
        return Math.min(prev + increment, 89);
      });
    }, 500);

    return () => clearInterval(timer);
  }, [status, progress]);

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return mins > 0 ? `${mins}m ${secs}s` : `${secs}s`;
  };

  const getStatusColor = () => {
    if (status === 'error') return 'from-red-500 to-red-600';
    if (status === 'complete') return 'from-green-500 to-emerald-500';
    return 'from-indigo-500 to-purple-500';
  };

  const getStatusIcon = () => {
    switch (status) {
      case 'fetching_info':
        return (
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
        );
      case 'downloading':
        return (
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
          </svg>
        );
      case 'converting':
        return (
          <svg className="w-5 h-5 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
        );
      case 'transcribing':
        return (
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
          </svg>
        );
      case 'saving':
        return (
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4" />
          </svg>
        );
      case 'complete':
        return (
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        );
      case 'error':
        return (
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        );
      default:
        return (
          <svg className="w-5 h-5 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        );
    }
  };

  const isPulsing = status === 'transcribing' || status === 'converting';

  return (
    <div className="w-full">
      <div className="flex justify-between items-center mb-3">
        <div className="flex items-center gap-3">
          <div className={`p-2 rounded-lg bg-white/10 text-white/80 ${isPulsing ? 'animate-pulse' : ''}`}>
            {getStatusIcon()}
          </div>
          <div>
            <span className="text-white font-medium">
              {stage || status}
              {isPulsing && !stage?.includes('Complete') && <span className="text-white/50">{dots}</span>}
            </span>
            {status === 'transcribing' && (
              <p className="text-xs text-white/40 mt-0.5">AI is processing the audio</p>
            )}
          </div>
        </div>
        <div className="text-right">
          <span className="text-2xl font-bold text-white">{Math.round(simulatedProgress)}%</span>
          {elapsed > 0 && status !== 'complete' && (
            <p className="text-xs text-white/40">{formatTime(elapsed)} elapsed</p>
          )}
        </div>
      </div>

      <div className="w-full h-3 bg-white/10 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full bg-gradient-to-r ${getStatusColor()} transition-all duration-500 ${isPulsing ? 'animate-pulse' : ''}`}
          style={{ width: `${Math.max(simulatedProgress, 2)}%` }}
        />
      </div>

      {/* Stage indicators */}
      <div className="flex justify-between mt-3 text-xs text-white/30">
        <span className={status !== 'pending' ? 'text-white/60' : ''}>Fetch</span>
        <span className={['downloading', 'converting', 'transcribing', 'saving', 'complete'].includes(status) ? 'text-white/60' : ''}>Download</span>
        <span className={['transcribing', 'saving', 'complete'].includes(status) ? 'text-white/60' : ''}>Transcribe</span>
        <span className={status === 'complete' ? 'text-white/60' : ''}>Done</span>
      </div>
    </div>
  );
}
