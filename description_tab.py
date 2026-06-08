"""
Description Tab for Desktop Video Uploader Application
"""

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton, 
                             QLabel, QTextEdit, QFrame, QComboBox, QScrollArea, QLineEdit)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
import random

class DescriptionTab(QWidget):
    """Tab for generating video descriptions and titles"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the description tab UI"""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)  # Add padding to main layout
        
        # Title
        title = QLabel("Video Description Generator")
        title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(title)
        
        # Platform selection
        platform_layout = QHBoxLayout()
        platform_label = QLabel("Platform:")
        platform_layout.addWidget(platform_label)
        
        self.platform_combo = QComboBox()
        self.platform_combo.addItems(["TikTok", "YouTube"])
        self.platform_combo.currentTextChanged.connect(self.on_platform_changed)
        platform_layout.addWidget(self.platform_combo)
        
        platform_layout.addStretch()
        layout.addLayout(platform_layout)
        
        # Generate button
        self.generate_btn = QPushButton("Generate Description")
        self.generate_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
        """)
        self.generate_btn.clicked.connect(self.generate_description)
        layout.addWidget(self.generate_btn)
        
        # Results area
        results_label = QLabel("Generated Content:")
        results_label.setStyleSheet("font-weight: bold; font-size: 14px; margin-top: 20px;")
        layout.addWidget(results_label)
        
        # Direct results area (no scrolling)
        self.results_widget = QWidget()
        self.results_layout = QVBoxLayout(self.results_widget)
        self.results_layout.setContentsMargins(10, 10, 10, 10)  # Add some padding
        self.results_widget.setStyleSheet("""
            QWidget {
                border: 1px solid #ccc;
                border-radius: 5px;
                background-color: white;
            }
        """)
        layout.addWidget(self.results_widget)
        
        # Copy buttons
        copy_layout = QHBoxLayout()
        
        self.copy_title_btn = QPushButton("Copy Title")
        self.copy_title_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        self.copy_title_btn.clicked.connect(self.copy_title)
        copy_layout.addWidget(self.copy_title_btn)
        
        self.copy_description_btn = QPushButton("Copy Description")
        self.copy_description_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF9800;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #F57C00;
            }
        """)
        self.copy_description_btn.clicked.connect(self.copy_description)
        copy_layout.addWidget(self.copy_description_btn)
        
        # Story Text button
        self.story_text_btn = QPushButton("Story Text")
        self.story_text_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
        """)
        self.story_text_btn.clicked.connect(self.show_story_text)
        copy_layout.addWidget(self.story_text_btn)
        
        copy_layout.addStretch()
        layout.addLayout(copy_layout)
        
        layout.addStretch()
        
        # Initialize content
        self.current_title = ""
        self.current_description = ""
        
        # Don't auto-generate on initialization, wait for user to click generate
        # self.on_platform_changed("TikTok")
    
    def on_platform_changed(self, platform):
        """Handle platform selection change"""
        # Only generate if we already have content
        if self.current_title and self.current_description:
            self.generate_description()
    
    def get_story_content(self):
        """Extract story content from loaded groups, excluding first and last groups (spinning VideoStart.png)"""
        # Try to get groups data from the video editor tab first
        main_window = self.parent
        if not main_window:
            print("DEBUG: No main window found")
            return []
        
        # Try video editor tab first
        if hasattr(main_window, 'video_editor_tab') and main_window.video_editor_tab:
            video_editor_tab = main_window.video_editor_tab
            if hasattr(video_editor_tab, 'groups_data') and video_editor_tab.groups_data:
                story_content = []
                groups_data = video_editor_tab.groups_data
                print(f"DEBUG: Found {len(groups_data)} groups in video editor tab")
                
                # Skip first and last groups (spinning VideoStart.png screens)
                # Only include middle groups with actual story content
                for i, group_data in enumerate(groups_data):
                    # Skip first group (opening screen with spinning VideoStart.png)
                    if i == 0:
                        print(f"DEBUG: Skipping group {i+1} (opening screen with spinning VideoStart.png)")
                        continue
                    
                    # Skip last group (closing screen with spinning VideoStart.png)
                    if i == len(groups_data) - 1:
                        print(f"DEBUG: Skipping group {i+1} (closing screen with spinning VideoStart.png)")
                        continue
                    
                    widget = group_data.get('widget')
                    if widget and hasattr(widget, 'text') and widget.text.strip():
                        text = widget.text.strip()
                        story_content.append(text)
                        print(f"DEBUG: Group {i+1} (middle group) FULL text: {text}")
                        print(f"DEBUG: Group {i+1} (middle group) text length: {len(text)} characters")
                
                print(f"DEBUG: Total story content items (excluding first/last): {len(story_content)}")
                if story_content:
                    print(f"DEBUG: Combined story text length: {len(' '.join(story_content))} characters")
                return story_content
        
        # Fallback to main window groups_data
        if hasattr(main_window, 'groups_data') and main_window.groups_data:
            story_content = []
            groups_data = main_window.groups_data
            print(f"DEBUG: Found {len(groups_data)} groups in main window")
            
            # Skip first and last groups (spinning VideoStart.png screens)
            # Only include middle groups with actual story content
            for i, group_data in enumerate(groups_data):
                # Skip first group (opening screen with spinning VideoStart.png)
                if i == 0:
                    print(f"DEBUG: Skipping group {i+1} (opening screen with spinning VideoStart.png)")
                    continue
                
                # Skip last group (closing screen with spinning VideoStart.png)
                if i == len(groups_data) - 1:
                    print(f"DEBUG: Skipping group {i+1} (closing screen with spinning VideoStart.png)")
                    continue
                
                widget = group_data.get('widget')
                if widget and hasattr(widget, 'text') and widget.text.strip():
                    text = widget.text.strip()
                    story_content.append(text)
                    print(f"DEBUG: Group {i+1} (middle group) FULL text: {text}")
                    print(f"DEBUG: Group {i+1} (middle group) text length: {len(text)} characters")
        
            print(f"DEBUG: Total story content items (excluding first/last): {len(story_content)}")
            if story_content:
                print(f"DEBUG: Combined story text length: {len(' '.join(story_content))} characters")
            return story_content
        
        print("DEBUG: No groups data found in either video editor tab or main window")
        return []
    
    def generate_description(self):
        """Generate title and description based on story content"""
        print("DEBUG: generate_description() called")
        story_content = self.get_story_content()
        platform = self.platform_combo.currentText()
        
        print(f"DEBUG: Story content length: {len(story_content)}")
        print(f"DEBUG: Platform: {platform}")
        
        if not story_content:
            print("DEBUG: No story content, showing no content message")
            self.show_no_content_message()
            return
        
        # Analyze story content
        story_text = " ".join(story_content).lower()
        print(f"DEBUG: Combined story text (first 200 chars): {story_text[:200]}...")
        print(f"DEBUG: Full story text length: {len(story_text)} characters")
        print(f"DEBUG: Story text contains 'zoe': {'zoe' in story_text}")
        print(f"DEBUG: Story text contains 'crypto': {'crypto' in story_text}")
        print(f"DEBUG: Story text contains 'party': {'party' in story_text}")
        print(f"DEBUG: Story text contains 'rain': {'rain' in story_text}")
        print(f"DEBUG: Story text contains 'destroyed': {'destroyed' in story_text}")
        print(f"DEBUG: Story text contains 'backup': {'backup' in story_text}")
        
        # Generate title and description
        title, description = self.create_content(story_text, platform)
        
        print(f"DEBUG: Generated title: {title}")
        print(f"DEBUG: Generated description length: {len(description)}")
        
        # Display results
        self.display_results(title, description)
        
        # Store for copying
        self.current_title = title
        self.current_description = description
    
    def create_content(self, story_text, platform):
        """Create title and description based on story content"""
        
        # Detect story themes and extract key elements
        themes = self.detect_themes(story_text)
        key_elements = self.extract_key_elements(story_text)
        
        if platform == "TikTok":
            return self.create_tiktok_content(themes, story_text, key_elements)
        else:  # YouTube
            return self.create_youtube_content(themes, story_text, key_elements)
    
    def extract_key_elements(self, story_text):
        """Extract key elements from the story text for better descriptions"""
        print(f"DEBUG: Extracting key elements from story text (length: {len(story_text)} characters)")
        
        elements = {
            'characters': [],
            'locations': [],
            'actions': [],
            'emotions': [],
            'objects': [],
            'quotes': [],
            'key_phrases': [],
            'story_summary': '',
            'main_conflict': '',
            'resolution': '',
            'key_events': []
        }
        
        # Extract potential character names (words starting with capital letters)
        words = story_text.split()
        for i, word in enumerate(words):
            if word and word[0].isupper() and len(word) > 2:
                # Check if it's likely a name (not at start of sentence)
                if i > 0 and not words[i-1].endswith('.'):
                    elements['characters'].append(word)
        
        # Extract key phrases and sentences for better context
        sentences = story_text.split('.')
        for sentence in sentences:
            sentence = sentence.strip()
            if len(sentence) > 10 and len(sentence) < 100:  # Reasonable sentence length
                # Look for sentences with key words
                if any(word in sentence.lower() for word in ['found', 'discovered', 'realized', 'lost', 'ruined', 'destroyed', 'mined', 'crypto', 'ethereum', 'fortune', 'money', 'party', 'rain', 'backup', 'secret', 'hidden']):
                    elements['key_phrases'].append(sentence)
        
        # Create a story summary from key phrases
        if elements['key_phrases']:
            # Take the most impactful sentence for summary
            summary_sentence = elements['key_phrases'][0]
            elements['story_summary'] = summary_sentence
            
            # Look for conflict and resolution
            for phrase in elements['key_phrases']:
                if any(word in phrase.lower() for word in ['lost', 'ruined', 'destroyed', 'corroded', 'problem', 'issue', 'trouble']):
                    elements['main_conflict'] = phrase
                elif any(word in phrase.lower() for word in ['found', 'recovered', 'saved', 'backup', 'solution', 'fixed']):
                    elements['resolution'] = phrase
        
        # Extract locations from the actual story content
        location_keywords = [
            'kitchen', 'bedroom', 'office', 'house', 'room', 'street', 'park', 'store', 'restaurant',
            'party', 'club', 'bar', 'cafe', 'mall', 'school', 'hospital', 'church', 'bank', 'airport',
            'beach', 'mountain', 'forest', 'garden', 'garage', 'basement', 'attic', 'library', 'gym'
        ]
        for word in words:
            if word.lower() in location_keywords:
                elements['locations'].append(word)
        
        # Extract actions from the actual story content
        action_keywords = [
            'found', 'discovered', 'realized', 'saw', 'heard', 'felt', 'thought', 'decided', 'went', 'came', 'took', 'gave',
            'hid', 'hidden', 'lost', 'found', 'destroyed', 'ruined', 'saved', 'recovered', 'backed', 'backup',
            'mined', 'mining', 'bought', 'sold', 'stole', 'gave', 'received', 'sent', 'called', 'texted',
            'danced', 'sang', 'played', 'worked', 'studied', 'cooked', 'cleaned', 'drove', 'walked', 'ran',
            'cried', 'laughed', 'smiled', 'frowned', 'shouted', 'whispered', 'kissed', 'hugged', 'fought'
        ]
        for word in words:
            if word.lower() in action_keywords:
                elements['actions'].append(word)
        
        # Extract emotions from the actual story content
        emotion_keywords = [
            'shocked', 'surprised', 'angry', 'happy', 'sad', 'excited', 'worried', 'scared', 'confused', 'relieved',
            'terrified', 'horrified', 'panicked', 'thrilled', 'delighted', 'devastated', 'heartbroken', 'ecstatic',
            'furious', 'livid', 'calm', 'peaceful', 'anxious', 'nervous', 'confident', 'proud', 'ashamed', 'guilty'
        ]
        for word in words:
            if word.lower() in emotion_keywords:
                elements['emotions'].append(word)
        
        # Extract objects from the actual story content
        object_keywords = [
            'phone', 'wallet', 'keys', 'money', 'envelope', 'letter', 'photo', 'book', 'computer', 'car',
            'usb', 'drive', 'hard drive', 'laptop', 'tablet', 'camera', 'watch', 'ring', 'necklace', 'earrings',
            'shoes', 'heels', 'boots', 'dress', 'shirt', 'pants', 'jacket', 'coat', 'bag', 'purse', 'backpack',
            'crypto', 'ethereum', 'bitcoin', 'wallet', 'fortune', 'cash', 'dollar', 'coin', 'jewelry', 'diamond',
            'food', 'drink', 'coffee', 'tea', 'water', 'wine', 'beer', 'cake', 'pizza', 'burger'
        ]
        for word in words:
            if word.lower() in object_keywords:
                elements['objects'].append(word)
        
        # Extract specific story elements based on actual content
        if 'zoe' in story_text.lower():
            elements['characters'].append('Zoe')
        if 'ethereum' in story_text.lower():
            elements['objects'].append('Ethereum')
        if 'crypto' in story_text.lower():
            elements['objects'].append('crypto')
        if 'usb' in story_text.lower() or 'drive' in story_text.lower():
            elements['objects'].append('USB drive')
        if 'heels' in story_text.lower() or 'shoes' in story_text.lower():
            elements['objects'].append('heels')
        if 'party' in story_text.lower():
            elements['locations'].append('party')
        if 'downpour' in story_text.lower() or 'rain' in story_text.lower():
            elements['actions'].append('torrential downpour')
        if 'ruined' in story_text.lower() or 'destroyed' in story_text.lower():
            elements['actions'].append('destroyed')
        if 'backed' in story_text.lower() or 'backup' in story_text.lower():
            elements['actions'].append('backed up')
        if 'brother' in story_text.lower():
            elements['characters'].append('brother')
        if 'fortune' in story_text.lower():
            elements['objects'].append('fortune')
        if 'mining' in story_text.lower() or 'mined' in story_text.lower():
            elements['actions'].append('mining')
        
        # Remove duplicates and limit to top items
        for key in elements:
            elements[key] = list(set(elements[key]))[:5]  # Increased limit to 5
        
        print(f"DEBUG: Extracted elements: {elements}")
        return elements
    
    def create_hook_title(self, story_text, key_elements, themes):
        """Create a compelling hook title based on story analysis"""
        story_lower = story_text.lower()
        
        # Analyze the story for the most compelling angle
        if any(word in story_lower for word in ['crypto', 'ethereum', 'bitcoin', 'mined', 'mining']):
            if any(word in story_lower for word in ['lost', 'destroyed', 'ruined', 'corroded']):
                return "They Mined $2M in Crypto... Then Lost It All in 1 Second 😱"
            elif any(word in story_lower for word in ['found', 'discovered', 'backup']):
                return "They Forgot About Their Crypto... Until They Found This 😳"
            else:
                return "They Mined Crypto When Nobody Cared... Now They're Rich 💰"
        
        elif any(word in story_lower for word in ['lost', 'destroyed', 'ruined', 'corroded']):
            if any(word in story_lower for word in ['usb', 'drive', 'hard drive']):
                return "Their USB Drive Held Their Fortune... Then This Happened 😱"
            elif any(word in story_lower for word in ['phone', 'text', 'message']):
                return "They Lost Everything Because of One Text Message 😳"
            else:
                return "They Had Everything... Until This One Moment Changed It All 💀"
        
        elif any(word in story_lower for word in ['found', 'discovered', 'uncovered']):
            if any(word in story_lower for word in ['secret', 'hidden']):
                return "They Found Something Hidden... What Happened Next Will Shock You 🔥"
            elif any(word in story_lower for word in ['money', 'fortune', 'cash']):
                return "They Found Money in the Strangest Place... The Truth is Wild 😱"
            else:
                return "They Discovered Something That Changed Everything 😳"
        
        elif any(word in story_lower for word in ['party', 'dance', 'heels', 'shoes']):
            if any(word in story_lower for word in ['rain', 'downpour', 'storm']):
                return "They Wore Their Best Shoes to the Party... Then the Rain Came 😱"
            else:
                return "They Went to a Party... What Happened Next is Unbelievable 🔥"
        
        elif any(word in story_lower for word in ['rain', 'downpour', 'storm']):
            return "The Rain Came... And Everything Changed Forever 💀"
        
        elif any(word in story_lower for word in ['secret', 'hidden', 'never told']):
            return "They Kept This Secret for Years... Until Now 😳"
        
        elif any(word in story_lower for word in ['brother', 'sister', 'family']):
            return "What Their Brother Did Will Shock You 😱"
        
        else:
            # Generic compelling hooks based on story length and content
            if len(story_text) > 500:
                return "This Story is WILD from Start to Finish 🔥"
            elif any(word in story_lower for word in ['thought', 'realized', 'figured']):
                return "They Thought They Knew... Until This Happened 😳"
            else:
                return "What Happened Next Will Leave You Speechless 😱"
    
    def create_situation_description(self, story_text, key_elements):
        """Create a description of the initial situation"""
        story_lower = story_text.lower()
        
        if any(word in story_lower for word in ['crypto', 'ethereum', 'bitcoin', 'mined']):
            return "They had been mining cryptocurrency for years, building up a massive fortune."
        elif any(word in story_lower for word in ['party', 'dance', 'heels', 'shoes']):
            return "They were getting ready for the biggest party of the year."
        elif any(word in story_lower for word in ['found', 'discovered', 'uncovered']):
            return "They stumbled upon something that would change their life forever."
        elif any(word in story_lower for word in ['lost', 'destroyed', 'ruined']):
            return "Everything seemed perfect until that one moment changed everything."
        else:
            return "They thought they had everything under control."
    
    def create_conflict_description(self, story_text, key_elements):
        """Create a description of the main conflict"""
        story_lower = story_text.lower()
        
        if any(word in story_lower for word in ['lost', 'destroyed', 'ruined', 'corroded']):
            if any(word in story_lower for word in ['usb', 'drive', 'hard drive']):
                return "Their USB drive, containing their entire fortune, was completely destroyed."
            elif any(word in story_lower for word in ['rain', 'downpour', 'storm']):
                return "A torrential downpour ruined everything they had worked for."
            else:
                return "In one devastating moment, everything they had built was gone."
        elif any(word in story_lower for word in ['found', 'discovered', 'backup']):
            return "But then they discovered something that would change everything."
        else:
            return "But then something unexpected happened that would change everything."
    
    def create_drama_description(self, story_text, key_elements):
        """Create a description of the dramatic elements"""
        story_lower = story_text.lower()
        
        if any(word in story_lower for word in ['horror', 'terrified', 'scared', 'panic']):
            return "The horror of what happened next left them absolutely terrified."
        elif any(word in story_lower for word in ['relieved', 'saved', 'recovered']):
            return "But then they discovered something that would save everything."
        else:
            return "The drama that unfolded next was absolutely unbelievable."
    
    def create_twist_description(self, story_text, key_elements):
        """Create a description of the plot twist"""
        story_lower = story_text.lower()
        
        if any(word in story_lower for word in ['backup', 'found', 'recovered']):
            return "But the plot twist nobody saw coming was absolutely incredible."
        elif any(word in story_lower for word in ['secret', 'hidden', 'never told']):
            return "The secret they discovered would change everything they thought they knew."
        else:
            return "The plot twist that followed was absolutely mind-blowing."
    
    def create_climax_description(self, story_text, key_elements):
        """Create a description of the climax"""
        story_lower = story_text.lower()
        
        if any(word in story_lower for word in ['happy', 'relieved', 'saved']):
            return "The moment they realized they were saved was absolutely incredible."
        elif any(word in story_lower for word in ['lost', 'destroyed', 'ruined']):
            return "The moment they realized everything was lost was absolutely devastating."
        else:
            return "The climax of this story will leave you absolutely speechless."
    
    def create_ending_hook(self, story_text, key_elements):
        """Create a compelling ending hook"""
        story_lower = story_text.lower()
        
        if any(word in story_lower for word in ['backup', 'found', 'recovered', 'saved']):
            return "The ending will restore your faith in humanity!"
        elif any(word in story_lower for word in ['lost', 'destroyed', 'ruined']):
            return "The ending will break your heart in the most unexpected way."
        else:
            return "The ending will leave you absolutely speechless!"
    
    def detect_themes(self, story_text):
        """Detect themes in the story"""
        themes = []
        
        # Relationship themes
        if any(word in story_text for word in ['wife', 'husband', 'marriage', 'couple', 'relationship', 'love', 'dating']):
            themes.append('relationship')
        
        if any(word in story_text for word in ['kids', 'children', 'family', 'teenage', 'grew up', 'son', 'daughter', 'parent']):
            themes.append('family')
        
        if any(word in story_text for word in ['money', 'fortune', 'crypto', 'wallet', 'spend', 'dollar', 'cash', 'rich', 'poor']):
            themes.append('money')
        
        # Crypto-specific themes
        if any(word in story_text for word in ['ethereum', 'bitcoin', 'crypto', 'mining', 'mined', 'blockchain', 'wallet', 'usb', 'drive']):
            themes.append('crypto')
        
        if any(word in story_text for word in ['heels', 'shoes', 'party', 'dress', 'fashion', 'outfit']):
            themes.append('fashion')
        
        if any(word in story_text for word in ['rain', 'downpour', 'storm', 'weather', 'ruined', 'destroyed', 'corroded']):
            themes.append('disaster')
        
        if any(word in story_text for word in ['secret', 'hidden', 'never know', 'promise', 'truth', 'lie', 'cover up']):
            themes.append('secrets')
        
        if any(word in story_text for word in ['friend', 'benefits', 'trap', 'resist', 'betray', 'cheat', 'affair']):
            themes.append('drama')
        
        if any(word in story_text for word in ['kitchen', 'cereal', 'chaotic', 'messy', 'disaster', 'accident']):
            themes.append('chaos')
        
        if any(word in story_text for word in ['grave', 'tombstone', 'glowing', 'envelope', 'mystery', 'strange', 'weird']):
            themes.append('mystery')
        
        if any(word in story_text for word in ['phone', 'text', 'message', 'call', 'social media', 'app']):
            themes.append('technology')
        
        return themes
    
    def create_tiktok_content(self, themes, story_text, key_elements):
        """Create TikTok title and description with story-specific references"""
        
        # Create hooks based on actual story content
        hooks = self.create_story_hooks(story_text, key_elements, themes)
        
        # Use the new compelling hook title
        title_templates = [
            hooks['hook_title'],
            f"{hooks['hook_title']} - You Won't Believe What Happened Next!",
            f"{hooks['hook_title']} - The Truth Will Shock You!",
            f"{hooks['hook_title']} - This Changes Everything!",
            f"{hooks['hook_title']} - Wait Until You See the End!"
        ]
        
        # TikTok description templates with improved story analysis
        description_templates = [
            f"""This story is absolutely WILD from start to finish! 😱

{hooks['story_summary']}

{hooks['character_intro']} {hooks['situation_description']} {hooks['conflict_description']}

{hooks['drama_description']} {hooks['twist_description']} {hooks['climax_description']}

{hooks['ending_hook']} You won't believe how this ends... trust me, you need to see this through to the very end!
            
{{hashtags}}""",

            f"""You won't believe how this story unfolds! 🤯

{hooks['story_summary']}

{hooks['character_intro']} {hooks['situation_description']} {hooks['conflict_description']}

{hooks['drama_description']} {hooks['twist_description']} {hooks['climax_description']}

{hooks['ending_hook']} This is the kind of story that keeps you guessing until the very last second!
            
{{hashtags}}""",

            f"""The plot twist nobody saw coming! 🔥

{hooks['story_summary']}

{hooks['character_intro']} {hooks['situation_description']} {hooks['conflict_description']}

{hooks['drama_description']} {hooks['twist_description']} {hooks['climax_description']}

{hooks['ending_hook']} Wait for the final plot twist... it's absolutely WILD!
            
{{hashtags}}""",

            f"""This aged like fine wine... or did it? 🍷

{hooks['story_summary']}

{hooks['character_intro']} {hooks['situation_description']} {hooks['conflict_description']}

{hooks['drama_description']} {hooks['twist_description']} {hooks['climax_description']}

{hooks['ending_hook']} This is peak storytelling at its finest!
            
{{hashtags}}""",
            
            f"""The tea is piping hot and the drama is REAL! ☕

{hooks['story_summary']}

{hooks['character_intro']} {hooks['situation_description']} {hooks['conflict_description']}

{hooks['drama_description']} {hooks['twist_description']} {hooks['climax_description']}

{hooks['ending_hook']} You won't believe how this unfolds!

{{hashtags}}"""
        ]
        
        # Generate hashtags based on themes and story elements
        hashtags = self.generate_tiktok_hashtags(themes, key_elements)
        
        # Create more relevant content based on actual story structure
        title, description = self.create_relevant_content(story_text, themes, key_elements, title_templates, description_templates, hashtags)
        
        return title, description
    
    def create_relevant_content(self, story_text, themes, key_elements, title_templates, description_templates, hashtags):
        """Create more relevant title and description based on actual story content"""
        
        # Analyze the story structure to choose the most appropriate template
        story_lower = story_text.lower()
        
        # Determine the main story type based on content
        if any(word in story_lower for word in ['crypto', 'ethereum', 'bitcoin', 'mined', 'mining', 'fortune', 'money']):
            story_type = 'crypto_fortune'
        elif any(word in story_lower for word in ['lost', 'destroyed', 'ruined', 'corroded', 'backup']):
            story_type = 'disaster_loss'
        elif any(word in story_lower for word in ['party', 'dance', 'heels', 'shoes', 'fashion']):
            story_type = 'party_fashion'
        elif any(word in story_lower for word in ['found', 'discovered', 'uncovered', 'secret', 'hidden']):
            story_type = 'discovery_secret'
        elif any(word in story_lower for word in ['rain', 'downpour', 'storm', 'weather']):
            story_type = 'weather_disaster'
        else:
            story_type = 'general_drama'
        
        # Choose template based on story type
        if story_type == 'crypto_fortune':
            # Use crypto/fortune related templates
            title = title_templates[3] if len(title_templates) > 3 else title_templates[0]  # Money/fortune hook
            description = description_templates[0] if len(description_templates) > 0 else description_templates[0]
        elif story_type == 'disaster_loss':
            # Use disaster/loss related templates
            title = title_templates[2] if len(title_templates) > 2 else title_templates[0]  # Mystery/emotion hook
            description = description_templates[2] if len(description_templates) > 2 else description_templates[0]
        elif story_type == 'party_fashion':
            # Use party/fashion related templates
            title = title_templates[4] if len(title_templates) > 4 else title_templates[0]  # Situation/twist hook
            description = description_templates[4] if len(description_templates) > 4 else description_templates[0]
        elif story_type == 'discovery_secret':
            # Use discovery/secret related templates
            title = title_templates[6] if len(title_templates) > 6 else title_templates[0]  # Secret/reveal hook
            description = description_templates[1] if len(description_templates) > 1 else description_templates[0]
        elif story_type == 'weather_disaster':
            # Use weather/disaster related templates
            title = title_templates[1] if len(title_templates) > 1 else title_templates[0]  # Character/action hook
            description = description_templates[3] if len(description_templates) > 3 else description_templates[0]
        else:
            # Use general drama templates
            title = title_templates[0] if title_templates else "This story is absolutely WILD! 😱"
            description = description_templates[0] if description_templates else "You won't believe how this ends!"
        
        # Format the description with hashtags
        description = description.format(hashtags=hashtags)
        
        print(f"DEBUG: Story type detected: {story_type}")
        print(f"DEBUG: Selected title template: {title[:50]}...")
        
        return title, description
    
    def create_story_hooks(self, story_text, key_elements, themes):
        """Create specific hooks based on the actual story content"""
        hooks = {}
        
        # Extract first few sentences for hooks
        sentences = story_text.split('.')
        first_sentence = sentences[0] if sentences else ""
        second_sentence = sentences[1] if len(sentences) > 1 else ""
        
        print(f"DEBUG: Creating hooks for story with themes: {themes}")
        print(f"DEBUG: Key elements found: {key_elements}")
        print(f"DEBUG: First sentence: {first_sentence[:100]}...")
        
        # Use key phrases from the actual story for better context
        if key_elements.get('story_summary'):
            hooks['story_summary'] = key_elements['story_summary']
        elif key_elements.get('key_phrases'):
            key_phrase = key_elements['key_phrases'][0]
            hooks['story_summary'] = f"{key_phrase}."
        else:
            hooks['story_summary'] = "This story takes an unexpected turn that will leave you speechless."
        
        # Create compelling hook titles based on story content
        hooks['hook_title'] = self.create_hook_title(story_text, key_elements, themes)
        
        # Character-based hooks - use actual characters from story
        if key_elements['characters']:
            character = key_elements['characters'][0]
            # Create character hook based on what they do in the story
            if any(word in story_text.lower() for word in ['mined', 'mining', 'crypto', 'ethereum']):
                hooks['character_hook'] = f"{character} mined cryptocurrency and became rich"
                hooks['character_intro'] = f"Meet {character}, who discovered the power of early crypto mining."
            elif any(word in story_text.lower() for word in ['found', 'discovered', 'uncovered']):
                hooks['character_hook'] = f"{character} discovered something SHOCKING"
                hooks['character_intro'] = f"Meet {character}, who stumbled upon a life-changing discovery."
            elif any(word in story_text.lower() for word in ['lost', 'ruined', 'destroyed']):
                hooks['character_hook'] = f"{character} lost everything in one moment"
                hooks['character_intro'] = f"Meet {character}, who thought they had it all figured out."
            else:
                hooks['character_hook'] = f"{character} just made the biggest mistake of their life"
                hooks['character_intro'] = f"Meet {character}, who thought they had everything under control."
        else:
            hooks['character_hook'] = "This person just discovered something SHOCKING"
            hooks['character_intro'] = "Meet someone who thought they had it all figured out."
        
        # Action-based hooks - use actual actions from story
        if key_elements['actions']:
            action = key_elements['actions'][0]
            # Create action hook based on what actually happens
            if any(word in story_text.lower() for word in ['destroyed', 'ruined', 'lost', 'corroded']):
                hooks['action_hook'] = f"what happened to their {action} will SHOCK you"
                hooks['discovery_hook'] = f"When they discovered their {action} was destroyed..."
            elif any(word in story_text.lower() for word in ['found', 'discovered', 'uncovered']):
                hooks['action_hook'] = f"what they {action} will change everything"
                hooks['discovery_hook'] = f"When they {action} this..."
            elif any(word in story_text.lower() for word in ['hid', 'hidden', 'secret']):
                hooks['action_hook'] = f"where they {action} it was GENIUS"
                hooks['discovery_hook'] = f"When they {action} this..."
            else:
                hooks['action_hook'] = f"what they {action} will SHOCK you"
                hooks['discovery_hook'] = f"When they {action} this..."
        else:
            hooks['action_hook'] = "what they discovered will SHOCK you"
            hooks['discovery_hook'] = "When they found this..."
        
        # Emotion-based hooks - use actual emotions from story
        if key_elements['emotions']:
            emotion = key_elements['emotions'][0]
            hooks['emotion_hook'] = f"they were absolutely {emotion}"
            hooks['climax_hook'] = f"The moment they became {emotion}..."
        else:
            # Infer emotion from story content
            if any(word in story_text.lower() for word in ['horror', 'terrified', 'scared', 'panic']):
                hooks['emotion_hook'] = "they were absolutely terrified"
                hooks['climax_hook'] = "The moment they realized the horror..."
            elif any(word in story_text.lower() for word in ['happy', 'relieved', 'saved', 'recovered']):
                hooks['emotion_hook'] = "they were absolutely relieved"
                hooks['climax_hook'] = "The moment they found salvation..."
            else:
                hooks['emotion_hook'] = "they were absolutely shocked"
                hooks['climax_hook'] = "The moment everything changed..."
        
        # Object-based hooks - use actual objects from story
        if key_elements['objects']:
            object_item = key_elements['objects'][0]
            # Create object hook based on what the object is
            if any(word in story_text.lower() for word in ['usb', 'drive', 'hard drive']):
                hooks['mystery_hook'] = f"Their {object_item} held their entire fortune"
                hooks['secret_hook'] = f"What was hidden in their {object_item}?"
            elif any(word in story_text.lower() for word in ['heels', 'shoes', 'boots']):
                hooks['mystery_hook'] = f"Their {object_item} held a secret"
                hooks['secret_hook'] = f"What was hidden in their {object_item}?"
            elif any(word in story_text.lower() for word in ['phone', 'text', 'message']):
                hooks['mystery_hook'] = f"Their {object_item} revealed the truth"
                hooks['secret_hook'] = f"What was on their {object_item}?"
            else:
                hooks['mystery_hook'] = f"The {object_item} held a secret"
                hooks['secret_hook'] = f"What was in the {object_item}?"
        else:
            hooks['mystery_hook'] = "The discovery held a secret"
            hooks['secret_hook'] = "What was really going on?"
        
        # Theme-based hooks - use actual themes detected
        if 'crypto' in themes:
            hooks['money_hook'] = "Their cryptocurrency fortune was everything"
            hooks['fortune_hook'] = "their crypto fortune was at stake"
        elif 'money' in themes:
            hooks['money_hook'] = "Money changes everything"
            hooks['fortune_hook'] = "their fortune was at stake"
        elif 'relationship' in themes:
            hooks['money_hook'] = "Love changes everything"
        
        # Add missing hook descriptions for better descriptions
        hooks['situation_description'] = self.create_situation_description(story_text, key_elements)
        hooks['conflict_description'] = self.create_conflict_description(story_text, key_elements)
        hooks['drama_description'] = self.create_drama_description(story_text, key_elements)
        hooks['twist_description'] = self.create_twist_description(story_text, key_elements)
        hooks['climax_description'] = self.create_climax_description(story_text, key_elements)
        hooks['ending_hook'] = self.create_ending_hook(story_text, key_elements)
        
        # Theme-based hooks - use actual themes detected
        if 'crypto' in themes:
            hooks['money_hook'] = "Their cryptocurrency fortune was everything"
            hooks['fortune_hook'] = "their crypto fortune was at stake"
        elif 'money' in themes:
            hooks['money_hook'] = "Money changes everything"
            hooks['fortune_hook'] = "their fortune was at stake"
        elif 'relationship' in themes:
            hooks['money_hook'] = "Love changes everything"
            hooks['fortune_hook'] = "their relationship was at stake"
        elif 'family' in themes:
            hooks['money_hook'] = "Family changes everything"
            hooks['fortune_hook'] = "their family was at stake"
        else:
            hooks['money_hook'] = "Everything changed in an instant"
            hooks['fortune_hook'] = "their future was at stake"
        
        if 'relationship' in themes:
            hooks['relationship_dynamics'] = "The relationship dynamics were complicated."
            hooks['family_hook'] = "Family drama at its finest"
        elif 'family' in themes:
            hooks['relationship_dynamics'] = "The family dynamics were complicated."
            hooks['family_hook'] = "Family drama at its finest"
        else:
            hooks['relationship_dynamics'] = "The situation was complicated."
            hooks['family_hook'] = "Drama at its finest"
        
        if 'secrets' in themes:
            hooks['opening_hook'] = "The secret they kept for years"
            hooks['reveal_hook'] = "the truth finally came out"
        else:
            hooks['opening_hook'] = "The story they never told"
            hooks['reveal_hook'] = "everything finally made sense"
        
        # Story progression hooks - make them dynamic based on actual story content
        print(f"DEBUG: Creating dynamic hooks for themes: {themes}")
        
        # Create story summary based on themes and content
        if 'crypto' in themes:
            hooks['story_summary'] = f"From {key_elements['characters'][0] if key_elements['characters'] else 'their'} early cryptocurrency success to their desperate recovery plan, this story has it all."
        elif 'money' in themes:
            hooks['story_summary'] = f"From {key_elements['characters'][0] if key_elements['characters'] else 'their'} financial success to their desperate situation, this story has it all."
        elif 'relationship' in themes:
            hooks['story_summary'] = f"From {key_elements['characters'][0] if key_elements['characters'] else 'their'} perfect relationship to the shocking revelation, this story has it all."
        elif 'family' in themes:
            hooks['story_summary'] = f"From {key_elements['characters'][0] if key_elements['characters'] else 'their'} family drama to the unexpected resolution, this story has it all."
        else:
            hooks['story_summary'] = f"From the very beginning, you'll be hooked on {key_elements['characters'][0] if key_elements['characters'] else 'this'} incredible journey."
        
        # Create situation description based on actual story elements
        if key_elements['objects'] and any(word in story_text.lower() for word in ['hid', 'hidden', 'secret']):
            object_item = key_elements['objects'][0]
            hooks['situation_description'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} thought hiding their {object_item} was brilliant."
        elif 'crypto' in themes:
            hooks['situation_description'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} thought their crypto fortune was safe."
        elif 'money' in themes:
            hooks['situation_description'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} thought their fortune was secure."
        else:
            hooks['situation_description'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'Everything'} seemed normal at first, but then..."
        
        # Create conflict description based on actual story events
        if any(word in story_text.lower() for word in ['rain', 'downpour', 'storm']):
            hooks['conflict_description'] = "That's when the weather changed everything."
        elif any(word in story_text.lower() for word in ['party', 'event', 'gathering']):
            hooks['conflict_description'] = "That's when the party changed everything."
        elif any(word in story_text.lower() for word in ['destroyed', 'ruined', 'lost']):
            hooks['conflict_description'] = "That's when everything started to unravel."
        else:
            hooks['conflict_description'] = "That's when everything started to unravel."
        
        # Create drama description based on actual story elements
        if key_elements['objects'] and any(word in story_text.lower() for word in ['destroyed', 'ruined', 'lost']):
            object_item = key_elements['objects'][0]
            hooks['drama_description'] = f"The drama of discovering their {object_item} was destroyed was absolutely insane."
        elif 'crypto' in themes:
            hooks['drama_description'] = "The drama of losing their crypto fortune was absolutely insane."
        elif 'money' in themes:
            hooks['drama_description'] = "The drama of losing their fortune was absolutely insane."
        else:
            hooks['drama_description'] = "The drama that unfolded was absolutely insane."
        
        # Create twist and climax descriptions
        if any(word in story_text.lower() for word in ['backup', 'recovered', 'saved']):
            hooks['twist_description'] = "Just when all hope seemed lost..."
            hooks['climax_description'] = "The backup plan that saved everything."
        elif any(word in story_text.lower() for word in ['found', 'discovered', 'uncovered']):
            hooks['twist_description'] = "Just when you think you know what's happening..."
            hooks['climax_description'] = "The discovery that changed everything."
        else:
            hooks['twist_description'] = "Just when you think you know what's happening..."
            hooks['climax_description'] = "The plot twist that changed everything."
        
        hooks['ending_hook'] = "The ending will absolutely blow your mind!"
        
        # Story-specific progression hooks - dynamic based on content
        if 'crypto' in themes:
            hooks['opening_scene'] = f"It all started with {key_elements['characters'][0] if key_elements['characters'] else 'their'} early cryptocurrency success."
            hooks['character_development'] = f"As {key_elements['characters'][0] if key_elements['characters'] else 'their'} fortune grew, their methods became more creative."
        elif 'money' in themes:
            hooks['opening_scene'] = f"It all started with {key_elements['characters'][0] if key_elements['characters'] else 'their'} financial success."
            hooks['character_development'] = f"As {key_elements['characters'][0] if key_elements['characters'] else 'their'} wealth grew, their lifestyle changed."
        elif 'relationship' in themes:
            hooks['opening_scene'] = f"It all started with {key_elements['characters'][0] if key_elements['characters'] else 'their'} perfect relationship."
            hooks['character_development'] = f"As {key_elements['characters'][0] if key_elements['characters'] else 'their'} love grew, things got more complicated."
        else:
            hooks['opening_scene'] = f"It all started with a simple moment."
            hooks['character_development'] = f"As the story progressed, things got more and more intense."
        
        hooks['plot_progression'] = "Every decision led to more dramatic consequences."
        
        if any(word in story_text.lower() for word in ['party', 'event', 'gathering']):
            hooks['rising_action'] = "The tension built as they prepared for the event."
        elif any(word in story_text.lower() for word in ['rain', 'storm', 'weather']):
            hooks['rising_action'] = "The tension built as the weather got worse."
        else:
            hooks['rising_action'] = "The tension kept building and building."
        
        if any(word in story_text.lower() for word in ['backup', 'recovered', 'saved']):
            hooks['complication_description'] = "Just when they thought their plan was foolproof..."
            hooks['tension_build'] = "The stakes got higher as everything seemed lost."
            hooks['resolution_hint'] = "The backup plan that saved everything!"
        else:
            hooks['complication_description'] = "Just when you thought it couldn't get worse..."
            hooks['tension_build'] = "The stakes kept getting higher and higher."
            hooks['resolution_hint'] = "The ending will leave you absolutely speechless!"
        
        # Story-specific setup hooks - dynamic based on themes
        if 'crypto' in themes:
            hooks['story_setup'] = "This story has everything: crypto fortune, unexpected disasters, and recovery plans."
            hooks['character_motivation'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} were motivated by security and success."
            hooks['initial_conflict'] = "The initial problem seemed simple: where to keep their crypto fortune."
        elif 'money' in themes:
            hooks['story_setup'] = "This story has everything: fortune, unexpected events, and recovery plans."
            hooks['character_motivation'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} were motivated by wealth and security."
            hooks['initial_conflict'] = "The initial problem seemed simple: how to protect their fortune."
        elif 'relationship' in themes:
            hooks['story_setup'] = "This story has everything: love, betrayal, and unexpected revelations."
            hooks['character_motivation'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} were motivated by love and trust."
            hooks['initial_conflict'] = "The initial situation seemed perfect, but then..."
        elif 'family' in themes:
            hooks['story_setup'] = "This story has everything: family drama, unexpected events, and resolution."
            hooks['character_motivation'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'They'} were motivated by family and loyalty."
            hooks['initial_conflict'] = "The initial family situation seemed normal, but then..."
        else:
            hooks['story_setup'] = "This story has everything you could possibly want."
            hooks['character_motivation'] = f"{key_elements['characters'][0] if key_elements['characters'] else 'The characters'} are complex and relatable."
            hooks['initial_conflict'] = "The initial situation seemed simple enough."
        
        # Create escalation and surprise elements based on actual story content
        if any(word in story_text.lower() for word in ['party', 'event', 'gathering']) and any(word in story_text.lower() for word in ['rain', 'storm']):
            hooks['escalation_description'] = "But then the party and the weather changed everything."
        elif any(word in story_text.lower() for word in ['party', 'event', 'gathering']):
            hooks['escalation_description'] = "But then the event changed everything."
        elif any(word in story_text.lower() for word in ['rain', 'storm', 'weather']):
            hooks['escalation_description'] = "But then the weather changed everything."
        else:
            hooks['escalation_description'] = "But then things started to escalate quickly."
        
        # Create surprise elements based on actual story events
        surprise_elements = []
        if any(word in story_text.lower() for word in ['rain', 'downpour', 'storm']):
            surprise_elements.append("the weather")
        if any(word in story_text.lower() for word in ['destroyed', 'ruined', 'lost']):
            surprise_elements.append("the destruction")
        if any(word in story_text.lower() for word in ['backup', 'recovered', 'saved']):
            surprise_elements.append("the recovery")
        
        if surprise_elements:
            hooks['surprise_element'] = f"The surprises kept coming: {', '.join(surprise_elements)}."
        else:
            hooks['surprise_element'] = "The surprises kept coming one after another."
        
        # Create dramatic turn based on themes
        if 'crypto' in themes:
            hooks['dramatic_turn'] = "Every turn was more dramatic: from crypto success to disaster to recovery."
        elif 'money' in themes:
            hooks['dramatic_turn'] = "Every turn was more dramatic: from wealth to loss to recovery."
        elif 'relationship' in themes:
            hooks['dramatic_turn'] = "Every turn was more dramatic: from love to betrayal to resolution."
        else:
            hooks['dramatic_turn'] = "Every turn was more dramatic than the last."
        
        # Create final revelation based on story content
        if any(word in story_text.lower() for word in ['backup', 'recovered', 'saved']):
            hooks['final_revelation'] = "The final revelation that they had backed everything up was absolutely shocking."
        elif any(word in story_text.lower() for word in ['found', 'discovered', 'uncovered']):
            hooks['final_revelation'] = "The final revelation that they had discovered the truth was absolutely shocking."
        else:
            hooks['final_revelation'] = "The final revelation was absolutely shocking."
        
        # Create impact description based on themes
        if 'crypto' in themes:
            hooks['impact_description'] = "The impact of this story shows the importance of backup plans."
        elif 'money' in themes:
            hooks['impact_description'] = "The impact of this story shows the importance of financial planning."
        elif 'relationship' in themes:
            hooks['impact_description'] = "The impact of this story shows the importance of trust and communication."
        else:
            hooks['impact_description'] = "The impact of this story will stay with you forever."
            hooks['final_revelation'] = "The final revelation was absolutely shocking."
            hooks['impact_description'] = "The impact of this story will stay with you."
        
        hooks['nostalgic_hook'] = "This story takes us back to a different time."
        hooks['past_situation'] = "The situation seemed so different back then."
        hooks['present_relevance'] = "But now we can see how relevant it still is."
        hooks['comparison_description'] = "The contrast between then and now is striking."
        hooks['lesson_learned'] = "The lessons learned are still valuable today."
        hooks['current_impact'] = "The impact of these events is still felt."
        hooks['reflection_hook'] = "This story makes you reflect on your own life."
        hooks['future_implication'] = "The implications for the future are clear."
        
        hooks['gossip_hook'] = "The gossip about this situation was everywhere."
        hooks['scandal_description'] = "The scandal that rocked everyone involved."
        hooks['character_drama'] = "The drama between the characters was intense."
        hooks['betrayal_description'] = "The betrayal that changed everything."
        hooks['revenge_element'] = "The revenge that was served was cold."
        hooks['justice_description'] = "Justice was served in the most unexpected way."
        hooks['karma_hook'] = "Karma has a way of working itself out."
        
        # Add missing hooks that are referenced in templates
        hooks['situation_hook'] = "The situation was absolutely insane"
        hooks['consequence_hook'] = "the consequences were devastating"
        hooks['problem_hook'] = "The problem seemed impossible to solve"
        hooks['solution_hook'] = "but the solution was brilliant"
        hooks['drama_hook'] = "The drama was absolutely real"
        hooks['outcome_hook'] = "the outcome was shocking"
        hooks['conflict_hook'] = "the conflict was intense"
        hooks['twist_hook'] = "the plot twist was insane"
        
        return hooks
    
    def create_youtube_content(self, themes, story_text, key_elements):
        """Create YouTube title and description with story-specific references"""
        
        # Create hooks based on actual story content
        hooks = self.create_story_hooks(story_text, key_elements, themes)
        
        # YouTube title templates with story-specific hooks
        title_templates = [
            f"The Story That Will Leave You Absolutely Speechless - {hooks['character_hook']}",
            f"You Won't Believe How This Incredible Story Ends - {hooks['action_hook']}",
            f"The Plot Twist Nobody Expected - {hooks['mystery_hook']}",
            f"This Story Is Absolutely Insane - {hooks['drama_hook']}",
            f"The Most Shocking Story You'll Hear Today - {hooks['secret_hook']}",
            f"Wait Until You Hear The Ending - {hooks['climax_hook']}",
            f"This Story Has Everything: Drama, Secrets, Betrayal & More - {hooks['family_hook']}",
            f"The Story That Changed Everything - {hooks['money_hook']}",
            f"You Need To Hear This Story - {hooks['opening_hook']}",
            f"The Most Unbelievable Story Ever Told - {hooks['discovery_hook']}"
        ]
        
        # YouTube description templates with story-specific content
        description_templates = [
            f"""This story is absolutely incredible from start to finish! You won't believe what happens as this wild ride of a story unfolds before your eyes.

{hooks['story_summary']} {hooks['character_intro']} {hooks['situation_description']} {hooks['conflict_description']}

{hooks['drama_description']} {hooks['twist_description']} {hooks['climax_description']} The characters are complex, the situations are intense, and the ending will leave you absolutely speechless.

{hooks['ending_hook']} This is storytelling at its absolute finest - every detail matters and every revelation is more shocking than the last.

What do you think about this incredible story? Let me know your thoughts in the comments below! Don't forget to like and subscribe for more amazing content like this.

#StoryTime #Drama #PlotTwist #Shocking #MustWatch #Incredible #Amazing #Wild #Insane""",
            
            f"""You won't believe how this story unfolds! Every single moment brings something new and unexpected that will keep you completely invested from beginning to end.

{hooks['opening_scene']} {hooks['character_development']} {hooks['plot_progression']} {hooks['rising_action']}

{hooks['complication_description']} {hooks['tension_build']} {hooks['climax_hook']} {hooks['resolution_hint']}

This is the kind of story that keeps you guessing until the very last second. The plot twists are absolutely insane, the drama is real, and the secrets that get exposed will leave you absolutely speechless.

Share your thoughts in the comments below! What did you think about this incredible story? Don't forget to like and subscribe for more amazing content!

#AmazingStory #Unbelievable #Drama #PlotTwist #Incredible #Wild #Insane #MustWatch #StoryTime""",
            
            f"""This story has everything you could possibly want - drama, secrets, betrayal, plot twists, and an ending you'll never forget! From the very beginning, you'll be completely hooked.

{hooks['story_setup']} {hooks['character_motivation']} {hooks['initial_conflict']} {hooks['escalation_description']}

{hooks['surprise_element']} {hooks['dramatic_turn']} {hooks['final_revelation']} {hooks['impact_description']}

Every detail matters, every turn brings something new, and the revelations that come to light will absolutely shock you to your core. This is the kind of story that keeps you on the edge of your seat from start to finish.

What's your take on this incredible story? Comment below and let me know what you thought! Don't forget to like and subscribe for more amazing content like this.

#StoryTime #Drama #Secrets #PlotTwist #MustWatch #Incredible #Amazing #Wild #Insane #Betrayal""",
            
            f"""This story is absolutely wild from start to finish! Every moment brings something new and unexpected that will keep you completely invested in this incredible narrative.

{hooks['nostalgic_hook']} {hooks['past_situation']} {hooks['present_relevance']} {hooks['comparison_description']}

{hooks['lesson_learned']} {hooks['current_impact']} {hooks['reflection_hook']} {hooks['future_implication']}

The plot twists are absolutely insane, the drama is intense, and the secrets that get revealed will absolutely blow your mind. This is the kind of storytelling that will keep you guessing until the very last moment.

What did you think about this incredible story? Let me know in the comments below! Don't forget to like and subscribe for more amazing content like this.

#StoryTime #Drama #PlotTwist #Incredible #Amazing #Wild #Insane #MustWatch #Shocking""",
            
            f"""This story will absolutely shock you to your core! From the very beginning, you'll be completely invested in this incredible narrative that keeps you guessing until the very end.

{hooks['gossip_hook']} {hooks['scandal_description']} {hooks['character_drama']} {hooks['relationship_dynamics']}

{hooks['betrayal_description']} {hooks['revenge_element']} {hooks['justice_description']} {hooks['karma_hook']}

Every turn brings something new and unexpected, every revelation is more shocking than the last, and the ending will absolutely blow your mind. This is storytelling at its absolute finest.

What's your take on this incredible story? Comment below and let me know what you thought! Don't forget to like and subscribe for more amazing content.

#StoryTime #Drama #PlotTwist #Shocking #Incredible #Amazing #Wild #Insane #MustWatch"""
        ]
        
        # Create more relevant content based on actual story structure
        title, description = self.create_relevant_content(story_text, themes, key_elements, title_templates, description_templates, "")
        
        return title, description
    
    def generate_tiktok_hashtags(self, themes, key_elements):
        """Generate TikTok hashtags based on themes and story elements"""
        base_hashtags = ["#fyp", "#foryou", "#viral", "#storytime", "#trending"]
        
        theme_hashtags = {
            'relationship': ["#relationship", "#couple", "#marriage", "#love", "#dating"],
            'family': ["#family", "#kids", "#parenting", "#teenagers", "#familylife"],
            'money': ["#money", "#crypto", "#fortune", "#wealth", "#finance"],
            'secrets': ["#secrets", "#hidden", "#truth", "#exposed", "#revealed"],
            'drama': ["#drama", "#tea", "#gossip", "#scandal", "#exposed"],
            'chaos': ["#chaos", "#messy", "#crazy", "#wild", "#insane"],
            'mystery': ["#mystery", "#suspense", "#thriller", "#plot", "#twist"],
            'technology': ["#phone", "#text", "#socialmedia", "#app", "#tech"]
        }
        
        hashtags = base_hashtags.copy()
        
        for theme in themes:
            if theme in theme_hashtags:
                hashtags.extend(theme_hashtags[theme][:3])  # Add up to 3 hashtags per theme
        
        # Add hashtags based on story elements
        if key_elements['characters']:
            hashtags.append("#characters")
        if key_elements['emotions']:
            hashtags.append("#emotions")
        if key_elements['objects']:
            hashtags.append("#objects")
        
        # Add some random popular hashtags
        popular_hashtags = ["#funny", "#comedy", "#lol", "#omg", "#wtf", "#no", "#yes", "#cap", "#real"]
        hashtags.extend(random.sample(popular_hashtags, 3))
        
        # Limit to reasonable number and format
        hashtags = hashtags[:15]  # Keep it under 15 hashtags
        return " ".join(hashtags)
    
    def display_results(self, title, description):
        """Display the generated title and description"""
        # Clear previous results
        for i in reversed(range(self.results_layout.count())):
            self.results_layout.itemAt(i).widget().setParent(None)
        
        # Title section
        title_frame = QFrame()
        title_frame.setStyleSheet("""
            QFrame {
                border: 2px solid #2196F3;
                border-radius: 8px;
                background-color: #E3F2FD;
                padding: 10px;
                margin: 5px;
            }
        """)
        title_layout = QVBoxLayout(title_frame)
        title_layout.setContentsMargins(10, 10, 10, 10)  # Add padding inside frame
        
        title_header = QLabel("📝 TITLE")
        title_header.setStyleSheet("font-weight: bold; color: #1976D2; font-size: 14px;")
        title_layout.addWidget(title_header)
        
        title_text = QLineEdit()
        title_text.setText(title)
        title_text.setMinimumHeight(40)  # Single line height
        title_text.setStyleSheet("""
            QLineEdit {
                border: 1px solid #BBDEFB;
                border-radius: 4px;
                background-color: white;
                font-size: 16px;
                font-weight: bold;
                padding: 8px;
            }
        """)
        title_layout.addWidget(title_text)
        
        self.results_layout.addWidget(title_frame)
        
        # Description section
        desc_frame = QFrame()
        desc_frame.setStyleSheet("""
            QFrame {
                border: 2px solid #FF9800;
                border-radius: 8px;
                background-color: #FFF3E0;
                padding: 10px;
                margin: 5px;
            }
        """)
        desc_layout = QVBoxLayout(desc_frame)
        desc_layout.setContentsMargins(10, 10, 10, 10)  # Add padding inside frame
        
        desc_header = QLabel("📄 DESCRIPTION")
        desc_header.setStyleSheet("font-weight: bold; color: #F57C00; font-size: 14px;")
        desc_layout.addWidget(desc_header)
        
        desc_text = QTextEdit()
        desc_text.setPlainText(description)
        desc_text.setStyleSheet("""
            QTextEdit {
                border: 1px solid #FFCC80;
                border-radius: 4px;
                background-color: white;
                font-size: 14px;
            }
        """)
        desc_layout.addWidget(desc_text)
        
        # Make description expand to fill available space
        desc_layout.addStretch()
        
        self.results_layout.addWidget(desc_frame)
    
    def show_no_content_message(self):
        """Show message when no story content is available"""
        # Clear previous results
        for i in reversed(range(self.results_layout.count())):
            self.results_layout.itemAt(i).widget().setParent(None)
        
        no_content_label = QLabel("No story content found.\n\nPlease load a story with text content in the middle groups (not the opening/closing screens with spinning VideoStart.png).\n\nThe description generator reads text from the middle groups to create relevant titles and descriptions.")
        no_content_label.setStyleSheet("""
            QLabel {
                color: #666;
                font-size: 16px;
                text-align: center;
                padding: 40px;
            }
        """)
        no_content_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.results_layout.addWidget(no_content_label)
    
    def copy_title(self):
        """Copy title to clipboard"""
        if self.current_title:
            from PyQt6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            clipboard.setText(self.current_title)
            
            # Show feedback
            if hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage("Title copied to clipboard!", 2000)
    
    def copy_description(self):
        """Copy description to clipboard"""
        if self.current_description:
            from PyQt6.QtWidgets import QApplication
            clipboard = QApplication.clipboard()
            clipboard.setText(self.current_description)
            
            # Show feedback
            if hasattr(self.parent, 'status_bar'):
                self.parent.status_bar.showMessage("Description copied to clipboard!", 2000)
    
    def show_story_text(self):
        """Show story text in a dialog for easy copying"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout, QLabel
        
        story_content = self.get_story_content()
        
        if not story_content:
            # Show no content message
            dialog = QDialog(self)
            dialog.setWindowTitle("Story Text")
            dialog.setModal(True)
            dialog.resize(500, 300)
            
            layout = QVBoxLayout(dialog)
            
            no_content_label = QLabel("No story content found.\n\nPlease load a story with text content in the middle groups (not the opening/closing screens with spinning VideoStart.png).")
            no_content_label.setStyleSheet("color: #666; font-size: 14px; text-align: center; padding: 20px;")
            no_content_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(no_content_label)
            
            close_btn = QPushButton("Close")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)
            
            dialog.exec()
            return
        
        # Create dialog with story text
        dialog = QDialog(self)
        dialog.setWindowTitle("Story Text - Copy for Other AI Tools")
        dialog.setModal(True)
        dialog.resize(600, 500)
        
        layout = QVBoxLayout(dialog)
        
        # Header
        header_label = QLabel("📖 Story Text Content")
        header_label.setStyleSheet("font-weight: bold; font-size: 16px; color: #9C27B0; margin-bottom: 10px;")
        layout.addWidget(header_label)
        
        # Story text area
        story_text_edit = QTextEdit()
        story_text = "\n\n".join(story_content)  # Join with double newlines for better readability
        story_text_edit.setPlainText(story_text)
        story_text_edit.setStyleSheet("""
            QTextEdit {
                border: 2px solid #E1BEE7;
                border-radius: 8px;
                background-color: white;
                font-size: 14px;
                font-family: 'Courier New', monospace;
                padding: 10px;
            }
        """)
        layout.addWidget(story_text_edit)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        copy_btn = QPushButton("Copy All Text")
        copy_btn.setStyleSheet("""
            QPushButton {
                background-color: #9C27B0;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7B1FA2;
            }
        """)
        copy_btn.clicked.connect(lambda: self.copy_story_text(story_text))
        button_layout.addWidget(copy_btn)
        
        button_layout.addStretch()
        
        close_btn = QPushButton("Close")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #666;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #555;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
        
        dialog.exec()
    
    def copy_story_text(self, story_text):
        """Copy story text to clipboard"""
        from PyQt6.QtWidgets import QApplication
        clipboard = QApplication.clipboard()
        clipboard.setText(story_text)
        
        # Show feedback
        if hasattr(self.parent, 'status_bar'):
            self.parent.status_bar.showMessage("Story text copied to clipboard!", 2000)
