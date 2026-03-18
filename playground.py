#!/usr/bin/env python3
"""
LLM API Playground - Test single classification requests from the command line.

Usage:
    pg food "a food project description"
    pg health "a health project description"
    pg categories "a general project description"
"""

import os
import sys
import asyncio
import httpx
from pathlib import Path
from loguru import logger
from dotenv import load_dotenv

# Add the module to the Python path
sys.path.append(str(Path(__file__).parent))

# Load environment variables from .env file
load_dotenv()

# Configuration
API_KEY = os.getenv("API_KEY", "")
API_URL = os.getenv("API_URL", "")
LLM_NAME = os.getenv("LLM_NAME", "deepseek-chat")
TEMPERATURE = float(os.getenv("TEMPERATURE", "0.1"))

# Prompt file mapping
PROMPT_MAP = {
    "food": "config_data/prompts/prompt_food.md",
    "health": "config_data/prompts/prompt_health.md",
    "water": "config_data/prompts/prompt_water.md",
    "eco": "config_data/prompts/prompt_ecosystem.md",
    "hum": "config_data/prompts/prompt_human_habitat.md",
    "inf": "config_data/prompts/prompt_infrastructure.md",
    "other": "config_data/prompts/prompt_other.md",
    "gen": "config_data/prompts/prompt_general.md",
    "cat": "config_data/prompts/prompt_ndgain_categories.md",
}


def load_prompt(category: str) -> str:
    """Load the prompt file for the specified category."""
    if category not in PROMPT_MAP:
        logger.error(f"Unknown category: {category}")
        logger.info(f"Available categories: {', '.join(PROMPT_MAP.keys())}")
        sys.exit(1)

    prompt_file = Path(PROMPT_MAP[category])
    if not prompt_file.exists():
        logger.error(f"Prompt file not found: {prompt_file}")
        sys.exit(1)

    with open(prompt_file, 'r') as f:
        return f.read()


async def call_llm_api(system_prompt: str, user_text: str) -> str:
    """
    Send a single API request to the LLM.

    Args:
        system_prompt: The system prompt (loaded from the category prompt file)
        user_text: The project description to classify

    Returns:
        The LLM's response text
    """
    user_content = (
        f"\n ## PROJECT TO CLASSIFY"
        f"\n INPUT:"
        f"\n{user_text}"
        f"\n OUTPUT:"
    )

    json_payload = {
        "model": LLM_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content}
        ],
        "max_tokens": 1000,
        "temperature": TEMPERATURE,
    }

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    timeout_config = httpx.Timeout(30.0, read=60.0)

    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                API_URL,
                json=json_payload,
                headers=headers,
                timeout=timeout_config
            )
            response.raise_for_status()
            return response.json()['choices'][0]['message']['content']

    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error calling API: {e}")
        sys.exit(1)


async def main_async(category: str, description: str):
    """Main async function to process the request."""
    # Load the prompt
    logger.info(f"Loading prompt for category: {category}")
    system_prompt = load_prompt(category)

    # Call the API
    logger.info(f"Sending request to {LLM_NAME}...")
    logger.info(f"Input text: {description[:100]}..." if len(description) > 100 else f"Input text: {description}")

    response = await call_llm_api(system_prompt, description)

    # Print the response
    logger.info("Response received:")
    print("\n" + "="*80)
    print(response)
    print("="*80 + "\n")


def main():
    """Main entry point."""
    # Check environment variables
    if not API_KEY:
        logger.error("API_KEY environment variable not set.")
        logger.info("Please set it with: export API_KEY=your_api_key")
        sys.exit(1)

    if not API_URL:
        logger.error("API_URL environment variable not set.")
        logger.info("Please set it with: export API_URL=https://api.example.com/v1/chat/completions")
        sys.exit(1)

    # Parse command line arguments
    if len(sys.argv) < 3:
        print(__doc__)
        print(f"\nAvailable categories: {', '.join(PROMPT_MAP.keys())}")
        sys.exit(1)

    category = sys.argv[1]
    description = sys.argv[2]

    # Run the async main function
    asyncio.run(main_async(category, description))


if __name__ == "__main__":
    main()