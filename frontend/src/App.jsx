import { useState, useEffect, useRef } from 'react';
import UrlInput from './components/UrlInput';
import ProgressBar from './components/ProgressBar';
import TranscriptionCard from './components/TranscriptionCard';
import SettingsModal from './components/SettingsModal';
import VideoPreview from './components/VideoPreview';
import HistoryPanel from './components/HistoryPanel';
import TopicsPanel from './components/TopicsPanel';

function App() {
  const [isLoading, setIsLoading] = useState(false);
  const [isFetchingPreview, setIsFetchingPreview] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [jobId, setJobId] = useState(null);
  const [status, setStatus] = useState(null);
  const [progress, setProgress] = useState(0);
  const [stage, setStage] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [topicsOpen, setTopicsOpen] = useState(false);
  const [apiKeyConfigured, setApiKeyConfigured] = useState(false);
  const [preview, setPreview] = useState(null);
  const [pendingUrl, setPendingUrl] = useState(null);
  const [startTime, setStartTime] = useState(null);
  const pollIntervalRef = useRef(null);

  useEffect(() => {
    checkSettings();
  }, []);

  const checkSettings = async () => {
    try {
      const response = await fetch('/api/settings');
      const data = await response.json();
      setApiKeyConfigured(data.openai_api_key_set);
    } catch (err) {
      console.error('Failed to check settings:', err);
    }
  };

  const pollStatus = async (id) => {
    try {
      const response = await fetch(`/api/status/${id}`);
      const data = await response.json();

      setStatus(data.status);
      setProgress(data.progress);
      setStage(data.stage || '');

      if (data.status === 'complete') {
        clearInterval(pollIntervalRef.current);
        const resultResponse = await fetch(`/api/result/${id}`);
        const resultData = await resultResponse.json();
        setResult(resultData);
        setIsLoading(false);
        setIsCancelling(false);
      } else if (data.status === 'error') {
        clearInterval(pollIntervalRef.current);
        if (data.message !== 'Cancelled') {
          setError(data.message || 'An error occurred');
        }
        setIsLoading(false);
        setIsCancelling(false);
      }
    } catch (err) {
      clearInterval(pollIntervalRef.current);
      setError('Failed to fetch status');
      setIsLoading(false);
      setIsCancelling(false);
    }
  };

  const handleUrlSubmit = async (url) => {
    setError(null);
    setIsFetchingPreview(true);
    setPendingUrl(url);

    try {
      const response = await fetch('/api/preview', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to fetch video info');
      }

      const data = await response.json();
      setPreview(data);
    } catch (err) {
      setError(err.message);
      setPendingUrl(null);
    } finally {
      setIsFetchingPreview(false);
    }
  };

  const handleConfirmTranscribe = async () => {
    if (!pendingUrl) return;

    setIsLoading(true);
    setPreview(null);
    setError(null);
    setResult(null);
    setStatus('pending');
    setProgress(0);
    setStage('Starting...');
    setStartTime(Date.now());

    try {
      const response = await fetch('/api/transcribe', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url: pendingUrl }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to start transcription');
      }

      const data = await response.json();
      setJobId(data.job_id);
      setPendingUrl(null);

      pollIntervalRef.current = setInterval(() => pollStatus(data.job_id), 500);
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
    }
  };

  const handleCancel = async () => {
    if (!jobId) return;

    setIsCancelling(true);
    try {
      await fetch(`/api/cancel/${jobId}`, { method: 'POST' });
    } catch (err) {
      console.error('Failed to cancel:', err);
    }
  };

  const handleCancelPreview = () => {
    setPreview(null);
    setPendingUrl(null);
  };

  useEffect(() => {
    return () => {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
      }
    };
  }, []);

  const handleReset = () => {
    setJobId(null);
    setStatus(null);
    setProgress(0);
    setStage('');
    setResult(null);
    setError(null);
    setPreview(null);
    setPendingUrl(null);
    setStartTime(null);
    setIsCancelling(false);
  };

  const handleSettingsClose = () => {
    setSettingsOpen(false);
    checkSettings();
  };

  const handleHistorySelect = async (item) => {
    try {
      const response = await fetch(`/api/history/${item.id}`);
      const data = await response.json();
      setResult({
        title: data.title,
        text: data.text,
        file_path: data.file_path,
      });
      setJobId(item.id);
      setHistoryOpen(false);
    } catch (err) {
      console.error('Failed to load history item:', err);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
      {/* Decorative elements */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-purple-500 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-pulse" />
        <div className="absolute -bottom-40 -left-40 w-80 h-80 bg-indigo-500 rounded-full mix-blend-multiply filter blur-3xl opacity-20 animate-pulse" style={{ animationDelay: '2s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 bg-pink-500 rounded-full mix-blend-multiply filter blur-3xl opacity-10" />
      </div>

      {/* Header */}
      <header className="relative z-10 border-b border-white/10 backdrop-blur-sm bg-white/5">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
              </svg>
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Whisper Scribe</h1>
              <p className="text-xs text-white/50">AI-powered transcription</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setTopicsOpen(true)}
              className="p-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white/70 hover:text-white transition-all duration-200 backdrop-blur-sm border border-white/10"
              title="Topics"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
              </svg>
            </button>
            <button
              onClick={() => setHistoryOpen(true)}
              className="p-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white/70 hover:text-white transition-all duration-200 backdrop-blur-sm border border-white/10"
              title="History"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </button>
            <button
              onClick={() => setSettingsOpen(true)}
              className="p-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white/70 hover:text-white transition-all duration-200 backdrop-blur-sm border border-white/10"
              title="Settings"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="relative z-10 py-12 px-4">
        <div className="max-w-3xl mx-auto">
          {/* Hero Section - only show when idle */}
          {!preview && !isLoading && !result && (
            <div className="text-center mb-12">
              <h2 className="text-4xl md:text-5xl font-bold text-white mb-4 tracking-tight">
                Transcribe YouTube Videos
              </h2>
              <p className="text-lg text-white/60 max-w-xl mx-auto">
                Paste a YouTube URL and let AI convert speech to text in seconds
              </p>
            </div>
          )}

          {/* API Key Warning */}
          {!apiKeyConfigured && (
            <div className="max-w-2xl mx-auto mb-8">
              <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/20 backdrop-blur-sm">
                <div className="flex items-center gap-3 text-amber-300">
                  <svg className="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                  </svg>
                  <span className="text-sm">
                    Configure your OpenAI API key in{' '}
                    <button
                      onClick={() => setSettingsOpen(true)}
                      className="font-semibold underline decoration-amber-400/50 hover:decoration-amber-400 transition-colors"
                    >
                      Settings
                    </button>
                    {' '}to get started
                  </span>
                </div>
              </div>
            </div>
          )}

          <div className="flex flex-col items-center gap-8">
            {/* URL Input */}
            {!preview && !isLoading && !result && (
              <UrlInput onSubmit={handleUrlSubmit} isLoading={isFetchingPreview} />
            )}

            {/* Error Message */}
            {error && (
              <div className="w-full max-w-2xl">
                <div className="p-4 rounded-2xl bg-red-500/10 border border-red-500/20 backdrop-blur-sm">
                  <div className="flex items-start gap-3 text-red-300">
                    <svg className="w-5 h-5 flex-shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    <div>
                      <p className="font-medium">Something went wrong</p>
                      <p className="text-sm text-red-300/70 mt-1">{error}</p>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Video Preview */}
            {preview && !isLoading && (
              <VideoPreview
                preview={preview}
                onConfirm={handleConfirmTranscribe}
                onCancel={handleCancelPreview}
                isLoading={isLoading}
              />
            )}

            {/* Progress */}
            {isLoading && status && (
              <div className="w-full max-w-2xl">
                <div className="p-6 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
                  <ProgressBar
                    status={status}
                    progress={progress}
                    stage={stage}
                    startTime={startTime}
                  />
                  <div className="mt-6 flex justify-center">
                    <button
                      onClick={handleCancel}
                      disabled={isCancelling}
                      className="px-6 py-2.5 rounded-xl bg-red-500/20 hover:bg-red-500/30 text-red-300 hover:text-red-200 font-medium transition-all duration-200 border border-red-500/20 disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                    >
                      {isCancelling ? (
                        <>
                          <svg className="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                          </svg>
                          Cancelling...
                        </>
                      ) : (
                        <>
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                          </svg>
                          Cancel
                        </>
                      )}
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Result */}
            {result && (
              <div className="w-full max-w-2xl space-y-6">
                <TranscriptionCard
                  title={result.title}
                  text={result.text}
                  filePath={result.file_path}
                  jobId={jobId}
                />
                <div className="flex justify-center">
                  <button
                    onClick={handleReset}
                    className="px-6 py-3 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 hover:from-indigo-600 hover:to-purple-600 text-white font-medium shadow-lg shadow-indigo-500/25 hover:shadow-indigo-500/40 transition-all duration-200 flex items-center gap-2"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                    </svg>
                    Transcribe another video
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="relative z-10 mt-auto py-6 border-t border-white/5">
        <p className="text-center text-sm text-white/30">
          Powered by OpenAI Whisper
        </p>
      </footer>

      <SettingsModal isOpen={settingsOpen} onClose={handleSettingsClose} />
      <HistoryPanel
        isOpen={historyOpen}
        onClose={() => setHistoryOpen(false)}
        onSelect={handleHistorySelect}
      />
      <TopicsPanel
        isOpen={topicsOpen}
        onClose={() => setTopicsOpen(false)}
        onSelectVideo={handleHistorySelect}
      />
    </div>
  );
}

export default App;
