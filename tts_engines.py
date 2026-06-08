"""
Azure TTS Engine Support for Desktop Video App
Provides Azure Cognitive Services TTS with high quality neural voices
"""

import os
import tempfile
import threading
import time
from typing import Optional, Dict, List

class TTSEngine:
    """Base class for TTS engines"""
    
    def __init__(self):
        self.name = "Base TTS"
        self.available_voices = []
        self.is_free = True  # Default to free
        
    def get_available_voices(self) -> List[Dict]:
        """Get list of available voices"""
        return self.available_voices
        
    def generate_speech(self, text: str, voice_id: str, output_path: str, 
                       rate: float = 1.0, volume: float = 1.0, pitch: float = 0.0, target_duration: float = None) -> bool:
        """Generate speech and save to file"""
        raise NotImplementedError
        
    def is_available(self) -> bool:
        """Check if this TTS engine is available"""
        return True

class AzureTTSEngine(TTSEngine):
    """Azure Cognitive Services TTS Engine - High quality, requires API key"""
    
    def __init__(self):
        super().__init__()
        self.name = "Azure Cognitive Services (Premium)"
        self.is_free = False
        self.api_key = None
        self.region = None
        self.available_voices = [
            {"id": "en-US-AriaNeural", "name": "Aria (Female)", "gender": "Female", "is_free": False},
            {"id": "en-US-DavisNeural", "name": "Davis (Male)", "gender": "Male", "is_free": False},
            {"id": "en-US-JennyNeural", "name": "Jenny (Female)", "gender": "Female", "is_free": False},
            {"id": "en-US-GuyNeural", "name": "Guy (Male)", "gender": "Male", "is_free": False},
            {"id": "en-US-SaraNeural", "name": "Sara (Female)", "gender": "Female", "is_free": False},
            {"id": "en-US-TonyNeural", "name": "Tony (Male)", "gender": "Male", "is_free": False},
            {"id": "en-US-JasonNeural", "name": "Jason (Male)", "gender": "Male", "is_free": False},
            {"id": "en-US-NancyNeural", "name": "Nancy (Female)", "gender": "Female", "is_free": False},
            {"id": "en-US-BrownNeural", "name": "Brown (Male)", "gender": "Male", "is_free": False},
            {"id": "en-US-AmberNeural", "name": "Amber (Female)", "gender": "Female", "is_free": False},
            {"id": "en-GB-RyanNeural", "name": "Ryan (British Male)", "gender": "Male", "is_free": False},
            {"id": "en-GB-SoniaNeural", "name": "Sonia (British Female)", "gender": "Female", "is_free": False},
            {"id": "en-GB-LibbyNeural", "name": "Libby (British Female)", "gender": "Female", "is_free": False},
            {"id": "en-GB-EthanNeural", "name": "Ethan (British Male)", "gender": "Male", "is_free": False},
            {"id": "en-AU-NatashaNeural", "name": "Natasha (Australian Female)", "gender": "Female", "is_free": False},
            {"id": "en-AU-WilliamNeural", "name": "William (Australian Male)", "gender": "Male", "is_free": False},
            {"id": "en-AU-DuncanNeural", "name": "Duncan (Australian Male)", "gender": "Male", "is_free": False},
            {"id": "en-AU-ElsieNeural", "name": "Elsie (Australian Female)", "gender": "Female", "is_free": False},
        ]
        
    def is_available(self) -> bool:
        try:
            import azure.cognitiveservices.speech as speechsdk
            speechsdk.SpeechConfig(subscription="unused", region="eastus")
            return True
        except Exception:
            return False
            
    def set_credentials(self, api_key: str, region: str):
        """Set Azure TTS credentials"""
        self.api_key = api_key
        self.region = region
        
    def generate_speech(self, text: str, voice_id: str, output_path: str,
                       rate: float = 1.0, volume: float = 1.0, pitch: float = 0.0, target_duration: float = None) -> bool:
        try:
            import azure.cognitiveservices.speech as speechsdk
            
            if not self.api_key or not self.region:
                print("DEBUG: Azure TTS - No API credentials set")
                return False
                
            print(f"DEBUG: Azure TTS - Using voice: {voice_id}")
            print(f"DEBUG: Azure TTS - Text length: {len(text)} characters")
            print(f"DEBUG: Azure TTS - Text preview: {text[:100]}{'...' if len(text) > 100 else ''}")
            
            # Configure speech config
            speech_config = speechsdk.SpeechConfig(subscription=self.api_key, region=self.region)
            speech_config.speech_synthesis_voice_name = voice_id
            
            # Configure audio output
            audio_config = speechsdk.audio.AudioOutputConfig(filename=output_path)
            
            # Create speech synthesizer
            speech_synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
            
            # Apply user's rate setting first, then adjust for target duration if needed
            user_rate = rate
            final_rate = user_rate
            
            # Store baseline duration for duration control
            baseline_duration = None
            
            # If target_duration is specified and valid, we need to adjust the rate to meet the target
            if target_duration and target_duration > 0.1:  # Minimum 0.1 seconds to avoid division by zero
                # First, generate a test audio to get baseline duration
                # Use a unique temporary file to avoid conflicts
                import tempfile
                test_fd, test_path = tempfile.mkstemp(suffix='.wav', prefix='azure_tts_test_')
                os.close(test_fd)  # Close the file descriptor immediately
                test_config = speechsdk.SpeechConfig(subscription=self.api_key, region=self.region)
                test_config.speech_synthesis_voice_name = voice_id
                test_audio_config = speechsdk.audio.AudioOutputConfig(filename=test_path)
                test_synthesizer = speechsdk.SpeechSynthesizer(speech_config=test_config, audio_config=test_audio_config)
                
                # Generate test audio
                test_result = test_synthesizer.speak_text_async(text).get()
                
                if test_result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                    # Get the baseline duration
                    test_clip = None
                    try:
                        from moviepy import AudioFileClip
                        test_clip = AudioFileClip(test_path)
                        baseline_duration = test_clip.duration
                        
                        # Calculate the duration with user's rate applied
                        user_rate_duration = baseline_duration / user_rate
                        print(f"DEBUG: Azure TTS - Baseline duration: {baseline_duration:.2f}s, User rate: {user_rate:.2f}, User rate duration: {user_rate_duration:.2f}s, Target: {target_duration:.2f}s")
                        
                        # If user rate duration is close to target, use user rate
                        # If not, adjust rate to meet target while respecting user rate as much as possible
                        if abs(user_rate_duration - target_duration) < 1.0:  # Within 1 second
                            final_rate = user_rate
                            print(f"DEBUG: Azure TTS - Using user rate {user_rate:.2f} (duration: {user_rate_duration:.2f}s)")
                        else:
                            # Calculate required rate to achieve target duration
                            if target_duration > 0:
                                required_rate = baseline_duration / target_duration
                            else:
                                print(f"DEBUG: Invalid target_duration: {target_duration}, using user rate")
                                required_rate = user_rate
                            original_required_rate = required_rate
                            # Clamp rate to our new range (0.1 to 3.0 for slow to fast speech)
                            required_rate = max(0.1, min(3.0, required_rate))
                            final_rate = required_rate
                            azure_rate = f"{required_rate * 100:+.0f}%"
                            actual_duration = baseline_duration / required_rate
                            print(f"DEBUG: Azure TTS - Adjusted rate from {user_rate:.2f} to {required_rate:.2f} to meet target duration")
                            print(f"DEBUG: Azure TTS - Baseline duration: {baseline_duration:.2f}s, Target: {target_duration:.2f}s, Required rate: {required_rate:.2f}, Azure rate: {azure_rate}, Expected actual duration: {actual_duration:.2f}s")
                            
                            # Warn if rate was clamped
                            if original_required_rate != required_rate:
                                if required_rate == 0.1:
                                    print(f"DEBUG: Azure TTS - Rate clamped to minimum (0.1) - audio will be slower than target duration")
                                elif required_rate == 3.0:
                                    print(f"DEBUG: Azure TTS - Rate clamped to maximum (3.0) - audio will be faster than target duration")
                    except Exception as e:
                        print(f"DEBUG: Could not calculate required rate: {e}")
                        # Fallback to user rate
                        final_rate = user_rate
                    finally:
                        # Ensure test_clip is properly closed
                        if test_clip:
                            try:
                                test_clip.close()
                            except:
                                pass
                        
                        # Ensure test_synthesizer is properly closed
                        try:
                            test_synthesizer.stop_speaking_async()
                            # Force garbage collection to release file handles
                            import gc
                            gc.collect()
                        except:
                            pass
                        
                        # More aggressive cleanup - delete the synthesizer objects
                        try:
                            del test_synthesizer
                            del test_audio_config
                            del test_config
                            gc.collect()
                        except:
                            pass
                        
                        # Remove test file with retry logic
                        max_retries = 10
                        for attempt in range(max_retries):
                            try:
                                if os.path.exists(test_path):
                                    os.remove(test_path)
                                break
                            except Exception as e:
                                if attempt < max_retries - 1:
                                    time.sleep(0.5)  # Much longer delay between retries
                                    # Force garbage collection on each retry
                                    gc.collect()
                                else:
                                    print(f"DEBUG: Could not remove test file: {e}")
                                    # Don't fail the entire process - just log the error
                                    # Try to schedule the file for deletion on next garbage collection
                                    try:
                                        import atexit
                                        def cleanup_file():
                                            try:
                                                if os.path.exists(test_path):
                                                    os.remove(test_path)
                                            except:
                                                pass
                                        atexit.register(cleanup_file)
                                    except:
                                        pass
                else:
                    # Fallback to user rate
                    final_rate = user_rate
            
            # Apply the final rate and pitch with improved scaling for more natural speech
            # Convert speed to Azure rate format where 1.0 = normal speed (0% change)
            # Azure rate: +0% = normal, +50% = 50% faster, -50% = 50% slower
            if final_rate <= 1.0:
                # For speeds 0.001 to 1.0, calculate percentage slower than normal
                # 1.0 = normal speed = +0%, 0.5 = half speed = -50%
                azure_rate_percent = (final_rate - 1.0) * 100
                azure_rate = f"{azure_rate_percent:+.0f}%"
            else:
                # For speeds > 1.0, calculate percentage faster than normal
                # 1.5 = 50% faster = +50%
                azure_rate_percent = (final_rate - 1.0) * 100
                azure_rate = f"{azure_rate_percent:+.0f}%"
            
            # Improved pitch scaling - more subtle for natural speech
            # Convert pitch from -10 to +10 range to -25% to +25% range
            azure_pitch = f"{pitch * 2.5:+.0f}%"
            
            print(f"DEBUG: Azure TTS - Final rate: {final_rate:.2f} ({azure_rate}), Pitch: {pitch:.2f} ({azure_pitch})")
            
            # Use simple SSML without artificial pauses for more natural speech
            # Let Azure TTS handle the pronunciation naturally
            ssml_text = f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><voice name="{voice_id}"><prosody rate="{azure_rate}" pitch="{azure_pitch}" volume="{volume * 100:+.0f}%">{text}</prosody></voice></speak>'
            result = speech_synthesizer.speak_ssml_async(ssml_text).get()
            
            # Check result
            if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
                print(f"DEBUG: Azure TTS - Speech synthesized successfully")
                return True
            elif result.reason == speechsdk.ResultReason.Canceled:
                cancellation_details = result.cancellation_details
                print(f"DEBUG: Azure TTS - Speech synthesis canceled: {cancellation_details.reason}")
                if cancellation_details.reason == speechsdk.CancellationReason.Error:
                    print(f"DEBUG: Azure TTS - Error details: {cancellation_details.error_details}")
                return False
            else:
                print(f"DEBUG: Azure TTS - Speech synthesis failed: {result.reason}")
                return False
                
        except Exception as e:
            print(f"DEBUG: Azure TTS error: {e}")
            return False











class EdgeTTSEngine(TTSEngine):
    """Microsoft Edge neural voices — free, no API key, no native Speech SDK DLL."""

    def __init__(self):
        super().__init__()
        self.name = "Microsoft Edge (Free)"
        self.is_free = True
        self.available_voices = [
            {"id": "en-US-GuyNeural", "name": "Guy (US Male)", "gender": "Male", "is_free": True},
            {"id": "en-US-JennyNeural", "name": "Jenny (US Female)", "gender": "Female", "is_free": True},
            {"id": "en-US-AriaNeural", "name": "Aria (US Female)", "gender": "Female", "is_free": True},
            {"id": "en-US-DavisNeural", "name": "Davis (US Male)", "gender": "Male", "is_free": True},
            {"id": "en-US-TonyNeural", "name": "Tony (US Male)", "gender": "Male", "is_free": True},
            {"id": "en-GB-RyanNeural", "name": "Ryan (British Male)", "gender": "Male", "is_free": True},
            {"id": "en-GB-SoniaNeural", "name": "Sonia (British Female)", "gender": "Female", "is_free": True},
            {"id": "en-GB-EthanNeural", "name": "Ethan (British Male)", "gender": "Male", "is_free": True},
            {"id": "en-AU-NatashaNeural", "name": "Natasha (Australian Female)", "gender": "Female", "is_free": True},
        ]

    def is_available(self) -> bool:
        try:
            import edge_tts  # noqa: F401
            return True
        except ImportError:
            return False

    def generate_speech(self, text: str, voice_id: str, output_path: str,
                       rate: float = 1.0, volume: float = 1.0, pitch: float = 0.0, target_duration: float = None) -> bool:
        try:
            import asyncio
            import edge_tts

            if not text or not str(text).strip():
                return False
            if not voice_id:
                print("DEBUG: Edge TTS - no voice_id")
                return False

            # edge-tts writes MPEG audio; .wav extension causes empty/failed saves
            if output_path.lower().endswith(".wav"):
                output_path = os.path.splitext(output_path)[0] + ".mp3"

            rate_pct = max(-50, min(100, int((rate - 1.0) * 100)))
            rate_str = f"{rate_pct:+d}%"
            pitch_hz = f"{max(-50, min(50, int(pitch))):+d}Hz"
            volume_pct = f"{max(-50, min(50, int((volume - 1.0) * 100))):+d}%"

            async def _run():
                communicate = edge_tts.Communicate(
                    text, voice_id, rate=rate_str, volume=volume_pct, pitch=pitch_hz
                )
                await communicate.save(output_path)

            for attempt in range(3):
                try:
                    asyncio.run(_run())
                    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                        print(f"DEBUG: Edge TTS - saved {output_path}")
                        return True
                except Exception as e:
                    print(f"DEBUG: Edge TTS attempt {attempt + 1} failed: {e}")
                    time.sleep(0.4 * (attempt + 1))
            return False
        except Exception as e:
            print(f"DEBUG: Edge TTS error: {e}")
            return False


class Pyttsx3TTSEngine(TTSEngine):
    """Windows/macOS offline voices via pyttsx3."""

    def __init__(self):
        super().__init__()
        self.name = "System Voice (Offline)"
        self.is_free = True
        self.available_voices = []
        self._load_voices()

    def _load_voices(self):
        try:
            import pyttsx3
            engine = pyttsx3.init()
            for v in engine.getProperty("voices") or []:
                label = getattr(v, "name", None) or str(v.id)
                if "english" not in label.lower() and "en-" not in label.lower() and "en_" not in str(v.id).lower():
                    continue
                short = label.split(" - ")[-1] if " - " in label else label
                self.available_voices.append({
                    "id": v.id,
                    "name": short[:48],
                    "gender": "Unknown",
                    "is_free": True,
                })
            if not self.available_voices and engine.getProperty("voices"):
                v = engine.getProperty("voices")[0]
                self.available_voices.append({"id": v.id, "name": "Default", "gender": "Unknown", "is_free": True})
        except Exception as e:
            print(f"DEBUG: pyttsx3 voice scan failed: {e}")

    def is_available(self) -> bool:
        try:
            import pyttsx3
            pyttsx3.init()
            return bool(self.available_voices)
        except Exception:
            return False

    def generate_speech(self, text: str, voice_id: str, output_path: str,
                       rate: float = 1.0, volume: float = 1.0, pitch: float = 0.0, target_duration: float = None) -> bool:
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("voice", voice_id)
            engine.setProperty("rate", int(150 * rate))
            engine.save_to_file(text, output_path)
            engine.runAndWait()
            return os.path.exists(output_path) and os.path.getsize(output_path) > 0
        except Exception as e:
            print(f"DEBUG: pyttsx3 TTS error: {e}")
            return False


class TTSManager:
    """Manages TTS engines (Edge free, Azure premium, system offline)."""
    
    def __init__(self):
        self.engines = []
        self._load_engines()
        
    def _load_engines(self):
        """Load TTS engines — prefer free Edge when Azure SDK is unavailable."""
        edge_engine = EdgeTTSEngine()
        if edge_engine.is_available():
            self.engines.append(edge_engine)
            print("DEBUG: Edge TTS engine loaded (free neural voices)")
        else:
            print("DEBUG: Edge TTS not available — install edge-tts")

        pyttsx3_engine = Pyttsx3TTSEngine()
        if pyttsx3_engine.is_available():
            self.engines.append(pyttsx3_engine)
            print("DEBUG: pyttsx3 offline TTS engine loaded")

        azure_engine = AzureTTSEngine()
        if azure_engine.is_available():
            self.engines.append(azure_engine)
            print("DEBUG: Azure TTS engine loaded (requires API key setup)")
        else:
            print("DEBUG: Azure TTS engine not available")




            
    def get_available_engines(self) -> List[TTSEngine]:
        """Get list of available engines"""
        return self.engines
        
    def get_engine_by_name(self, name: str) -> Optional[TTSEngine]:
        """Get engine by name"""
        for engine in self.engines:
            if engine.name == name:
                return engine
        return None
        
    def set_azure_credentials(self, api_key: str, region: str):
        """Set Azure TTS credentials"""
        azure_engine = self.get_engine_by_name("Azure Cognitive Services (Premium)")
        if azure_engine and hasattr(azure_engine, 'set_credentials'):
            azure_engine.set_credentials(api_key, region)
            print(f"DEBUG: Azure TTS credentials set for region: {region}")
            return True
        return False
        



        
    def _offline_fallback_voice_id(self) -> str | None:
        offline = self.get_engine_by_name("System Voice (Offline)")
        if offline and offline.available_voices:
            return offline.available_voices[0]["id"]
        return None

    def _convert_mp3_to_wav(self, mp3_path: str, wav_path: str) -> bool:
        """Convert MPEG audio to WAV (Edge TTS writes MP3 even when .wav is requested)."""
        try:
            from moviepy import AudioFileClip
            clip = AudioFileClip(mp3_path)
            clip.write_audiofile(wav_path, fps=44100, nbytes=2, codec='pcm_s16le', logger=None)
            clip.close()
            ok = os.path.exists(wav_path) and os.path.getsize(wav_path) > 0
            if ok:
                print(f"DEBUG: Converted {mp3_path} -> {wav_path}")
            return ok
        except Exception as e:
            print(f"DEBUG: MP3 to WAV conversion failed: {e}")
            return False

    def _finalize_output(self, output_path: str) -> bool:
        """Ensure requested output exists; convert Edge MP3 sibling to WAV when needed."""
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            return True
        if not output_path.lower().endswith('.wav'):
            return False
        mp3_path = os.path.splitext(output_path)[0] + '.mp3'
        if not (os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0):
            return False
        if self._convert_mp3_to_wav(mp3_path, output_path):
            try:
                os.remove(mp3_path)
            except OSError:
                pass
            return True
        # Conversion unavailable (no ffmpeg) — MP3 is still usable downstream
        print(f"DEBUG: Keeping MP3 at {mp3_path} (WAV conversion unavailable)")
        return True

    def generate_speech(self, text: str, engine_name: str, voice_id: str,
                       output_path: str, rate: float = 1.0, volume: float = 1.0, pitch: float = 0.0, target_duration: float = None) -> bool:
        """Generate speech using specified engine, with offline fallback if Edge fails."""
        engine = self.get_engine_by_name(engine_name)
        if not engine:
            print(f"DEBUG: Engine '{engine_name}' not found")
        elif engine.generate_speech(text, voice_id, output_path, rate, volume, pitch, target_duration):
            return self._finalize_output(output_path)
        else:
            print(f"DEBUG: Engine '{engine_name}' failed for voice '{voice_id}'")

        if engine_name == "System Voice (Offline)":
            return False

        offline = self.get_engine_by_name("System Voice (Offline)")
        fallback_id = self._offline_fallback_voice_id()
        if not offline or not fallback_id:
            return False

        offline_path = output_path
        if offline_path.lower().endswith(".mp3"):
            offline_path = os.path.splitext(offline_path)[0] + ".wav"
        print("DEBUG: Falling back to offline system voice")
        if offline.generate_speech(text, fallback_id, offline_path, rate, volume, pitch, target_duration):
            return self._finalize_output(output_path)
        return False


def resolve_tts_audio_path(requested_path: str) -> str | None:
    """Return usable audio file (.wav preferred, .mp3 sibling fallback)."""
    if os.path.exists(requested_path) and os.path.getsize(requested_path) > 0:
        return requested_path
    mp3_path = os.path.splitext(requested_path)[0] + '.mp3'
    if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
        return mp3_path
    return None


# Global TTS manager instance
tts_manager = TTSManager()
