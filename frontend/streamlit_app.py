"""
Streamlit frontend for Persona Image Generation.

Upload a face image and provide a prompt to generate a persona image.
"""

import streamlit as st
import requests
import time
import os
from PIL import Image
import io

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://backend:8000/api/v1")
POLL_INTERVAL = 2  # seconds

# Page config
st.set_page_config(
    page_title="Persona Image Generator",
    page_icon="🎭",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        text-align: center;
        color: #666;
        margin-bottom: 2rem;
    }
    .status-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .status-pending {
        background-color: #fff3cd;
        border: 1px solid #ffc107;
    }
    .status-running {
        background-color: #cfe2ff;
        border: 1px solid #0d6efd;
    }
    .status-completed {
        background-color: #d1e7dd;
        border: 1px solid #198754;
    }
    .status-failed {
        background-color: #f8d7da;
        border: 1px solid #dc3545;
    }
</style>
""", unsafe_allow_html=True)


def check_api_health():
    """Check if the API is accessible."""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except:
        return False


def upload_and_generate(image_file, prompt, settings):
    """Upload image and trigger generation."""
    try:
        # Prepare files and data
        files = {
            'image': (image_file.name, image_file.getvalue(), image_file.type)
        }

        data = {
            'prompt': prompt,
            'negative_prompt': settings.get('negative_prompt', ''),
            'style': settings.get('style'),
            'num_inference_steps': settings.get('num_inference_steps', 4),
            'guidance_scale': settings.get('guidance_scale', 0.0),
            'width': settings.get('width', 512),
            'height': settings.get('height', 512)
        }

        # Send request
        response = requests.post(
            f"{API_BASE_URL}/generate",
            files=files,
            data=data,
            timeout=30
        )

        if response.status_code == 200:
            return True, response.json()
        else:
            return False, {"error": response.text}

    except Exception as e:
        return False, {"error": str(e)}


def check_status(task_id):
    """Check generation status."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/status/{task_id}",
            timeout=10
        )

        if response.status_code == 200:
            return True, response.json()
        else:
            return False, {"error": response.text}

    except Exception as e:
        return False, {"error": str(e)}


def download_result(task_id):
    """Download generated image."""
    try:
        response = requests.get(
            f"{API_BASE_URL}/result/{task_id}",
            timeout=30
        )

        if response.status_code == 200:
            return True, response.content
        else:
            return False, None

    except Exception as e:
        st.error(f"Error downloading result: {str(e)}")
        return False, None


def main():
    """Main application."""

    # Header
    st.markdown('<div class="main-header">🎭 Persona Image Generator</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-header">Create AI-generated images with your face</div>',
        unsafe_allow_html=True
    )

    # Check API health
    if not check_api_health():
        st.error("⚠️ Cannot connect to backend API. Please ensure the service is running.")
        st.stop()

    # Sidebar - Settings
    with st.sidebar:
        st.header("⚙️ Settings")

        style = st.selectbox(
            "Style Preset",
            ["None", "Portrait", "Artistic", "Realistic", "Professional"],
            help="Apply a style preset to your generation"
        )

        st.subheader("Advanced Settings")

        num_steps = st.slider(
            "Inference Steps",
            min_value=1,
            max_value=20,
            value=4,
            help="More steps = better quality but slower (SD-Turbo works best with 1-4 steps)"
        )

        guidance_scale = st.slider(
            "Guidance Scale",
            min_value=0.0,
            max_value=10.0,
            value=0.0,
            step=0.5,
            help="How closely to follow the prompt (SD-Turbo works best at 0.0)"
        )

        width = st.select_slider(
            "Width",
            options=[256, 384, 512, 640, 768, 1024],
            value=512
        )

        height = st.select_slider(
            "Height",
            options=[256, 384, 512, 640, 768, 1024],
            value=512
        )

        negative_prompt = st.text_area(
            "Negative Prompt (Optional)",
            placeholder="Things to avoid in the generation...",
            help="Describe what you don't want in the image"
        )

    # Main content
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📤 Upload Your Image")

        uploaded_file = st.file_uploader(
            "Choose an image with a clear face",
            type=['jpg', 'jpeg', 'png', 'webp'],
            help="Upload a photo with a clear, frontal view of your face"
        )

        if uploaded_file:
            image = Image.open(uploaded_file)
            st.image(image, caption="Uploaded Image", use_column_width=True)

            # Display image info
            st.info(f"📊 Size: {image.size[0]}x{image.size[1]} | Format: {image.format}")

    with col2:
        st.subheader("✍️ Describe Your Vision")

        prompt = st.text_area(
            "Prompt",
            placeholder="e.g., 'A professional headshot in a modern office'",
            height=100,
            help="Describe the scene/style you want to generate"
        )

        # Example prompts
        with st.expander("💡 Example Prompts"):
            st.markdown("""
            - `A professional headshot in a modern office, business attire`
            - `Portrait in a magical forest, fantasy style, ethereal lighting`
            - `Astronaut in space station, sci-fi, cinematic lighting`
            - `Renaissance painting style, classical art, museum quality`
            - `Cyberpunk street scene, neon lights, futuristic`
            """)

        # Generate button
        generate_button = st.button(
            "🚀 Generate Image",
            type="primary",
            use_container_width=True,
            disabled=not (uploaded_file and prompt)
        )

    # Generation logic
    if generate_button:
        if not uploaded_file:
            st.error("Please upload an image first!")
        elif not prompt or len(prompt.strip()) < 3:
            st.error("Please provide a valid prompt (at least 3 characters)!")
        else:
            # Prepare settings
            settings = {
                'style': style if style != "None" else None,
                'negative_prompt': negative_prompt,
                'num_inference_steps': num_steps,
                'guidance_scale': guidance_scale,
                'width': width,
                'height': height
            }

            # Upload and generate
            with st.spinner("🚀 Starting generation..."):
                success, result = upload_and_generate(uploaded_file, prompt, settings)

            if not success:
                st.error(f"❌ Failed to start generation: {result.get('error', 'Unknown error')}")
            else:
                task_id = result.get('task_id')
                st.success(f"✅ Generation started! Task ID: `{task_id}`")

                # Store task ID in session state
                st.session_state.current_task_id = task_id
                st.session_state.generation_started = True

    # Status monitoring
    if 'generation_started' in st.session_state and st.session_state.generation_started:
        task_id = st.session_state.current_task_id

        st.divider()
        st.subheader("📊 Generation Progress")

        # Status container
        status_container = st.empty()
        progress_bar = st.progress(0)
        result_container = st.empty()

        # Poll for status
        max_polls = 300  # 10 minutes max
        poll_count = 0

        while poll_count < max_polls:
            success, status_data = check_status(task_id)

            if not success:
                status_container.error(f"❌ Error checking status: {status_data.get('error')}")
                break

            status = status_data.get('status')
            current_task = status_data.get('current_task')
            progress = status_data.get('progress', 0)

            # Update progress bar
            progress_bar.progress(progress / 100 if progress else 0)

            # Update status display
            if status == 'pending':
                status_container.markdown(
                    '<div class="status-box status-pending">⏳ Status: Pending</div>',
                    unsafe_allow_html=True
                )
            elif status == 'running':
                task_name = current_task or "Processing"
                status_container.markdown(
                    f'<div class="status-box status-running">⚙️ Status: Running - {task_name}</div>',
                    unsafe_allow_html=True
                )
            elif status == 'completed':
                status_container.markdown(
                    '<div class="status-box status-completed">✅ Status: Completed!</div>',
                    unsafe_allow_html=True
                )

                # Download and display result
                with st.spinner("Downloading result..."):
                    success, image_data = download_result(task_id)

                if success:
                    result_image = Image.open(io.BytesIO(image_data))

                    with result_container:
                        st.success("🎉 Your persona image is ready!")

                        # Display result
                        col1, col2, col3 = st.columns([1, 2, 1])
                        with col2:
                            st.image(result_image, caption="Generated Image", use_column_width=True)

                        # Download button
                        st.download_button(
                            label="💾 Download Image",
                            data=image_data,
                            file_name=f"persona_{task_id}.png",
                            mime="image/png",
                            use_container_width=True
                        )

                        # Reset button
                        if st.button("🔄 Generate Another", use_container_width=True):
                            st.session_state.generation_started = False
                            st.rerun()

                break

            elif status == 'failed':
                error_msg = status_data.get('error', 'Unknown error')
                status_container.markdown(
                    f'<div class="status-box status-failed">❌ Status: Failed - {error_msg}</div>',
                    unsafe_allow_html=True
                )

                if st.button("🔄 Try Again"):
                    st.session_state.generation_started = False
                    st.rerun()

                break

            # Wait before next poll
            time.sleep(POLL_INTERVAL)
            poll_count += 1

        if poll_count >= max_polls:
            st.error("⏱️ Generation timeout. Please check the task status later.")

    # Footer
    st.divider()
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.9rem;'>
        <p>Powered by Stable Diffusion Turbo & InsightFace</p>
        <p>Built with Streamlit, FastAPI, and Apache Airflow</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()