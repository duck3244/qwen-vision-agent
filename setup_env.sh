#!/bin/bash
set -e

VENV_DIR=".venv"

if [ ! -d "$VENV_DIR" ]; then
    echo ">>> Creating virtual environment..."
    python3 -m venv "$VENV_DIR"
fi

echo ">>> Activating virtual environment..."
source "$VENV_DIR/bin/activate"

echo ">>> Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo ">>> Creating directories..."
mkdir -p model_cache outputs prompts tests

echo ">>> Setup complete!"
echo ">>> Activate with: source $VENV_DIR/bin/activate"
