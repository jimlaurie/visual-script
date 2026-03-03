const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

interface CreateProjectData {
  title: string;
  synopsis: string;
  genres: string[];
  tone: string;
}

interface Project {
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

interface SketchUploadResponse {
  project_id: string;
  sketch_path: string;
  file_size: number;
}

interface Model3DResponse {
  project_id: string;
  model_path: string | null;
  status: string;
  task_id?: string;
}

export async function createProject(data: CreateProjectData): Promise<Project> {
  const response = await fetch(`${API_URL}/api/v1/projects`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    throw new Error(`Failed to create project: ${response.statusText}`);
  }

  return response.json();
}

export async function uploadSketch(
  projectId: string,
  file: File
): Promise<SketchUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await fetch(
    `${API_URL}/api/v1/projects/${projectId}/sketch`,
    {
      method: 'POST',
      body: formData,
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to upload sketch: ${response.statusText}`);
  }

  return response.json();
}

export async function generate3DModel(projectId: string): Promise<Model3DResponse> {
  const response = await fetch(
    `${API_URL}/api/v1/projects/${projectId}/generate-3d`,
    {
      method: 'POST',
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to generate 3D model: ${response.statusText}`);
  }

  return response.json();
}

export async function getModelStatus(projectId: string): Promise<Model3DResponse> {
  const response = await fetch(
    `${API_URL}/api/v1/projects/${projectId}/model-status`
  );

  if (!response.ok) {
    throw new Error(`Failed to get model status: ${response.statusText}`);
  }

  return response.json();
}

export async function getProject(id: string): Promise<Project> {
  const response = await fetch(`${API_URL}/api/v1/projects/${id}`);
  
  if (!response.ok) {
    throw new Error(`Failed to fetch project: ${response.statusText}`);
  }

  return response.json();
}

export async function listProjects(): Promise<Project[]> {
  const response = await fetch(`${API_URL}/api/v1/projects`);
  
  if (!response.ok) {
    throw new Error(`Failed to fetch projects: ${response.statusText}`);
  }

  return response.json();
}
