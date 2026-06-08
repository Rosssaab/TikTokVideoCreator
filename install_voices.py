#!/usr/bin/env python3
"""
Azure TTS Setup Helper for Desktop Video App
"""

import subprocess
import webbrowser
import sys
import os

def setup_azure_tts():
    """Setup Azure TTS credentials"""
    print("=== Azure TTS Setup ===")
    print("This application uses Azure Cognitive Services for high-quality text-to-speech.")
    print()
    print("To get your Azure TTS API key:")
    print("1. Go to https://portal.azure.com/")
    print("2. Create a new Speech Service resource")
    print("3. Copy the API key and region")
    print("4. Run setup_azure_tts.py to configure your credentials")
    print()
    
    # Open Azure portal
    try:
        webbrowser.open("https://portal.azure.com/")
        print("Azure portal opened in your browser.")
    except Exception as e:
        print(f"Error opening Azure portal: {e}")

def check_azure_credentials():
    """Check if Azure credentials are configured"""
    print("=== Checking Azure TTS Credentials ===")
    try:
        settings_file = "app_settings.json"
        if os.path.exists(settings_file):
            import json
            with open(settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                
            if 'app_settings' in settings and 'azure_tts' in settings['app_settings']:
                azure_settings = settings['app_settings']['azure_tts']
                if azure_settings.get('api_key') and azure_settings.get('region'):
                    print("✅ Azure TTS credentials are configured!")
                    print(f"   Region: {azure_settings.get('region')}")
                    print(f"   API Key: {azure_settings.get('api_key')[:10]}...")
                    return True
                else:
                    print("❌ Azure TTS credentials are incomplete.")
            else:
                print("❌ Azure TTS credentials not found.")
        else:
            print("❌ Settings file not found.")
            
        print()
        print("Please run setup_azure_tts.py to configure your credentials.")
        return False
        
    except Exception as e:
        print(f"Error checking credentials: {e}")
        return False

def main():
    """Main function"""
    print("Azure TTS Setup Helper")
    print("======================")
    print()
    
    # Check current credentials
    has_credentials = check_azure_credentials()
    
    if not has_credentials:
        print()
        setup_azure_tts()
    
    print()
    print("For more information, see the README.md file.")

if __name__ == "__main__":
    main()
