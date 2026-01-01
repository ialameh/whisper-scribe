export default function VideoPreview({ preview, onConfirm, onCancel, isLoading }) {
  return (
    <div className="w-full max-w-2xl">
      <div className="relative group">
        <div className="absolute -inset-1 bg-gradient-to-r from-indigo-500 to-purple-500 rounded-2xl blur opacity-20" />
        <div className="relative bg-white/10 backdrop-blur-xl rounded-2xl border border-white/20 overflow-hidden">
          <div className="flex gap-4 p-5">
            {preview.thumbnail && (
              <div className="relative flex-shrink-0">
                <img
                  src={preview.thumbnail}
                  alt={preview.title}
                  className="w-44 h-28 object-cover rounded-xl"
                />
                <div className="absolute bottom-2 right-2 px-2 py-0.5 bg-black/70 rounded text-xs text-white font-medium">
                  {preview.duration}
                </div>
              </div>
            )}
            <div className="flex-1 min-w-0 py-1">
              <h3 className="font-semibold text-white text-lg leading-snug line-clamp-2">{preview.title}</h3>
              <p className="text-sm text-white/50 mt-2 flex items-center gap-2">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
                {preview.channel}
              </p>
            </div>
          </div>
          <div className="px-5 py-4 bg-white/5 border-t border-white/10 flex justify-end gap-3">
            <button
              onClick={onCancel}
              disabled={isLoading}
              className="px-5 py-2.5 rounded-xl text-white/70 hover:text-white hover:bg-white/10 transition-all duration-200 font-medium"
            >
              Cancel
            </button>
            <button
              onClick={onConfirm}
              disabled={isLoading}
              className="px-6 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-500 hover:from-indigo-600 hover:to-purple-600 text-white font-semibold rounded-xl disabled:opacity-50 transition-all duration-200 flex items-center gap-2 shadow-lg shadow-indigo-500/25"
            >
              {isLoading ? (
                <>
                  <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                  </svg>
                  Starting...
                </>
              ) : (
                <>
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                  </svg>
                  Start Transcription
                </>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
