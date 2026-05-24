import os
import json
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("data_loader")

# Get absolute path to the data directory relative to this file
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

def get_data_path(filename: str) -> str:
    """Helper to get absolute path for data files."""
    return os.path.join(DATA_DIR, filename)

def load_json_file(filename: str) -> dict:
    """Safely loads a JSON file, returning an empty dict on error."""
    path = get_data_path(filename)
    if not os.path.exists(path):
        logger.error(f"File not found: {path}")
        raise FileNotFoundError(f"Databasfilen {filename} kunde inte hittas.")
        
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            logger.info(f"Successfully loaded {filename}")
            return data
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON format in {filename}: {str(e)}")
        raise ValueError(f"Databasfilen {filename} innehåller ogiltig JSON. Detaljer: {str(e)}")
    except Exception as e:
        logger.error(f"Error loading {filename}: {str(e)}")
        raise RuntimeError(f"Ett oväntat fel uppstod vid inläsning av {filename}: {str(e)}")

def load_questions() -> dict:
    """Loads political questions database."""
    try:
        return load_json_file("questions.json")
    except Exception as e:
        logger.critical(f"Failed to load questions database: {e}")
        # Fallback empty structure matching questions schema
        return {"topics": {}}

def load_manifestos() -> dict:
    """Loads party manifestos database."""
    try:
        return load_json_file("manifestos.json")
    except Exception as e:
        logger.critical(f"Failed to load manifestos database: {e}")
        # Fallback empty structure matching manifestos schema
        return {"parties": {}}
