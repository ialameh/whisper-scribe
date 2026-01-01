import { useState, useEffect } from 'react';

export default function TopicsPanel({ isOpen, onClose, onSelectVideo }) {
  const [topics, setTopics] = useState([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedTopic, setSelectedTopic] = useState(null);
  const [topicVideos, setTopicVideos] = useState([]);
  const [loadingVideos, setLoadingVideos] = useState(false);

  useEffect(() => {
    if (isOpen) {
      fetchTopics();
    }
  }, [isOpen, search]);

  const fetchTopics = async () => {
    setLoading(true);
    try {
      const url = search
        ? `/api/topics?search=${encodeURIComponent(search)}`
        : '/api/topics';
      const response = await fetch(url);
      const data = await response.json();
      setTopics(data.topics);
    } catch (err) {
      console.error('Failed to fetch topics:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleTopicClick = async (topic) => {
    setSelectedTopic(topic);
    setLoadingVideos(true);
    try {
      const response = await fetch(`/api/topics/${encodeURIComponent(topic.key || topic.name)}/videos`);
      const data = await response.json();
      setTopicVideos(data.videos);
    } catch (err) {
      console.error('Failed to fetch topic videos:', err);
    } finally {
      setLoadingVideos(false);
    }
  };

  const handleBack = () => {
    setSelectedTopic(null);
    setTopicVideos([]);
  };

  const handleVideoSelect = (video) => {
    if (onSelectVideo) {
      onSelectVideo(video);
    }
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50">
      <div className="relative max-w-3xl w-full mx-4 max-h-[85vh] flex flex-col">
        <div className="absolute -inset-1 bg-gradient-to-r from-pink-500 to-purple-500 rounded-2xl blur opacity-30" />
        <div className="relative bg-slate-900 rounded-2xl border border-white/10 overflow-hidden flex flex-col max-h-[85vh]">
          {/* Header */}
          <div className="px-6 py-4 border-b border-white/10 flex justify-between items-center flex-shrink-0">
            <div className="flex items-center gap-3">
              {selectedTopic ? (
                <button
                  onClick={handleBack}
                  className="p-2 rounded-lg bg-white/10 hover:bg-white/20 transition-colors"
                >
                  <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
                  </svg>
                </button>
              ) : (
                <div className="p-2 rounded-lg bg-pink-500/20">
                  <svg className="w-5 h-5 text-pink-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                  </svg>
                </div>
              )}
              <h2 className="text-xl font-semibold text-white">
                {selectedTopic ? selectedTopic.name : 'Topics'}
              </h2>
              {selectedTopic && (
                <span className="text-sm text-white/40">
                  ({topicVideos.length} video{topicVideos.length !== 1 ? 's' : ''})
                </span>
              )}
            </div>
            <button onClick={onClose} className="p-1 text-white/50 hover:text-white transition-colors">
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Search - only show in topic list view */}
          {!selectedTopic && (
            <div className="px-6 py-4 border-b border-white/5 flex-shrink-0">
              <div className="relative">
                <svg className="w-5 h-5 absolute left-4 top-1/2 -translate-y-1/2 text-white/30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search topics..."
                  className="w-full pl-12 pr-4 py-3 bg-white/5 border border-white/10 rounded-xl text-white placeholder-white/30 focus:outline-none focus:ring-2 focus:ring-pink-500 focus:border-transparent"
                />
              </div>
            </div>
          )}

          {/* Content */}
          <div className="flex-1 overflow-y-auto p-4">
            {selectedTopic ? (
              // Video list for selected topic
              loadingVideos ? (
                <div className="flex items-center justify-center py-12">
                  <svg className="w-8 h-8 animate-spin text-pink-500" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                </div>
              ) : topicVideos.length === 0 ? (
                <div className="text-center py-12">
                  <p className="text-white/40">No videos found for this topic</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {topicVideos.map((video) => (
                    <div
                      key={video.id}
                      onClick={() => handleVideoSelect(video)}
                      className="group flex gap-4 p-4 bg-white/5 hover:bg-white/10 rounded-xl cursor-pointer transition-all border border-transparent hover:border-white/10"
                    >
                      {video.thumbnail && (
                        <div className="relative flex-shrink-0">
                          <img
                            src={video.thumbnail}
                            alt=""
                            className="w-28 h-20 object-cover rounded-lg"
                          />
                          {video.duration && (
                            <span className="absolute bottom-1 right-1 px-1.5 py-0.5 bg-black/70 rounded text-xs text-white font-medium">
                              {video.duration}
                            </span>
                          )}
                        </div>
                      )}
                      <div className="flex-1 min-w-0 py-1">
                        <h4 className="font-medium text-white group-hover:text-pink-300 transition-colors line-clamp-2">
                          {video.title}
                        </h4>
                        {video.created_at && (
                          <p className="text-xs text-white/40 mt-2">
                            {new Date(video.created_at).toLocaleDateString(undefined, {
                              year: 'numeric',
                              month: 'short',
                              day: 'numeric'
                            })}
                          </p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )
            ) : (
              // Topics list
              loading ? (
                <div className="flex items-center justify-center py-12">
                  <svg className="w-8 h-8 animate-spin text-pink-500" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                </div>
              ) : topics.length === 0 ? (
                <div className="text-center py-12">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-white/5 flex items-center justify-center">
                    <svg className="w-8 h-8 text-white/20" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                    </svg>
                  </div>
                  <p className="text-white/40">
                    {search ? 'No topics found' : 'No topics yet. Analyze some videos to generate topics!'}
                  </p>
                </div>
              ) : (
                <div className="flex flex-wrap gap-3">
                  {topics.map((topic) => (
                    <button
                      key={topic.key || topic.name}
                      onClick={() => handleTopicClick(topic)}
                      className="group px-4 py-2 bg-gradient-to-r from-pink-500/10 to-purple-500/10 hover:from-pink-500/20 hover:to-purple-500/20 border border-pink-500/20 hover:border-pink-500/40 rounded-full transition-all flex items-center gap-2"
                    >
                      <span className="text-pink-300 group-hover:text-pink-200 font-medium">
                        {topic.name}
                      </span>
                      <span className="text-xs px-2 py-0.5 bg-white/10 rounded-full text-white/60">
                        {topic.video_count}
                      </span>
                    </button>
                  ))}
                </div>
              )
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
