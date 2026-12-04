# EZLA Physics Lab — Setup

## Linux (existing EZLA virtual environment)

```bash
cd /path/to/ezla_v5
./stop.sh
.venv/bin/python -m pip install -r requirements.txt
ollama pull minicpm-v
./start.sh
```

If `minicpm-v` is unavailable on the machine, try `ollama pull llama3.2-vision` instead.

## Windows 10/11 (PowerShell)

Open PowerShell in the extracted `ezla_v5` project directory. Keep the existing EZLA data/configuration folders when replacing application files.

```powershell
# Activate the project's existing virtual environment
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
ollama pull minicpm-v
python -m uvicorn main:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765` after the server starts. If the virtual environment does not exist, create it first with `py -m venv .venv`, then activate it. Install Ollama separately from its official Windows installer.

## Model / hardware note

The analyzer intentionally uses a vision-capable Ollama model. `minicpm-v` is the preferred option; `llama3.2-vision` is an alternative and can require considerably more memory. Both may be too large for some 8 GB systems. Close other memory-heavy applications and check `ollama list` before analysis. Model availability and performance depend on local hardware and Ollama support.

## Usage

1. Sign in to EZLA.
2. Select the flask icon (⚗) in the main composer.
3. Upload a clear notebook photo or PDF. For PDFs, the first page is rendered and analyzed.
4. Optionally enter a question and select **Analyze practical**.
5. Verify the extracted observation readings against the original notebook before relying on the result.
6. Switch between **Ezla Dark Theme** and **Lab Record Print Theme** and download the graph as PNG.

The vision model performs visual transcription and interpretation. Python computes regression, R² and means from the extracted numbers. The optional arithmetic formula evaluator is deliberately restricted; unsupported symbolic expressions are not evaluated.
