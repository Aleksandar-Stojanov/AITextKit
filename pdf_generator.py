import os
from weasyprint import HTML
import tempfile
from pathlib import Path
import re
import requests
from config_loader import get_prompt, get_model_config


def validate_image_urls(custom_instructions: str):
    """
        Extract and validate image URLs from custom instructions.
        Tests each URL with HEAD request to verify accessibility.

        Args:
            custom_instructions (str): User's styling instructions text

        Returns:
            list: Valid, accessible image URLs
        """
    if not custom_instructions:
        return []

    image_urls = re.findall(r'https?://[^\s]+', custom_instructions)
    validated_images = []

    if image_urls:
        print(f"\nFound {len(image_urls)} image URL(s) in instructions:")
        for url in image_urls:
            print(f"  Testing: {url}")
            try:
                response = requests.head(url, timeout=5, allow_redirects=True, headers={
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
                })
                if response.status_code == 200:
                    print(f"Valid: {url}")
                    validated_images.append(url)
                else:
                    print(f"Failed (status {response.status_code}): {url}")
            except Exception as e:
                print(f"Failed ({e}): {url}")

    return validated_images


def build_image_instructions(validated_images):
    """
    Build Gemini prompt instructions for embedding images.

    Args:
        validated_images (list): List of valid image URLs

    Returns:
        str: Formatted instructions for Gemini API
    """
    if not validated_images:
        return ""

    image_tag_template = get_prompt('pdf_generation', 'image_tag_template')
    instructions = "- You MUST include these EXACT image URLs in the HTML:\n"
    for url in validated_images:
        instructions += image_tag_template.format(url=url) + "\n"
    return instructions


def generate_html_with_gemini(text: str, custom_instructions: str, validated_images, gemini_client):
    """
    Generate styled HTML document using Gemini API.

    Args:
        text (str): Content text to format
        custom_instructions (str): User's styling preferences
        validated_images (list): Valid image URLs to embed
        gemini_client: Initialized Gemini client

    Returns:
        str: Complete HTML document with inline CSS

    Raises:
        RuntimeError: If Gemini API call fails
    """
    base_prompt_template = get_prompt('pdf_generation', 'base_prompt')
    default_styling = get_prompt('pdf_generation', 'default_styling')

    image_instructions = build_image_instructions(validated_images)
    styling = custom_instructions if custom_instructions else default_styling

    prompt = base_prompt_template.format(
        custom_instructions=styling,
        image_instructions=image_instructions,
        text=text
    )

    try:
        model_name = get_model_config('gemini_model')
        response = gemini_client.models.generate_content(
            model=model_name,
            contents=prompt
        )

        html = response.text.strip()

        if "```html" in html:
            html = html.split("```html")[1].split("```")[0].strip()
        elif "```" in html:
            html = html.replace("```", "").strip()

        print(f"\nGenerated HTML ({len(html)} characters)")
        return html

    except Exception as e:
        print(f"Gemini error: {e}")
        raise RuntimeError(f"HTML generation failed: {e}")


def ensure_images_in_html(html: str, validated_images):
    """
    Verify all images are present in HTML and add missing ones.

    Args:
        html (str): Generated HTML document
        validated_images (list): Expected image URLs

    Returns:
        str: HTML with all images guaranteed to be present
    """
    if not validated_images:
        return html

    images_found = html.count("<img")
    print(f"Images in HTML: {images_found}/{len(validated_images)}")

    if images_found < len(validated_images):
        print("WARNING: Some images missing from HTML! Adding them manually...")
        image_tag_template = get_prompt('pdf_generation', 'image_tag_template')

        for url in validated_images:
            if url not in html:
                img_tag = image_tag_template.format(url=url)
                html = html.replace("<body>", f"<body>\n{img_tag}\n")
                print(f"Added missing image: {url}")

    return html


def url_fetcher(url):
    """
        Custom URL fetcher for WeasyPrint to download images.

        Args:
            url (str): Image URL to fetch

        Returns:
            dict: Image binary data and MIME type, or None if fetch fails

        Note:
            Used internally by WeasyPrint during PDF generation
        """
    if url.startswith('http://') or url.startswith('https://'):
        print(f"Fetching: {url}")
        try:
            response = requests.get(url, timeout=10, headers={
                'User-Agent': 'Mozilla/5.0',
                'Accept': 'image/*'
            })
            if response.status_code == 200:
                print(f"Downloaded: {url}")
                return {
                    'string': response.content,
                    'mime_type': response.headers.get('content-type', 'image/png')
                }
            else:
                print(f"Status {response.status_code}")
        except Exception as e:
            print(f"Error: {e}")
    return None


def generate_pdf_from_text(text: str, gemini_client=None, custom_instructions: str = ""):
    """
        Generate a PDF document from text with custom styling.

        Args:
            text (str): Content to convert to PDF
            gemini_client: Initialized Gemini client for HTML generation
            custom_instructions (str): Styling instructions and image URLs

        Returns:
            Path: Path to generated PDF file in temp directory

        Raises:
            RuntimeError: If Gemini client not provided or PDF conversion fails

        Note:
            Saves debug HTML file alongside PDF for troubleshooting
        """
    if gemini_client is None:
        raise RuntimeError("Gemini client not provided")

    print(f"=== PDF Generation ===")

    validated_images = validate_image_urls(custom_instructions)

    html = generate_html_with_gemini(text, custom_instructions, validated_images, gemini_client)

    html = ensure_images_in_html(html, validated_images)

    pdf_path = Path(tempfile.gettempdir()) / f"doc_{os.urandom(6).hex()}.pdf"

    try:
        print("\nConverting HTML to PDF...")

        debug_html = pdf_path.with_suffix('.html')
        debug_html.write_text(html, encoding='utf-8')
        print(f"Debug HTML saved to: {debug_html}")

        HTML(string=html, url_fetcher=url_fetcher).write_pdf(pdf_path)
        print(f"PDF created: {pdf_path}")
        return pdf_path

    except Exception as e:
        debug_path = pdf_path.with_suffix('.html')
        debug_path.write_text(html, encoding='utf-8')
        print(f"PDF conversion failed: {e}")
        print(f"Debug HTML saved to: {debug_path}")
        raise RuntimeError(f"PDF generation failed: {e}")