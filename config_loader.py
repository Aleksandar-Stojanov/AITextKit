import json
from pathlib import Path

_config = None


def load_config(config_path='config.json'):
    """
        Load configuration from JSON file.
        Caches config in memory after first load for performance.

        Args:
            config_path (str): Path to configuration file

        Returns:
            dict: Configuration dictionary with prompts, models, and API settings

        Raises:
            FileNotFoundError: If config file doesn't exist
        """
    global _config
    if _config is None:
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_file, 'r') as f:
            _config = json.load(f)
        print(f"Config loaded from {config_path}")
    return _config


def get_prompt(category, key):
    """
    Retrieve a specific prompt template from config.

    Args:
        category (str): Prompt category (e.g., 'formality', 'pdf_generation')
        key (str): Specific prompt key (e.g., 'formalize', 'base_prompt')

    Returns:
        str: Prompt template string
    """
    config = load_config()
    return config['prompts'][category][key]


def get_model_config(key):
    """
    Get model configuration value.

    Args:
        key (str): Config key (e.g., 'gemini_model', 'formality_model_path')

    Returns:
        str: Configuration value
    """
    config = load_config()
    return config['models'][key]


def get_api_config(key):
    """
    Get API configuration value.

    Args:
        key (str): Config key (e.g., 'max_transformation_attempts')

    Returns:
        int/str: Configuration value
    """
    config = load_config()
    return config['api'][key]