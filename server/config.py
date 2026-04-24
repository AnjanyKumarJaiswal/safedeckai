import os
from dotenv import load_dotenv

env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(env_path)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
HOST = os.getenv("SERVER_HOST", "0.0.0.0")
PORT = int(os.getenv("SERVER_PORT", "5000"))
DEBUG = os.getenv("FLASK_DEBUG", "true").lower() == "true"
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")

DATASET_DIR = os.path.join(BASE_DIR, "data", "safedeckai_dataset")
SORDI_IMAGES_DIR = os.path.join(DATASET_DIR, "images")
SORDI_IMAGES2_DIR = os.path.join(DATASET_DIR, "images2", "images")
SORDI_LABELS_DIR = os.path.join(DATASET_DIR, "labels", "json")
SORDI_LABELS2_DIR = os.path.join(DATASET_DIR, "images2", "labels", "json")
SORDI_CLASSES_FILE = os.path.join(DATASET_DIR, "images2", "objectclasses.json")

SOP_DIR = os.path.join(BASE_DIR, "data", "sops")
CHROMA_DIR = os.path.join(BASE_DIR, "data", "chromadb")
