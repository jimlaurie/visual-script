import { useState } from 'react';
import './StoryStep.css';

interface StoryData {
  title: string;
  synopsis: string;
  genres: string[];
  tone: string;
  sketchFile?: File;
}

interface StoryStepProps {
  onNext: (data: StoryData) => void;
  initialData?: StoryData;
}

const GENRES = ['noir', 'drama', 'mystery', 'sci-fi', 'comedy', 'horror', 'romance', 'action'];
const TONES = ['dark', 'light', 'dramatic', 'comedic', 'suspenseful', 'romantic'];

export function StoryStep({ onNext, initialData }: StoryStepProps) {
  const [title, setTitle] = useState(initialData?.title || '');
  const [synopsis, setSynopsis] = useState(initialData?.synopsis || '');
  const [selectedGenres, setSelectedGenres] = useState<string[]>(initialData?.genres || []);
  const [tone, setTone] = useState(initialData?.tone || '');
  const [sketchFile, setSketchFile] = useState<File | null>(null);
  const [sketchPreview, setSketchPreview] = useState<string | null>(null);

  const handleGenreToggle = (genre: string) => {
    setSelectedGenres((prev) =>
      prev.includes(genre) ? prev.filter((g) => g !== genre) : [...prev, genre]
    );
  };

  const handleSketchChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      // Validate file type
      if (!file.type.startsWith('image/')) {
        alert('Please select an image file');
        return;
      }

      // Validate file size (max 10MB)
      if (file.size > 10 * 1024 * 1024) {
        alert('File size must be less than 10MB');
        return;
      }

      setSketchFile(file);

      // Create preview
      const reader = new FileReader();
      reader.onload = (event) => {
        setSketchPreview(event.target?.result as string);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!title.trim() || !synopsis.trim() || selectedGenres.length === 0 || !tone) {
      alert('Please fill in all fields');
      return;
    }

    onNext({
      title: title.trim(),
      synopsis: synopsis.trim(),
      genres: selectedGenres,
      tone,
      sketchFile: sketchFile || undefined,
    });
  };

  return (
    <div className="story-step">
      <h2>Create New Project</h2>
      <p className="subtitle">Start your visual storyboarding journey</p>

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="title">Project Title *</label>
          <input
            id="title"
            type="text"
            placeholder="e.g., The Detective's Shadow"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
          />
        </div>

        <div className="form-group">
          <label htmlFor="synopsis">Story Synopsis *</label>
          <textarea
            id="synopsis"
            placeholder="A brief description of your story..."
            value={synopsis}
            onChange={(e) => setSynopsis(e.target.value)}
            rows={4}
            required
          />
        </div>

        <div className="form-group">
          <label>Genres * (select at least one)</label>
          <div className="genre-grid">
            {GENRES.map((genre) => (
              <button
                key={genre}
                type="button"
                className={`genre-btn ${selectedGenres.includes(genre) ? 'selected' : ''}`}
                onClick={() => handleGenreToggle(genre)}
              >
                {genre}
              </button>
            ))}
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="tone">Tone *</label>
          <select
            id="tone"
            value={tone}
            onChange={(e) => setTone(e.target.value)}
            required
          >
            <option value="">Select a tone...</option>
            {TONES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="sketch">Initial Sketch (Optional)</label>
          <div className="file-upload">
            <input
              id="sketch"
              type="file"
              accept="image/*"
              onChange={handleSketchChange}
              className="file-input"
            />
            <label htmlFor="sketch" className="file-label">
              {sketchFile ? `📁 ${sketchFile.name}` : '📸 Click to upload sketch or drag and drop'}
            </label>
          </div>
          {sketchPreview && (
            <div className="sketch-preview">
              <img src={sketchPreview} alt="Sketch preview" />
              <button
                type="button"
                className="btn-remove"
                onClick={() => {
                  setSketchFile(null);
                  setSketchPreview(null);
                }}
              >
                ✕ Remove
              </button>
            </div>
          )}
        </div>

        <button type="submit" className="btn-next">
          Next →
        </button>
      </form>
    </div>
  );
}
