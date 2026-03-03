"""
Meshy API Client
Handles sketch-to-3D model conversion via Meshy API
"""

import httpx
import logging
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any
from dataclasses import dataclass

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class MeshyResponse:
    """Response from Meshy API"""
    task_id: str
    status: str
    model_url: Optional[str] = None
    error: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class MeshyClient:
    """Meshy API client for 3D model generation"""
    
    def __init__(self, api_key: str = None):
        """
        Initialize Meshy client
        
        Args:
            api_key: Meshy API key (defaults to env var)
        """
        self.api_key = api_key or settings.MESHY_API_KEY
        self.base_url = "https://api.meshy.ai/v2"
        self.client = httpx.AsyncClient(timeout=300.0)
        
        if not self.api_key:
            logger.warning("No Meshy API key provided")
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
    
    async def create_image_to_3d_task(
        self,
        sketch_path: Path,
    ) -> MeshyResponse:
        """
        Create an image-to-3D conversion task by uploading image
        
        Args:
            sketch_path: Path to sketch image file
        
        Returns:
            MeshyResponse with task_id
        """
        try:
            logger.info(f"Creating image-to-3D task for: {sketch_path}")
            
            # Read the image file
            with open(sketch_path, 'rb') as f:
                image_data = f.read()
            
            # Determine MIME type from file extension
            ext = sketch_path.suffix.lower()
            mime_types = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.webp': 'image/webp',
            }
            mime_type = mime_types.get(ext, 'image/jpeg')
            
            # Use a simple filename without special characters
            simple_filename = f"sketch{ext}"
            
            # Prepare multipart form data
            files = {
                'image_file': (simple_filename, image_data, mime_type),
            }
            
            # Try v2 API with correct endpoint: /tasks/image-to-3d
            url = f"{self.base_url}/tasks/image-to-3d?api_key={self.api_key}"
            
            logger.info(f"Sending request to Meshy API v2")
            logger.info(f"URL: {url}")
            logger.info(f"File: {simple_filename}, MIME: {mime_type}, Size: {len(image_data)} bytes")
            
            response = await self.client.post(
                url,
                files=files,
            )
            
            logger.info(f"Meshy API response: {response.status_code}")
            logger.info(f"Response body: {response.text}")
            
            if response.status_code not in [200, 201]:
                error_msg = f"Meshy API error: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return MeshyResponse(
                    task_id="",
                    status="failed",
                    error=error_msg,
                )
            
            data_resp = response.json()
            logger.info(f"Meshy response data: {data_resp}")
            
            task_id = data_resp.get("result", {}).get("id", "")
            if not task_id:
                logger.error(f"No task ID in response: {data_resp}")
            
            return MeshyResponse(
                task_id=task_id,
                status=data_resp.get("status", "processing"),
                data=data_resp,
            )
        
        except Exception as e:
            logger.error(f"Error creating image-to-3D task: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return MeshyResponse(
                task_id="",
                status="error",
                error=str(e),
            )
    
    async def check_task_status(self, task_id: str) -> MeshyResponse:
        """
        Check the status of a Meshy task
        
        Args:
            task_id: Meshy task ID
        
        Returns:
            MeshyResponse with current status
        """
        try:
            url = f"{self.base_url}/tasks/image-to-3d/{task_id}?api_key={self.api_key}"
            
            logger.info(f"Checking task status: {task_id}")
            
            response = await self.client.get(url)
            
            if response.status_code != 200:
                error_msg = f"Error checking task: {response.status_code} - {response.text}"
                logger.error(error_msg)
                return MeshyResponse(
                    task_id=task_id,
                    status="error",
                    error=error_msg,
                )
            
            data = response.json()
            result = data.get("result", {})
            status = data.get("status", "unknown")
            
            logger.debug(f"Task {task_id} status: {status}")
            
            return MeshyResponse(
                task_id=task_id,
                status=status,
                model_url=result.get("model_urls", {}).get("glb") if result else None,
                data=data,
            )
        
        except Exception as e:
            logger.error(f"Error checking task status: {e}")
            return MeshyResponse(
                task_id=task_id,
                status="error",
                error=str(e),
            )
    
    async def wait_for_completion(
        self,
        task_id: str,
        max_wait_seconds: int = 600,
        check_interval: int = 10,
    ) -> MeshyResponse:
        """
        Wait for a Meshy task to complete
        
        Args:
            task_id: Meshy task ID
            max_wait_seconds: Maximum time to wait
            check_interval: Seconds between status checks
        
        Returns:
            MeshyResponse when complete
        """
        logger.info(f"Waiting for Meshy task {task_id} to complete...")
        
        elapsed = 0
        while elapsed < max_wait_seconds:
            response = await self.check_task_status(task_id)
            
            if response.status in ["succeeded", "SUCCEEDED"]:
                logger.info(f"Task {task_id} completed successfully")
                return response
            
            if response.status in ["failed", "FAILED", "error"]:
                logger.error(f"Task {task_id} failed: {response.error}")
                return response
            
            logger.debug(f"Task {task_id} status: {response.status}, elapsed: {elapsed}s")
            
            # Wait before next check
            await asyncio.sleep(check_interval)
            elapsed += check_interval
        
        logger.warning(f"Task {task_id} did not complete within {max_wait_seconds}s")
        return MeshyResponse(
            task_id=task_id,
            status="timeout",
            error=f"Task did not complete within {max_wait_seconds} seconds",
        )
    
    async def download_model(
        self,
        model_url: str,
        output_path: Path,
    ) -> bool:
        """
        Download generated 3D model
        
        Args:
            model_url: URL to download from
            output_path: Where to save the model
        
        Returns:
            True if successful
        """
        try:
            logger.info(f"Downloading model from: {model_url}")
            
            response = await self.client.get(model_url)
            
            if response.status_code != 200:
                logger.error(f"Failed to download model: {response.status_code}")
                return False
            
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(response.content)
            
            logger.info(f"Model saved to: {output_path}")
            return True
        
        except Exception as e:
            logger.error(f"Error downloading model: {e}")
            return False


async def convert_sketch_to_3d(
    sketch_path: Path,
    output_dir: Path,
) -> Optional[Dict[str, Any]]:
    """
    Convert a sketch image to 3D model
    
    Args:
        sketch_path: Path to sketch image
        output_dir: Where to save the model
    
    Returns:
        Dict with task_id and model_path, or None if failed
    """
    client = MeshyClient()
    
    try:
        # Create conversion task
        task_response = await client.create_image_to_3d_task(sketch_path)
        
        if not task_response.task_id:
            logger.error("Failed to create Meshy task")
            return None
        
        logger.info(f"Created task: {task_response.task_id}")
        
        # Wait for completion
        result = await client.wait_for_completion(task_response.task_id)
        
        if result.status not in ["succeeded", "SUCCEEDED"]:
            logger.error(f"Task failed: {result.error}")
            return None
        
        if not result.model_url:
            logger.error("No model URL in response")
            return None
        
        # Download model
        output_path = output_dir / f"{task_response.task_id}.glb"
        success = await client.download_model(result.model_url, output_path)
        
        if not success:
            return None
        
        return {
            "task_id": task_response.task_id,
            "model_path": str(output_path),
            "model_url": result.model_url,
        }
    
    finally:
        await client.close()
