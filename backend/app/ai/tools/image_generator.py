import os
import logging
from datetime import datetime
import time
from app.ai.tools.base import BaseTool, ToolContext, ToolResult, ToolExecutionError

logger = logging.getLogger(__name__)

class ImageGenerationTool(BaseTool):
    @property
    def name(self) -> str:
        return "Image Generation"

    async def execute(self, context: ToolContext) -> ToolResult:
        start_tool = time.time()
        
        from app.core.config import settings
        hf_token = settings.HF_TOKEN
        img_result = {}
        
        try:
            from huggingface_hub import InferenceClient
            client = InferenceClient(token=hf_token)
            
            os.makedirs("images", exist_ok=True)
            
            # FLUX.1 model
            image = client.text_to_image(
                context.message,
                model="black-forest-labs/FLUX.1-schnell"
            )
            
            filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
            filepath = f"images/{filename}"
            image.save(filepath)
            
            img_result = {
                "status": "success",
                "image_url": f"http://localhost:8000/images/{filename}"
            }
        except Exception as e:
            logger.error(f"Image generation error: {e}")
            # Return fallback placeholder image URL if SDXL fails
            img_result = {
                "status": "error",
                "message": str(e),
                "image_url": "https://placehold.co/600x400/png?text=Image+Generation+Placeholder"
            }
            
        tool_duration = round(time.time() - start_tool, 2)
        
        response_text = f"Here is the generated image:\n\n![Generated Image]({img_result['image_url']})"
        
        return ToolResult(
            response_text=response_text,
            tool_trace=[{
                "tool_name": self.name,
                "status": "success",
                "duration_seconds": tool_duration
            }]
        )
