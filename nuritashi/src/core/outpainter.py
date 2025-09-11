import torch
from PIL import Image, ImageDraw
import numpy as np
from diffusers import AutoencoderKL, TCDScheduler
from diffusers.models.model_loading_utils import load_state_dict
from huggingface_hub import hf_hub_download
from utils.controlnet_union import ControlNetModel_Union
from utils.pipeline_fill_sd_xl import StableDiffusionXLFillPipeline


class StableDiffusionOutpainter:
    """
    A simplified API for image outpainting using Stable Diffusion XL with ControlNet.
    """
    
    def __init__(self, device="cuda"):
        self.device = device
        self._load_models()
    
    def _load_models(self):
        """Load and initialize the models."""
        print("Loading models...")
        
        # Load ControlNet Union model
        config_file = hf_hub_download(
            "xinsir/controlnet-union-sdxl-1.0",
            filename="config_promax.json",
        )
        
        config = ControlNetModel_Union.load_config(config_file)
        controlnet_model = ControlNetModel_Union.from_config(config)
        model_file = hf_hub_download(
            "xinsir/controlnet-union-sdxl-1.0",
            filename="diffusion_pytorch_model_promax.safetensors",
        )
        state_dict = load_state_dict(model_file)
        model, _, _, _, _ = ControlNetModel_Union._load_pretrained_model(
            controlnet_model, state_dict, model_file, "xinsir/controlnet-union-sdxl-1.0"
        )
        model.to(device=self.device, dtype=torch.float16)
        
        # Load VAE
        vae = AutoencoderKL.from_pretrained(
            "madebyollin/sdxl-vae-fp16-fix", torch_dtype=torch.float16
        ).to(self.device)
        
        # Initialize pipeline
        self.pipe = StableDiffusionXLFillPipeline.from_pretrained(
            "SG161222/RealVisXL_V5.0_Lightning",
            torch_dtype=torch.float16,
            vae=vae,
            controlnet=model,
            variant="fp16",
        ).to(self.device)
        
        self.pipe.scheduler = TCDScheduler.from_config(self.pipe.scheduler.config)
        print("Models loaded successfully!")
    
    def _prepare_image_and_mask(self, image, target_width, target_height, alignment="Middle", overlap_percentage=10):
        """
        Prepare the image and mask for outpainting.
        
        Args:
            image: PIL Image - Input image
            target_width: int - Target output width
            target_height: int - Target output height
            alignment: str - Image alignment ("Middle", "Left", "Right", "Top", "Bottom")
            overlap_percentage: int - Percentage of overlap for blending
        
        Returns:
            tuple: (background_image, mask_image)
        """
        target_size = (target_width, target_height)
        
        # Calculate scaling to fit image within target size
        scale_factor = min(target_size[0] / image.width, target_size[1] / image.height)
        new_width = int(image.width * scale_factor)
        new_height = int(image.height * scale_factor)
        
        # Resize source image
        source = image.resize((new_width, new_height), Image.LANCZOS)
        
        # Calculate margins based on alignment
        if alignment == "Middle":
            margin_x = (target_size[0] - new_width) // 2
            margin_y = (target_size[1] - new_height) // 2
        elif alignment == "Left":
            margin_x = 0
            margin_y = (target_size[1] - new_height) // 2
        elif alignment == "Right":
            margin_x = target_size[0] - new_width
            margin_y = (target_size[1] - new_height) // 2
        elif alignment == "Top":
            margin_x = (target_size[0] - new_width) // 2
            margin_y = 0
        elif alignment == "Bottom":
            margin_x = (target_size[0] - new_width) // 2
            margin_y = target_size[1] - new_height
        else:
            raise ValueError(f"Invalid alignment: {alignment}")
        
        # Ensure margins are valid
        margin_x = max(0, min(margin_x, target_size[0] - new_width))
        margin_y = max(0, min(margin_y, target_size[1] - new_height))
        
        # Create background and paste source
        background = Image.new('RGB', target_size, (255, 255, 255))
        background.paste(source, (margin_x, margin_y))
        
        # Create mask
        mask = Image.new('L', target_size, 255)
        mask_draw = ImageDraw.Draw(mask)
        
        # Calculate overlap areas
        overlap_x = int(new_width * (overlap_percentage / 100))
        overlap_y = int(new_height * (overlap_percentage / 100))
        overlap_x = max(overlap_x, 1)
        overlap_y = max(overlap_y, 1)
        
        # Define mask area (black = inpaint, white = keep)
        mask_draw.rectangle([
            (margin_x + overlap_x, margin_y + overlap_y),
            (margin_x + new_width - overlap_x, margin_y + new_height - overlap_y)
        ], fill=0)
        
        return background, mask
    
    def outpaint(self, 
                 input_image, 
                 target_width, 
                 target_height, 
                 prompt="high quality, 4k",
                 alignment="Middle",
                 overlap_percentage=10,
                 num_inference_steps=8):
        """
        Perform outpainting on the input image.
        
        Args:
            input_image: PIL.Image - The input image to outpaint
            target_width: int - Target output width
            target_height: int - Target output height  
            prompt: str - Text prompt for generation
            alignment: str - Image alignment ("Middle", "Left", "Right", "Top", "Bottom")
            overlap_percentage: int - Percentage of overlap for blending (1-50)
            num_inference_steps: int - Number of inference steps (4-12)
        
        Returns:
            PIL.Image - The outpainted image
        """
        # Validate inputs
        if not isinstance(input_image, Image.Image):
            raise ValueError("input_image must be a PIL Image")
        
        if target_width < 512 or target_height < 512:
            raise ValueError("Target dimensions must be at least 512x512")
            
        if overlap_percentage < 1 or overlap_percentage > 50:
            raise ValueError("overlap_percentage must be between 1 and 50")
            
        if num_inference_steps < 4 or num_inference_steps > 12:
            raise ValueError("num_inference_steps must be between 4 and 12")
        
        # Prepare image and mask
        background, mask = self._prepare_image_and_mask(
            input_image, target_width, target_height, alignment, overlap_percentage
        )
        
        # Create ControlNet input
        cnet_image = background.copy()
        cnet_image.paste(0, (0, 0), mask)
        
        # Encode prompt
        (
            prompt_embeds,
            negative_prompt_embeds, 
            pooled_prompt_embeds,
            negative_pooled_prompt_embeds,
        ) = self.pipe.encode_prompt(prompt, self.device, True)
        
        # Generate image
        result = None
        for image in self.pipe(
            prompt_embeds=prompt_embeds,
            negative_prompt_embeds=negative_prompt_embeds,
            pooled_prompt_embeds=pooled_prompt_embeds,
            negative_pooled_prompt_embeds=negative_pooled_prompt_embeds,
            image=cnet_image,
            num_inference_steps=num_inference_steps
        ):
            result = image
        
        return result
