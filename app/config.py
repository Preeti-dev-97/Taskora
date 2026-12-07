
import os
from dotenv import load_dotenv

# Load environment variables from the project's .env file.
load_dotenv()

# Read the session secret from the environment.
SECRET_KEY = os.getenv("TASKORA_SECRET_KEY")

# Stop application startup if the secret is missing.
if not SECRET_KEY:
    raise ValueError("TASKORA_SECRET_KEY is missing from the .env file.")
