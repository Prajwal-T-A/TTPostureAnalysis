"""
Configuration settings for the AI-powered coaching enhancement.
"""

import os
from typing import Dict, Any

# Ollama Configuration
OLLAMA_CONFIG = {
    "base_url": "http://localhost:11434",
    "model": "qwen3.5:4b",
    "timeout": 30,  # seconds
    "max_tokens": 500,
    "temperature": 0.7
}

# Database Configuration
DATABASE_CONFIG = {
    "path": "coaching_data.db",
    "timeout": 30,  # seconds
    "check_same_thread": False
}

# Flask Configuration
FLASK_CONFIG = {
    "host": "localhost",
    "port": 5001,
    "debug": True
}

# Coaching System Configuration
COACHING_CONFIG = {
    "max_drill_recommendations": 3,
    "session_timeout_minutes": 30,
    "report_cache_hours": 24,
    "max_conversation_history": 10
}

# Model Configuration (for existing posture analysis)
MODEL_CONFIG = {
    "model_path": "best_posture_2.pt",
    "sequence_length": 80,
    "pose_features": 132,  # MediaPipe 33 keypoints * 4 (x,y,z,visibility)
    "imu_features": 10,    # AccelX,Y,Z + GyroX,Y,Z + Pitch,Roll,Yaw,Alt
    "total_features": 142  # 132 + 10
}

def get_config() -> Dict[str, Any]:
    """Get complete configuration dictionary."""
    return {
        "ollama": OLLAMA_CONFIG,
        "database": DATABASE_CONFIG,
        "flask": FLASK_CONFIG,
        "coaching": COACHING_CONFIG,
        "model": MODEL_CONFIG
    }

def validate_config() -> bool:
    """Validate that all required configuration is present."""
    try:
        # Check if database file exists or can be created
        db_path = DATABASE_CONFIG["path"]
        if not os.path.exists(db_path):
            print(f"Warning: Database file {db_path} does not exist")
        
        # Check if model file exists
        model_path = MODEL_CONFIG["model_path"]
        if not os.path.exists(model_path):
            print(f"Warning: Model file {model_path} does not exist")
        
        return True
        
    except Exception as e:
        print(f"Configuration validation error: {e}")
        return False

if __name__ == "__main__":
    config = get_config()
    print("AI Coaching Platform Configuration:")
    print("=" * 40)
    
    for section, settings in config.items():
        print(f"\n{section.upper()}:")
        for key, value in settings.items():
            print(f"  {key}: {value}")
    
    print(f"\nConfiguration valid: {validate_config()}")