import { useState } from 'react';

const LANGUAGES = [
  'English',
  'Spanish',
  'French',
  'German',
  'Italian',
  'Portuguese',
  'Russian',
  'Japanese',
  'Chinese',
  'Korean',
  'Arabic',
  'Hindi',
  'Hebrew',
  'Persian',
  'Urdu',
];

// RTL languages
const RTL_LANGUAGES = ['Arabic', 'Hebrew', 'Persian', 'Urdu'];

// Detect if text contains significant RTL characters
const isRTLText = (text) => {
  if (!text) return false;
  // Check for Arabic, Hebrew, Persian character ranges
  const rtlChars = /[\u0591-\u07FF\u200F\u202B\u202E\uFB1D-\uFDFD\uFE70-\uFEFC]/;
  const rtlCount = (text.match(new RegExp(rtlChars, 'g')) || []).length;
  // If more than 30% of non-space characters are RTL, consider it RTL text
  const nonSpaceChars = text.replace(/\s/g, '').length;
  return nonSpaceChars > 0 && (rtlCount / nonSpaceChars) > 0.3;
};

export default function TranscriptionCard({ title, text, filePath, jobId }) {
  const [copied, setCopied] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [showAnalysis, setShowAnalysis] = useState(false);
  const [translation, setTranslation] = useState(null);
  const [translating, setTranslating] = useState(false);
  const [showTranslation, setShowTranslation] = useState(false);
  const [targetLanguage, setTargetLanguage] = useState('English');
  const [formattedText, setFormattedText] = useState(null);
  const [formatting, setFormatting] = useState(false);
  const [showFormatted, setShowFormatted] = useState(false);
  const [topics, setTopics] = useState([]);
  const [newTopic, setNewTopic] = useState('');
  const [showTopics, setShowTopics] = useState(false);
  const [loadingTopics, setLoadingTopics] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleExport = (format) => {
    window.open(`/api/export/${jobId}?format=${format}`, '_blank');
  };

  const handleAnalyze = async () => {
    if (analysis) {
      setShowAnalysis(!showAnalysis);
      return;
    }

    setAnalyzing(true);
    try {
      const response = await fetch(`/api/analyze/${jobId}?analysis_type=full`, {
        method: 'POST',
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Analysis failed');
      }
      const data = await response.json();
      setAnalysis(data);
      setShowAnalysis(true);
    } catch (err) {
      console.error('Analysis failed:', err);
      alert('Failed to analyze: ' + err.message);
    } finally {
      setAnalyzing(false);
    }
  };

  const handleTranslate = async () => {
    if (translation && translation.target_language === targetLanguage) {
      setShowTranslation(!showTranslation);
      return;
    }

    setTranslating(true);
    try {
      const response = await fetch(`/api/translate/${jobId}?target_language=${encodeURIComponent(targetLanguage)}`, {
        method: 'POST',
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Translation failed');
      }
      const data = await response.json();
      setTranslation(data);
      setShowTranslation(true);
    } catch (err) {
      console.error('Translation failed:', err);
      alert('Failed to translate: ' + err.message);
    } finally {
      setTranslating(false);
    }
  };

  const handleFormat = async () => {
    if (formattedText) {
      setShowFormatted(!showFormatted);
      return;
    }

    setFormatting(true);
    try {
      const response = await fetch(`/api/format/${jobId}`, {
        method: 'POST',
      });
      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Formatting failed');
      }
      const data = await response.json();
      setFormattedText(data.formatted_text);
      setShowFormatted(true);
    } catch (err) {
      console.error('Formatting failed:', err);
      alert('Failed to format: ' + err.message);
    } finally {
      setFormatting(false);
    }
  };

  const fetchTopics = async () => {
    setLoadingTopics(true);
    try {
      const response = await fetch(`/api/history/${jobId}/topics`);
      const data = await response.json();
      setTopics(data.topics || []);
    } catch (err) {
      console.error('Failed to fetch topics:', err);
    } finally {
      setLoadingTopics(false);
    }
  };

  const handleToggleTopics = () => {
    if (!showTopics && topics.length === 0) {
      fetchTopics();
    }
    setShowTopics(!showTopics);
  };

  const handleAddTopic = async (e) => {
    e.preventDefault();
    if (!newTopic.trim()) return;

    try {
      const response = await fetch(`/api/history/${jobId}/topics`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify([newTopic.trim()]),
      });
      if (response.ok) {
        const data = await response.json();
        setTopics(data.topics || []);
        setNewTopic('');
      }
    } catch (err) {
      console.error('Failed to add topic:', err);
    }
  };

  const handleRemoveTopic = async (topic) => {
    try {
      const response = await fetch(`/api/history/${jobId}/topics/${encodeURIComponent(topic)}`, {
        method: 'DELETE',
      });
      if (response.ok) {
        setTopics(topics.filter(t => t !== topic));
      }
    } catch (err) {
      console.error('Failed to remove topic:', err);
    }
  };

  // Simple markdown renderer for formatted text
  const renderMarkdown = (text) => {
    if (!text) return null;
    const lines = text.split('\n');
    const elements = [];
    let key = 0;

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];

      if (line.startsWith('## ')) {
        elements.push(
          <h2 key={key++} className="text-lg font-semibold text-white mt-6 mb-3 border-b border-white/10 pb-2">
            {line.slice(3)}
          </h2>
        );
      } else if (line.startsWith('### ')) {
        elements.push(
          <h3 key={key++} className="text-base font-medium text-white/90 mt-4 mb-2">
            {line.slice(4)}
          </h3>
        );
      } else if (line.startsWith('- ') || line.startsWith('* ')) {
        elements.push(
          <li key={key++} className="text-white/70 ml-4 list-disc">
            {line.slice(2)}
          </li>
        );
      } else if (line.trim() === '') {
        elements.push(<br key={key++} />);
      } else {
        elements.push(
          <p key={key++} className="text-white/70 mb-2">
            {line}
          </p>
        );
      }
    }

    return elements;
  };

  return (
    <div className="w-full">
      <div className="relative group">
        <div className="absolute -inset-1 bg-gradient-to-r from-green-500 to-emerald-500 rounded-2xl blur opacity-20" />
        <div className="relative bg-white/10 backdrop-blur-xl rounded-2xl border border-white/20 overflow-hidden">
          {/* Header */}
          <div className="px-6 py-4 border-b border-white/10">
            <div className="flex justify-between items-start gap-4">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <svg className="w-5 h-5 text-green-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <span className="text-sm text-green-400 font-medium">Transcription Complete</span>
                </div>
                <h2 className="text-xl font-semibold text-white truncate">{title}</h2>
                {filePath && (
                  <p className="text-sm text-white/40 mt-1 truncate" title={filePath}>
                    Saved to: {filePath}
                  </p>
                )}
              </div>
              <div className="flex gap-2 flex-shrink-0">
                <button
                  onClick={handleCopy}
                  className={`px-4 py-2 rounded-xl font-medium transition-all duration-200 flex items-center gap-2 ${
                    copied
                      ? 'bg-green-500/20 text-green-400 border border-green-500/30'
                      : 'bg-white/10 text-white/70 hover:text-white hover:bg-white/20 border border-white/10'
                  }`}
                >
                  {copied ? (
                    <>
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                      Copied!
                    </>
                  ) : (
                    <>
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                      </svg>
                      Copy
                    </>
                  )}
                </button>
                <div className="relative">
                  <select
                    onChange={(e) => {
                      if (e.target.value) {
                        handleExport(e.target.value);
                        e.target.value = '';
                      }
                    }}
                    className="appearance-none px-4 py-2 pr-10 rounded-xl bg-white/10 text-white/70 font-medium cursor-pointer focus:outline-none border border-white/10 hover:bg-white/20 hover:text-white transition-all"
                  >
                    <option value="" className="text-gray-900">Export</option>
                    <option value="txt" className="text-gray-900">TXT</option>
                    <option value="srt" className="text-gray-900">SRT Subtitles</option>
                    <option value="vtt" className="text-gray-900">VTT Subtitles</option>
                  </select>
                  <svg className="w-4 h-4 absolute right-3 top-1/2 -translate-y-1/2 text-white/50 pointer-events-none" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </div>
              </div>
            </div>
          </div>

          {/* Transcription Content */}
          <div className="p-6 max-h-96 overflow-y-auto">
            <p
              className="text-white/80 whitespace-pre-wrap leading-relaxed"
              dir={isRTLText(text) ? 'rtl' : 'ltr'}
              style={{ textAlign: isRTLText(text) ? 'right' : 'left' }}
            >
              {text}
            </p>
          </div>

          {/* AI Analysis Section */}
          <div className="px-6 py-4 border-t border-white/10">
            <button
              onClick={handleAnalyze}
              disabled={analyzing}
              className="w-full px-4 py-3 rounded-xl bg-gradient-to-r from-purple-500/20 to-indigo-500/20 hover:from-purple-500/30 hover:to-indigo-500/30 border border-purple-500/30 text-white font-medium transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-50"
            >
              {analyzing ? (
                <>
                  <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Analyzing with AI...
                </>
              ) : (
                <>
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
                  </svg>
                  {analysis ? (showAnalysis ? 'Hide AI Analysis' : 'Show AI Analysis') : 'Analyze with AI'}
                </>
              )}
            </button>

            {/* Analysis Results */}
            {showAnalysis && analysis && (
              <div className="mt-4 space-y-4">
                {/* Summary */}
                {analysis.summary && (
                  <div className="p-4 rounded-xl bg-purple-500/10 border border-purple-500/20">
                    <div className="flex items-center justify-between mb-2">
                      <h4 className="text-sm font-semibold text-purple-300 flex items-center gap-2">
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                        Summary
                      </h4>
                      <button
                        onClick={async () => {
                          await navigator.clipboard.writeText(analysis.summary);
                          alert('Summary copied!');
                        }}
                        className="px-2 py-1 rounded-lg bg-purple-500/20 text-purple-300 text-xs hover:bg-purple-500/30 transition-all flex items-center gap-1"
                      >
                        <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                        </svg>
                        Copy
                      </button>
                    </div>
                    <p
                      className="text-white/70 text-sm leading-relaxed"
                      dir={isRTLText(analysis.summary) ? 'rtl' : 'ltr'}
                      style={{ textAlign: isRTLText(analysis.summary) ? 'right' : 'left' }}
                    >
                      {analysis.summary}
                    </p>
                  </div>
                )}

                {/* Key Takeaways */}
                {analysis.takeaways && analysis.takeaways.length > 0 && (() => {
                  const takeawaysRTL = analysis.takeaways.some(t => isRTLText(t));
                  const takeawaysText = analysis.takeaways.map((t, i) => `${i + 1}. ${t}`).join('\n');
                  return (
                    <div className="p-4 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="text-sm font-semibold text-indigo-300 flex items-center gap-2">
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2m-6 9l2 2 4-4" />
                          </svg>
                          Key Takeaways
                        </h4>
                        <button
                          onClick={async () => {
                            await navigator.clipboard.writeText(takeawaysText);
                            alert('Key takeaways copied!');
                          }}
                          className="px-2 py-1 rounded-lg bg-indigo-500/20 text-indigo-300 text-xs hover:bg-indigo-500/30 transition-all flex items-center gap-1"
                        >
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                          </svg>
                          Copy
                        </button>
                      </div>
                      <ul
                        className="space-y-2"
                        dir={takeawaysRTL ? 'rtl' : 'ltr'}
                        style={{ textAlign: takeawaysRTL ? 'right' : 'left' }}
                      >
                        {analysis.takeaways.map((point, index) => (
                          <li key={index} className="text-white/70 text-sm flex gap-2" style={{ flexDirection: takeawaysRTL ? 'row-reverse' : 'row' }}>
                            <span className="text-indigo-400 font-medium">{index + 1}.</span>
                            <span>{point}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  );
                })()}

                {/* Topics */}
                {analysis.topics && analysis.topics.length > 0 && (() => {
                  const topicsRTL = analysis.topics.some(t => isRTLText(t));
                  const topicsText = analysis.topics.join(', ');
                  return (
                    <div className="p-4 rounded-xl bg-pink-500/10 border border-pink-500/20">
                      <div className="flex items-center justify-between mb-3">
                        <h4 className="text-sm font-semibold text-pink-300 flex items-center gap-2">
                          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                          </svg>
                          Topics Discussed
                        </h4>
                        <button
                          onClick={async () => {
                            await navigator.clipboard.writeText(topicsText);
                            alert('Topics copied!');
                          }}
                          className="px-2 py-1 rounded-lg bg-pink-500/20 text-pink-300 text-xs hover:bg-pink-500/30 transition-all flex items-center gap-1"
                        >
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z" />
                          </svg>
                          Copy
                        </button>
                      </div>
                      <div
                        className="flex flex-wrap gap-2"
                        dir={topicsRTL ? 'rtl' : 'ltr'}
                      >
                        {analysis.topics.map((topic, index) => (
                          <span
                            key={index}
                            className="px-3 py-1 rounded-full bg-pink-500/20 text-pink-300 text-sm"
                          >
                            {topic}
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })()}
              </div>
            )}
          </div>

          {/* Translation Section */}
          <div className="px-6 py-4 border-t border-white/10">
            <div className="flex gap-3 items-center">
              <select
                value={targetLanguage}
                onChange={(e) => setTargetLanguage(e.target.value)}
                className="px-3 py-2 rounded-xl bg-white/10 text-white/90 font-medium cursor-pointer focus:outline-none border border-white/10 hover:bg-white/20 transition-all"
              >
                {LANGUAGES.map((lang) => (
                  <option key={lang} value={lang} className="text-gray-900">
                    {lang}
                  </option>
                ))}
              </select>
              <button
                onClick={handleTranslate}
                disabled={translating}
                className="flex-1 px-4 py-3 rounded-xl bg-gradient-to-r from-cyan-500/20 to-blue-500/20 hover:from-cyan-500/30 hover:to-blue-500/30 border border-cyan-500/30 text-white font-medium transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-50"
              >
                {translating ? (
                  <>
                    <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Translating...
                  </>
                ) : (
                  <>
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129" />
                    </svg>
                    {translation && translation.target_language === targetLanguage
                      ? (showTranslation ? 'Hide Translation' : 'Show Translation')
                      : `Translate to ${targetLanguage}`}
                  </>
                )}
              </button>
            </div>

            {/* Translation Result */}
            {showTranslation && translation && (() => {
              const translationRTL = RTL_LANGUAGES.includes(translation.target_language) || isRTLText(translation.translation);
              return (
                <div className="mt-4 p-4 rounded-xl bg-cyan-500/10 border border-cyan-500/20">
                  <div className="flex items-center justify-between mb-3">
                    <h4 className="text-sm font-semibold text-cyan-300 flex items-center gap-2">
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 5h12M9 3v2m1.048 9.5A18.022 18.022 0 016.412 9m6.088 9h7M11 21l5-10 5 10M12.751 5C11.783 10.77 8.07 15.61 3 18.129" />
                      </svg>
                      Translation ({translation.target_language})
                    </h4>
                    <button
                      onClick={async () => {
                        await navigator.clipboard.writeText(translation.translation);
                        alert('Translation copied to clipboard!');
                      }}
                      className="px-3 py-1 rounded-lg bg-cyan-500/20 text-cyan-300 text-sm hover:bg-cyan-500/30 transition-all"
                    >
                      Copy
                    </button>
                  </div>
                  <div className="max-h-64 overflow-y-auto">
                    <p
                      className="text-white/70 text-sm leading-relaxed whitespace-pre-wrap"
                      dir={translationRTL ? 'rtl' : 'ltr'}
                      style={{ textAlign: translationRTL ? 'right' : 'left' }}
                    >
                      {translation.translation}
                    </p>
                  </div>
                </div>
              );
            })()}
          </div>

          {/* Format with AI Section */}
          <div className="px-6 py-4 border-t border-white/10">
            <button
              onClick={handleFormat}
              disabled={formatting}
              className="w-full px-4 py-3 rounded-xl bg-gradient-to-r from-amber-500/20 to-orange-500/20 hover:from-amber-500/30 hover:to-orange-500/30 border border-amber-500/30 text-white font-medium transition-all duration-200 flex items-center justify-center gap-2 disabled:opacity-50"
            >
              {formatting ? (
                <>
                  <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Formatting with AI...
                </>
              ) : (
                <>
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16m-7 6h7" />
                  </svg>
                  {formattedText ? (showFormatted ? 'Hide Formatted Version' : 'Show Formatted Version') : 'Format with Headers'}
                </>
              )}
            </button>

            {/* Formatted Result */}
            {showFormatted && formattedText && (
              <div className="mt-4 p-4 rounded-xl bg-amber-500/10 border border-amber-500/20">
                <div className="flex items-center justify-between mb-3">
                  <h4 className="text-sm font-semibold text-amber-300 flex items-center gap-2">
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16m-7 6h7" />
                    </svg>
                    Formatted Transcription
                  </h4>
                  <button
                    onClick={async () => {
                      await navigator.clipboard.writeText(formattedText);
                      alert('Formatted text copied!');
                    }}
                    className="px-3 py-1 rounded-lg bg-amber-500/20 text-amber-300 text-sm hover:bg-amber-500/30 transition-all"
                  >
                    Copy
                  </button>
                </div>
                <div
                  className="max-h-96 overflow-y-auto prose prose-invert prose-sm"
                  dir={isRTLText(formattedText) ? 'rtl' : 'ltr'}
                  style={{ textAlign: isRTLText(formattedText) ? 'right' : 'left' }}
                >
                  {renderMarkdown(formattedText)}
                </div>
              </div>
            )}
          </div>

          {/* Topics Management Section */}
          <div className="px-6 py-4 border-t border-white/10">
            <button
              onClick={handleToggleTopics}
              className="w-full px-4 py-3 rounded-xl bg-gradient-to-r from-pink-500/20 to-rose-500/20 hover:from-pink-500/30 hover:to-rose-500/30 border border-pink-500/30 text-white font-medium transition-all duration-200 flex items-center justify-center gap-2"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
              </svg>
              {showTopics ? 'Hide Topics' : 'Manage Topics'}
            </button>

            {/* Topics Editor */}
            {showTopics && (
              <div className="mt-4 p-4 rounded-xl bg-pink-500/10 border border-pink-500/20">
                <h4 className="text-sm font-semibold text-pink-300 mb-3 flex items-center gap-2">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                  </svg>
                  Video Topics
                </h4>

                {/* Add Topic Form */}
                <form onSubmit={handleAddTopic} className="flex gap-2 mb-4">
                  <input
                    type="text"
                    value={newTopic}
                    onChange={(e) => setNewTopic(e.target.value)}
                    placeholder="Add a topic..."
                    className="flex-1 px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-pink-500 focus:border-transparent text-sm"
                  />
                  <button
                    type="submit"
                    className="px-4 py-2 bg-pink-500/20 hover:bg-pink-500/30 border border-pink-500/30 rounded-lg text-pink-300 text-sm font-medium transition-all"
                  >
                    Add
                  </button>
                </form>

                {/* Topics List */}
                {loadingTopics ? (
                  <div className="flex justify-center py-4">
                    <svg className="w-6 h-6 animate-spin text-pink-400" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                  </div>
                ) : topics.length === 0 ? (
                  <p className="text-white/40 text-sm text-center py-4">
                    No topics yet. Add topics manually or run AI analysis to generate them.
                  </p>
                ) : (
                  <div className="flex flex-wrap gap-2">
                    {topics.map((topic, index) => (
                      <span
                        key={index}
                        className="group px-3 py-1 rounded-full bg-pink-500/20 text-pink-300 text-sm flex items-center gap-2"
                      >
                        {topic}
                        <button
                          onClick={() => handleRemoveTopic(topic)}
                          className="opacity-0 group-hover:opacity-100 hover:text-red-400 transition-all"
                        >
                          <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                          </svg>
                        </button>
                      </span>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
