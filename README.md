# AITextKit

A powerful web application that analyzes text formality levels in a range between -3 (Most Informal) and 3 (Most Formal), detects AI-generated content with fine-tuned model, with 0.99 F1 score on the testing dataset, and generates professionally formatted PDF documents using machine learning models.

## Features

### Formality Detection & Transformation
- Analyzes text formality on a scale from "Very Informal" to "Very Formal"
- Transforms text between formal and informal tones while preserving meaning
- Custom prompt support for fine-tuned transformations
- Maintains sentence structure and length during transformation

### AI Content Detection
- Detects whether text is human-written or AI-generated
- Provides confidence scores with detailed probability breakdowns
- Uses fine-tuned MiniLM model for accurate classification

### PDF Generation
- Converts text to professionally formatted PDF documents
- Supports custom styling instructions
- Embeds images from URLs directly into PDFs
- Uses Gemini AI for intelligent HTML generation

### PDF Upload & Analysis
- Extract text from PDF documents using MinerU API
- Analyze extracted text for formality or AI detection
- Handles OCR for image-based PDFs

## Tech Stack

- **Backend**: FastAPI (Python)
- **ML Models**: 
  - DistilBERT (Formality Classification)
  - MiniLM (AI Detection)
  - Gemini 3 Flash Preview (Text Transformation & PDF Generation)
- **PDF Processing**: 
  - MinerU API (Text Extraction)
  - WeasyPrint (PDF Generation)
- **Frontend**: Vanilla JavaScript, HTML5, CSS3

## Installation

### Prerequisites
- Python 3.8+
- pip

### Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/formality-ai-detector.git
cd formality-ai-detector
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_gemini_api_key_here
MINER_U_TOKEN=your_mineru_token_here
HOST=127.0.0.1
PORT=8000
```



4. **Train the models** (Required - ~30 minutes on free Colab GPU):
   
   **Formality Classifier:**
   - Open [Formal vs informal model - app model.ipynb](https://colab.research.google.com/drive/1Qjca4FV9DpMWOt204g00A84Wu8jUVQLg?usp=sharing) in Google Colab
   - Runtime → Change runtime type → GPU
   - Link to the dataset : [Pavlick Formality Scores dataset](https://huggingface.co/datasets/osyvokon/pavlick-formality-scores)
   - Runtime → Run all
   - Download the generated zip from Google Drive
   - Extract to `./final_model/`
   
   **AI Detector:**
   - Open [Minilm - app model.ipynb](https://colab.research.google.com/drive/1qh4KS1x63-pF3Cb5XBUK75apIOWUykMB?usp=sharing) in Google Colab
   - Runtime → Change runtime type → GPU
   - Link to the dataset : [PAN at CLEF Generative AI Detection 2025 - Subtask 1 - Voight-Kampff Generative AI Detection 2025](https://pan.webis.de/clef25/pan25-web/generated-content-analysis.html)
   - Runtime → Run all
   - Download the generated zip from Google Drive
   - Extract to `./minilm_ai_text_detector/`
   

5. Run the application:
```bash
python run.py
```

6. Open your browser and navigate to:
```
http://127.0.0.1:8000
```

## Project Structure

```
FormalVSInformal/
├── static/
│   ├── index.html              # Main UI
│   ├── app.js                  # Frontend logic
│   └── style.css               # Styling
├── final_model/                # Formality classification model
├── minilm_ai_text_detector/    # AI detection model
├── main.py                     # FastAPI application
├── config_loader.py            # Configuration management
├── model_utils.py              # Model loading and prediction
├── gemini_utils.py             # Gemini API integration
├── mineru_extractor.py         # PDF text extraction
├── pdf_generator.py            # PDF generation
├── run.py                      # Application entry point
├── config.json                 # Prompts and settings
├── .env                        # Environment variables
├── Minilm - app model.ipynb    # Script for Fine-tuning MiniLM for detecting Machine generated text
├── Formal vs informal model - app model.ipynb  # Script for Fine-tuning DistilBERT for Formality Classification
└── requirements.txt        # Python dependencies
```

## Configuration

Edit `config.json` to customize:
- Transformation prompts for formalization/informalization
- PDF generation styling templates
- Model paths
- API parameters (max attempts, cleanup delays)

## Model Training

### Formality Model
The formality classifier was trained on the [Pavlick Formality Scores dataset](https://huggingface.co/datasets/osyvokon/pavlick-formality-scores) using DistilBERT with regression on formality scores.

See `Formal vs informal model - app model.ipynb` for training code.

### AI Detector
The AI detector was trained on human vs AI-generated text using MiniLM-L12 with binary classification.
The dataset used for this purpose is the dataset from [PAN at CLEF Generative AI Detection 2025 - Subtask 1 - Voight-Kampff Generative AI Detection 2025](https://pan.webis.de/clef25/pan25-web/generated-content-analysis.html)

See `Minilm - app model.ipynb` for training code.

## Usage Examples

### Analyze Formality
1. Paste or upload text or pdf file
2. Click "ANALYZE"
3. View formality score and level
4. Optionally add custom transformation instructions
5. Click "MAKE FORMAL" or "MAKE CASUAL"

### Detect AI Content
1. Switch to "AI DETECTION" mode
2. Paste or upload text or pdf file
3. Click "DETECT AI"
4. View AI probability and classification

### Generate PDF
1. Switch to "PDF GENERATOR" mode
2. Paste your text or upload pdf file with text
3. Add custom styling instructions (optional):
   - Color instructions: "Make the title red (#FF0000)"
   - Image embedding: "Add image: https://example.com/image.jpg"
   - Style preferences: "Use modern, minimalist design"
4. Click "GENERATE PDF"
5. Download the formatted PDF

## API Keys

**Gemini API**: Get your API key from [Google AI Studio](https://aistudio.google.com/app/apikey)

**MinerU Token**: Sign up at [MinerU](https://mineru.net) to get your extraction token

## Limitations

- PDF extraction requires MinerU API (rate limited)
- Gemini API has usage quotas
- Large documents may take longer to process
- Image-based PDFs require OCR processing time


## Acknowledgments

- [Pavlick Formality Scores dataset](https://huggingface.co/datasets/osyvokon/pavlick-formality-scores) for formality training data
- [PAN at CLEF Generative AI Detection 2025 - Subtask 1 - Voight-Kampff Generative AI Detection 2025](https://pan.webis.de/clef25/pan25-web/generated-content-analysis.html) for AI detection training data
- Hugging Face Transformers library
- Google Gemini API
- MinerU API for PDF extraction

