import { useState, useEffect } from 'react';
import { StoryStep } from './components/ProjectWizard/StoryStep';
import { createProject, uploadSketch, generate3DModel, getModelStatus } from './services/api';
import './App.css';

interface ProjectData {
  title: string;
  synopsis: string;
  genres: string[];
  tone: string;
  sketchFile?: File;
}

interface CreatedProject {
  id: string;
  title: string;
  synopsis: string;
  genres: string[];
  tone: string;
  created_at: string;
  sketch_path?: string;
  model_path?: string;
  model_status?: string;
}

function App() {
  const [currentStep, setCurrentStep] = useState<'story' | 'success'>('story');
  const [projectData, setProjectData] = useState<CreatedProject | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [modelGenerating, setModelGenerating] = useState(false);

  // Poll for model status
  useEffect(() => {
    if (!projectData || projectData.model_status !== 'processing') {
      return;
    }

    const interval = setInterval(async () => {
      try {
        const status = await getModelStatus(projectData.id);
        setProjectData((prev) =>
          prev ? { ...prev, ...status } : null
        );

        if (status.status === 'completed' || status.status === 'failed') {
          clearInterval(interval);
        }
      } catch (err) {
        console.error('Error checking model status:', err);
      }
    }, 3000); // Check every 3 seconds

    return () => clearInterval(interval);
  }, [projectData]);

  const handleStoryComplete = async (data: ProjectData) => {
    setLoading(true);
    setError(null);

    try {
      // Create project
      const project = await createProject({
        title: data.title,
        synopsis: data.synopsis,
        genres: data.genres,
        tone: data.tone,
      });

      let createdProject: CreatedProject = project;

      // Upload sketch if provided
      if (data.sketchFile) {
        const sketchResult = await uploadSketch(project.id, data.sketchFile);
        createdProject = { ...project, sketch_path: sketchResult.sketch_path };

        // Start 3D generation in background
        setModelGenerating(true);
        try {
          const gen3dResult = await generate3DModel(project.id);
          createdProject = { ...createdProject, ...gen3dResult };
        } catch (err) {
          console.error('Error starting 3D generation:', err);
          // Don't fail the whole process if 3D generation fails to start
        } finally {
          setModelGenerating(false);
        }
      }

      setProjectData(createdProject);
      console.log('Project created:', createdProject);
      setCurrentStep('success');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create project');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateAnother = () => {
    setCurrentStep('story');
    setProjectData(null);
  };

  return (
    <div className="app">
      <header className="app-header">
        <h1>VisualScript</h1>
        <p>Visual-First Storyboarding Tool</p>
      </header>

      <main className="app-main">
        {error && <div className="error-banner">{error}</div>}

        {loading && (
          <div className="loading">
            <div className="spinner"></div>
            <p>Creating your project...</p>
          </div>
        )}

        {!loading && currentStep === 'story' && (
          <StoryStep onNext={handleStoryComplete} />
        )}

        {!loading && currentStep === 'success' && projectData && (
          <div className="success-message">
            <h2>✓ Project Created!</h2>
            <p>"{projectData.title}" is ready for visual storyboarding</p>
            <div className="project-summary">
              <p><strong>Genres:</strong> {projectData.genres.join(', ')}</p>
              <p><strong>Tone:</strong> {projectData.tone}</p>
              {projectData.sketch_path && (
                <p><strong>Sketch:</strong> Uploaded ✓</p>
              )}
              {projectData.sketch_path && (
                <div className="model-status">
                  <p><strong>3D Model Status:</strong></p>
                  {projectData.model_status === 'pending' && (
                    <p className="status-pending">⏳ Waiting to process...</p>
                  )}
                  {projectData.model_status === 'processing' && (
                    <p className="status-processing">
                      🔄 Generating 3D model... (this may take a few minutes)
                    </p>
                  )}
                  {projectData.model_status === 'completed' && (
                    <p className="status-completed">✓ 3D model generated successfully!</p>
                  )}
                  {projectData.model_status === 'failed' && (
                    <p className="status-failed">✗ 3D model generation failed</p>
                  )}
                </div>
              )}
            </div>
            <button className="btn-next" onClick={handleCreateAnother}>
              Create Another Project
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
