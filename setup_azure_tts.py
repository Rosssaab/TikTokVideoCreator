#!/usr/bin/env python3
"""
Azure TTS Setup Script
Helps you configure Azure Cognitive Services for TTS
"""

import json
import os

def setup_azure_tts():
    """Set up Azure TTS credentials"""
    print("=== Azure TTS Setup ===")
    print()
    print("To get your Azure TTS API key:")
    print("1. Go to https://portal.azure.com")
    print("2. Create a Speech service resource")
    print("3. Go to 'Keys and Endpoint' in the left menu")
    print("4. Copy Key 1 and your Region")
    print()
    
    # Get credentials from user
    api_key = input("Enter your Azure Speech API Key: ").strip()
    region = input("Enter your Azure Region (e.g., eastus, westus): ").strip()
    
    if not api_key or not region:
        print("Error: Both API key and region are required!")
        return False
    
    # Load current settings
    settings_file = "app_settings.json"
    if os.path.exists(settings_file):
        with open(settings_file, 'r', encoding='utf-8') as f:
            settings_data = json.load(f)
    else:
        settings_data = {"app_settings": {}}
    
    # Update Azure TTS settings
    if 'azure_tts' not in settings_data['app_settings']:
        settings_data['app_settings']['azure_tts'] = {}
    
    settings_data['app_settings']['azure_tts']['api_key'] = api_key
    settings_data['app_settings']['azure_tts']['region'] = region
    
    # Save settings
    with open(settings_file, 'w', encoding='utf-8') as f:
        json.dump(settings_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n✅ Azure TTS credentials saved to {settings_file}")
    print(f"Region: {region}")
    print("API Key: [hidden for security]")
    print()
    print("You can now use Azure TTS voices in the application!")
    print("The voices will appear as 'Azure Cognitive Services (Premium)' in the voice selection.")
    
    return True

if __name__ == "__main__":
    setup_azure_tts()
