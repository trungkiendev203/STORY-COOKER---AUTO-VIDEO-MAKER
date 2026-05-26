"""
STORY COOKER - Shared Utilities
Helper functions used across modules
"""
import os
import shutil
import logging
from pathlib import Path
from typing import Optional
from config import TEMP_DIR, LOG_LEVEL

# ============================================================================
# LOGGING SETUP
# ============================================================================

def setup_logging(name: str = "STORY_COOKER") -> logging.Logger:
    """
    Configure logging for the application
    
    Args:
        name: Logger name
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(LOG_LEVEL)
    
    # Console handler
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setLevel(LOG_LEVEL)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    
    return logger

# Initialize logger
logger = setup_logging()

# ============================================================================
# FILE OPERATIONS
# ============================================================================

def ensure_dir(path: Path) -> Path:
    """
    Ensure directory exists, create if not
    
    Args:
        path: Directory path
        
    Returns:
        Path object
    """
    path.mkdir(parents=True, exist_ok=True)
    return path

def cleanup_temp_files(keep_recent: int = 0) -> int:
    """
    Clean up temporary files
    
    Args:
        keep_recent: Number of recent files to keep (0 = delete all)
        
    Returns:
        Number of files deleted
    """
    if not TEMP_DIR.exists():
        return 0
    
    files = list(TEMP_DIR.glob("*"))
    
    if keep_recent > 0:
        # Sort by modification time, keep most recent
        files.sort(key=lambda f: f.stat().st_mtime, reverse=True)
        files_to_delete = files[keep_recent:]
    else:
        files_to_delete = files
    
    deleted = 0
    for file in files_to_delete:
        try:
            if file.is_file():
                file.unlink()
                deleted += 1
            elif file.is_dir():
                shutil.rmtree(file)
                deleted += 1
        except Exception as e:
            logger.warning(f"Failed to delete {file}: {e}")
    
    logger.info(f"Cleaned up {deleted} temporary files")
    return deleted

def get_unique_filename(directory: Path, base_name: str, extension: str) -> Path:
    """
    Generate unique filename by adding counter if file exists
    
    Args:
        directory: Target directory
        base_name: Base filename (without extension)
        extension: File extension (with or without dot)
        
    Returns:
        Unique file path
    """
    if not extension.startswith('.'):
        extension = '.' + extension
    
    counter = 1
    file_path = directory / f"{base_name}{extension}"
    
    while file_path.exists():
        file_path = directory / f"{base_name}_{counter}{extension}"
        counter += 1
    
    return file_path

# ============================================================================
# TEXT PROCESSING
# ============================================================================

def count_words(text: str) -> int:
    """
    Count words in text (Vietnamese-aware)
    
    Args:
        text: Input text
        
    Returns:
        Word count
    """
    # Simple word count by splitting on whitespace
    return len(text.split())

def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to max length with suffix
    
    Args:
        text: Input text
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

# ============================================================================
# VALIDATION
# ============================================================================

def validate_file_exists(file_path: Path, file_type: str = "File") -> bool:
    """
    Validate that a file exists
    
    Args:
        file_path: Path to file
        file_type: Type description for error message
        
    Returns:
        True if exists, False otherwise
        
    Raises:
        FileNotFoundError: If file doesn't exist
    """
    if not file_path.exists():
        raise FileNotFoundError(f"{file_type} not found: {file_path}")
    return True

def validate_api_key(api_key: Optional[str]) -> bool:
    """
    Validate API key is present
    
    Args:
        api_key: API key string
        
    Returns:
        True if valid, False otherwise
    """
    if not api_key or api_key.strip() == "":
        logger.error("API key is missing or empty")
        return False
    return True

# ============================================================================
# FORMATTING
# ============================================================================

def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to human-readable string
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted string (e.g., "1m 30s", "45s")
    """
    minutes = int(seconds // 60)
    secs = int(seconds % 60)
    
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"

def format_file_size(bytes_size: int) -> str:
    """
    Format bytes to human-readable size
    
    Args:
        bytes_size: Size in bytes
        
    Returns:
        Formatted string (e.g., "1.5 MB", "500 KB")
    """
    for unit in ['B', 'KB', 'MB', 'GB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.1f} TB"
