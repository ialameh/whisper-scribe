import { useState, useEffect } from 'react';

export default function SettingsModal({ isOpen, onClose }) {
  const [apiKey, setApiKey] = useState('');
  const [outputDir, setOutputDir] = useState('');
  const [apiKeySet, setApiKeySet] = useState(false);
  const [loading, setLoading] = useState(false);
  const [validating, setValidating] = useState(false);
  const [message, setMessage] = useState(null);
  const [showHelp, setShowHelp] = useState(false);

  useEffect(() => {
    if (isOpen) {
      fetchSettings();
    }
  }, [isOpen]);

  const fetchSettings = async () => {
    try {
      const response = await fetch('/api/settings');
      const data = await response.json();
      setApiKeySet(data.openai_api_key_set);
      setOutputDir(data.output_directory);
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to load settings' });
    }
  };

  const validateApiKey = async () => {
    if (!apiKey.trim()) return;

    setValidating(true);
    setMessage(null);

    try {
      const response = await fetch('/api/settings/validate-key', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ openai_api_key: apiKey }),
      });
      const data = await response.json();

      if (data.valid) {
        setMessage({ type: 'success', text: 'API key is valid!' });
      } else {
        setMessage({ type: 'error', text: data.message || 'Invalid API key' });
      }
    } catch (err) {
      setMessage({ type: 'error', text: 'Failed to validate API key' });
    } finally {
      setValidating(false);
    }
  };

  const handleSave = async () => {
    setLoading(true);
    setMessage(null);

    try {
      const payload = {};
      if (apiKey.trim()) {
        payload.openai_api_key = apiKey;
      }
      if (outputDir.trim()) {
        payload.output_directory = outputDir;
      }

      const response = await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to save settings');
      }

      const data = await response.json();
      setApiKeySet(data.openai_api_key_set);
      setOutputDir(data.output_directory);
      setApiKey('');
      setMessage({ type: 'success', text: 'Settings saved successfully!' });

      setTimeout(() => {
        onClose();
      }, 1500);
    } catch (err) {
      setMessage({ type: 'error', text: err.message });
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="relative max-w-lg w-full mx-4">
        <div className="absolute -inset-1 bg-gradient-to-r from-indigo-500 to-purple-500 rounded-2xl blur opacity-30" />
        <div className="relative bg-slate-900 rounded-2xl border border-white/10 overflow-hidden">
          <div className="px-6 py-4 border-b border-white/10 flex justify-between items-center">
            <h2 className="text-xl font-semibold text-white">Settings</h2>
            <button
              onClick={onClose}
              className="p-1 text-white/50 hover:text-white transition-colors"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          <div className="p-6 space-y-6">
            {/* API Key */}
            <div>
              <label className="block text-sm font-medium text-white/80 mb-2">
                OpenAI API Key
                {apiKeySet && (
                  <span className="ml-2 text-green-400 text-xs">(configured)</span>
                )}
              </label>
              <div className="flex gap-2">
                <input
                  type="password"
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder={apiKeySet ? "Enter new key to update..." : "sk-..."}
                  className="flex-1 px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent text-sm"
                />
                <button
                  onClick={validateApiKey}
                  disabled={!apiKey.trim() || validating}
                  className="px-4 py-2.5 text-sm bg-white/10 text-white/70 rounded-xl hover:bg-white/20 hover:text-white disabled:opacity-50 transition-all border border-white/10"
                >
                  {validating ? 'Validating...' : 'Validate'}
                </button>
              </div>
              <p className="mt-2 text-xs text-white/40">
                Get your API key from{' '}
                <a
                  href="https://platform.openai.com/api-keys"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-indigo-400 hover:text-indigo-300 underline"
                >
                  platform.openai.com
                </a>
              </p>
            </div>

            {/* Output Directory */}
            <div>
              <label className="block text-sm font-medium text-white/80 mb-2">
                Transcription Output Directory
              </label>
              <input
                type="text"
                value={outputDir}
                onChange={(e) => setOutputDir(e.target.value)}
                placeholder="/path/to/transcriptions"
                className="w-full px-4 py-2.5 bg-white/5 border border-white/10 rounded-xl text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent text-sm"
              />
              <p className="mt-2 text-xs text-white/40">
                Where transcription text files will be saved
              </p>
            </div>

            {/* Message */}
            {message && (
              <div
                className={`p-4 rounded-xl text-sm ${
                  message.type === 'success'
                    ? 'bg-green-500/10 text-green-400 border border-green-500/20'
                    : 'bg-red-500/10 text-red-400 border border-red-500/20'
                }`}
              >
                {message.text}
              </div>
            )}

            {/* Help Section */}
            <div className="border-t border-white/10 pt-4">
              <button
                onClick={() => setShowHelp(!showHelp)}
                className="flex items-center gap-2 text-sm text-white/50 hover:text-white/80 transition-colors"
              >
                <svg
                  className={`w-4 h-4 transition-transform ${showHelp ? 'rotate-90' : ''}`}
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
                Configuration Help
              </button>

              {showHelp && (
                <div className="mt-4 p-4 bg-white/5 rounded-xl text-sm text-white/60 space-y-4 border border-white/10">
                  <div>
                    <h4 className="font-medium text-white/80 mb-1">Configuration Priority</h4>
                    <p className="text-white/50">Settings can be configured in two ways. Environment variables take highest priority:</p>
                    <ol className="list-decimal list-inside mt-2 space-y-1 text-xs text-white/40">
                      <li><strong className="text-white/60">Environment variables</strong> (highest priority)</li>
                      <li><strong className="text-white/60">This settings page</strong> (saved to config file)</li>
                    </ol>
                  </div>

                  <div>
                    <h4 className="font-medium text-white/80 mb-2">Environment Variables</h4>
                    <div className="bg-black/30 text-green-400 p-3 rounded-lg text-xs font-mono">
                      <div>export OPENAI_API_KEY="sk-..."</div>
                      <div>export WHISPER_SCRIBE_OUTPUT_DIR="/path/to/dir"</div>
                    </div>
                  </div>

                  <div>
                    <h4 className="font-medium text-white/80 mb-1">Config File Location</h4>
                    <code className="text-xs bg-white/10 px-2 py-1 rounded text-white/60">
                      ~/.whisper-scribe/config.json
                    </code>
                  </div>

                  <div>
                    <h4 className="font-medium text-white/80 mb-1">Default Output Directory</h4>
                    <code className="text-xs bg-white/10 px-2 py-1 rounded text-white/60">
                      ~/.whisper-scribe/transcriptions/
                    </code>
                  </div>
                </div>
              )}
            </div>
          </div>

          <div className="px-6 py-4 border-t border-white/10 flex justify-end gap-3">
            <button
              onClick={onClose}
              className="px-5 py-2.5 text-white/70 hover:text-white hover:bg-white/10 rounded-xl transition-all font-medium"
            >
              Cancel
            </button>
            <button
              onClick={handleSave}
              disabled={loading}
              className="px-5 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 hover:from-indigo-600 hover:to-purple-600 text-white rounded-xl disabled:opacity-50 transition-all font-medium shadow-lg shadow-indigo-500/25"
            >
              {loading ? 'Saving...' : 'Save Settings'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
