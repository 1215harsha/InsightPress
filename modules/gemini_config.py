import os


def gemini_model():
    return os.getenv('GEMINI_MODEL') or 'gemini-3.5-flash-lite'
