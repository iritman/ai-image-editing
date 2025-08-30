import base64
import mimetypes
import os
import glob
import requests
from datetime import datetime

# OpenRouter API Configuration
API_URL = "https://openrouter.ai/api/v1/chat/completions"
IMAGE_MODEL = "google/gemini-2.5-flash-image-preview:free"
API_KEY = "OPEN_ROUTER_API_KEY"


def save_binary_file(file_name, data):
    """Save binary data to file"""
    with open(file_name, "wb") as f:
        f.write(data)
    print(f"File saved to: {file_name}")


def load_image_as_base64(image_path):
    """Load image file and convert to base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode('utf-8')


def get_mime_type(file_path):
    """Get MIME type of file"""
    mime_type, _ = mimetypes.guess_type(file_path)
    return mime_type or "image/png"


def get_images_from_folder(folder_path):
    """
    Retrieve all supported image files from the specified folder.
    
    This function searches for common image file formats in the given directory
    and returns a list of unique file paths. It handles case-insensitive matching
    and removes any duplicate entries that might occur.
    
    Args:
        folder_path (str): The path to the directory containing image files
        
    Returns:
        list: A list of unique image file paths found in the folder
    """
    image_extensions = ['*.png', '*.jpg', '*.jpeg', '*.gif', '*.bmp', '*.webp']
    images = []
    
    for extension in image_extensions:
        # Use case-insensitive search to avoid duplicates
        found_files = glob.glob(os.path.join(folder_path, extension), recursive=False)
        images.extend(found_files)
    
    # Remove duplicates and return unique files
    return list(set(images))


def generate_image_with_openrouter(image_path, user_prompt):
    """
    Generate a new image using the OpenRouter API based on an input image and text prompt.
    
    This function takes an existing image and a user-provided text prompt, then sends
    them to the OpenRouter API to generate a new image. The input image is converted
    to base64 format and combined with the text prompt in a multimodal request.
    
    Args:
        image_path (str): Path to the input image file
        user_prompt (str): Text prompt describing the desired image generation
        
    Returns:
        bytes or None: Binary data of the generated image if successful, None otherwise
    """
    try:
        # Load and encode image
        base64_image = load_image_as_base64(image_path)
        mime_type = get_mime_type(image_path)
        data_url = f"data:{mime_type};base64,{base64_image}"
        
        # Prepare headers
        headers = {
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
        
        # Prepare payload with image and text
        payload = {
            "model": IMAGE_MODEL,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": user_prompt
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": data_url
                            }
                        }
                    ]
                }
            ],
            "modalities": ["image", "text"]
        }
        
        # Send request to OpenRouter
        response = requests.post(API_URL, headers=headers, json=payload)
        
        if response.status_code == 200:
            result = response.json()
            
            # Extract generated image from response
            if result.get("choices"):
                message = result["choices"][0]["message"]
                if message.get("images"):
                    for image in message["images"]:
                        image_url = image["image_url"]["url"]
                        # Extract base64 data from data URL
                        if image_url.startswith("data:image/"):
                            base64_data = image_url.split(",")[1]
                            return base64.b64decode(base64_data)
            
            return None
        else:
            print(f"API Error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Error in generate_image_with_openrouter: {str(e)}")
        return None


def main():
    """
    Main application entry point for the OpenRouter Image Generator.
    
    This function orchestrates the entire image generation workflow:
    1. Discovers all image files in the input directory
    2. Prompts the user for a generation prompt
    3. Processes each image through the OpenRouter API
    4. Saves generated images to the output directory with timestamps
    
    The function handles error cases gracefully and provides detailed progress
    feedback to the user throughout the process.
    """
    print("=" * 50)
    print("OpenRouter Image Generator")
    print("=" * 50)
    
    # Define paths
    images_folder = r"g:\Python-Projects\gemini-image-preview\images"
    output_folder = r"g:\Python-Projects\gemini-image-preview\output"
    
    # Create output folder if it doesn't exist
    os.makedirs(output_folder, exist_ok=True)
    
    # Get all images from images folder
    image_files = get_images_from_folder(images_folder)
    
    if not image_files:
        print(f"No images found in {images_folder}")
        return
    
    print(f"Found {len(image_files)} image(s) in {images_folder}:")
    for i, img in enumerate(image_files, 1):
        print(f"{i}. {os.path.basename(img)}")
    
    # Get user prompt
    print("\n" + "=" * 50)
    user_prompt = input("Enter your prompt for image generation: ").strip()
    
    if not user_prompt:
        print("No prompt provided. Exiting...")
        return
    
    print(f"\nProcessing {len(image_files)} image(s) with prompt: '{user_prompt}'")
    print("=" * 50)
    
    # Process each image
    for i, image_path in enumerate(image_files, 1):
        try:
            print(f"\nProcessing image {i}/{len(image_files)}: {os.path.basename(image_path)}")
            
            # Generate new image using OpenRouter
            generated_data = generate_image_with_openrouter(image_path, user_prompt)
            
            if generated_data:
                # Create output filename with timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                base_name = os.path.splitext(os.path.basename(image_path))[0]
                output_filename = f"{base_name}_openrouter_{timestamp}.png"
                output_path = os.path.join(output_folder, output_filename)
                
                # Save generated image
                save_binary_file(output_path, generated_data)
                print(f"✓ Successfully generated: {output_filename}")
            else:
                print(f"✗ Failed to generate image for: {os.path.basename(image_path)}")
                
        except Exception as e:
            print(f"✗ Error processing {os.path.basename(image_path)}: {str(e)}")
    
    print("\n" + "=" * 50)
    print("Processing completed!")
    print(f"Check the output folder: {output_folder}")
    print("=" * 50)


if __name__ == "__main__":
    main()