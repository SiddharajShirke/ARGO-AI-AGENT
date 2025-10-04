"""
Advanced Multilingual Support for ARGO AI Agent
Handles detection, translation, and localized responses
"""

import asyncio
import logging
from typing import Dict, Optional, Tuple
import json
import time

logger = logging.getLogger(__name__)

class MultilingualProcessor:
    """
    Advanced multilingual processing with translation and localization
    """
    
    def __init__(self):
        self.translator = None
        self.supported_languages = {
            'en': 'English',
            'hi': 'हिंदी (Hindi)',
            'bn': 'বাংলা (Bengali)', 
            'ta': 'தமிழ் (Tamil)',
            'auto': 'Auto-detect'
        }
        
        # Oceanographic term translations
        self.term_translations = {
            'temperature': {
                'hi': 'तापमान',
                'bn': 'তাপমাত্রা',
                'ta': 'வெப்பநிலை'
            },
            'salinity': {
                'hi': 'लवणता',
                'bn': 'লবণাক্ততা',
                'ta': 'உப்புத்தன্মை'
            },
            'depth': {
                'hi': 'गहराई',
                'bn': 'গভীরতা',
                'ta': 'ஆழം'
            },
            'ocean': {
                'hi': 'महासागर',
                'bn': 'মহাসাগর',
                'ta': 'கடல்'
            },
            'profile': {
                'hi': 'प्रोफ़ाइल',
                'bn': 'প্রোফাইল',
                'ta': 'விவரம்'
            }
        }
        
        # Regional name translations
        self.region_translations = {
            'arabian_sea': {
                'hi': 'अरब सागर',
                'bn': 'আরব সাগর',
                'ta': 'அரபிக்கடல்'
            },
            'bay_of_bengal': {
                'hi': 'बंगाल की खाड़ी',
                'bn': 'বঙ্গোপসাগর',
                'ta': 'வங்காள விரিகুடா'
            },
            'indian_ocean': {
                'hi': 'हिंद महासागर',
                'bn': 'ভারত মহাসাগর',
                'ta': 'இந்திய பெருங்கடல்'
            }
        }
    
    async def initialize(self):
        """Initialize translation services"""
        try:
            # Try Google Translate first
            await self._init_google_translate()
            
            # Fallback to other services
            if not self.translator:
                await self._init_offline_translate()
            
            logger.info(f"✅ Multilingual processor initialized")
            
        except Exception as e:
            logger.error(f"❌ Multilingual initialization failed: {e}")
            # Continue with basic support
    
    async def _init_google_translate(self):
        """Initialize Google Translate"""
        try:
            from googletrans import Translator
            self.translator = Translator()
            
            # Test translation
            test_result = self.translator.translate("hello", dest='hi')
            if test_result.text:
                logger.info("✅ Google Translate initialized")
            else:
                self.translator = None
                
        except Exception as e:
            logger.warning("[WARNING] Google Translate initialization failed: {e}")
            self.translator = None
    
    async def _init_offline_translate(self):
        """Initialize offline translation (fallback)"""
        try:
            # Could integrate with local translation models
            logger.info("[FALLBACK] Using offline translation fallback")
            
        except Exception as e:
            logger.warning(f"⚠️ Offline translation initialization failed: {e}")
    
    async def detect_language(self, text: str) -> str:
        """Detect language of input text"""
        
        # Rule-based detection for Indian languages
        if self._contains_devanagari(text):
            return 'hi'
        elif self._contains_bengali(text):
            return 'bn' 
        elif self._contains_tamil(text):
            return 'ta'
        
        # Try Google Translate detection
        if self.translator:
            try:
                detected = self.translator.detect(text)
                if detected.confidence > 0.8:
                    return detected.lang
            except Exception as e:
                logger.warning(f"Language detection failed: {e}")
        
        # Default to English
        return 'en'
    
    def _contains_devanagari(self, text: str) -> bool:
        """Check if text contains Devanagari script (Hindi)"""
        return any('\u0900' <= char <= '\u097F' for char in text)
    
    def _contains_bengali(self, text: str) -> bool:
        """Check if text contains Bengali script"""
        return any('\u0980' <= char <= '\u09FF' for char in text)
    
    def _contains_tamil(self, text: str) -> bool:
        """Check if text contains Tamil script"""
        return any('\u0B80' <= char <= '\u0BFF' for char in text)
    
    async def translate_text(self, text: str, target_language: str, source_language: str = 'auto') -> str:
        """Translate text to target language"""
        
        # Skip translation if same language
        if source_language == target_language or target_language == 'en':
            return text
        
        try:
            if self.translator:
                result = self.translator.translate(
                    text, 
                    src=source_language, 
                    dest=target_language
                )
                return result.text
            else:
                # Fallback to dictionary-based translation for key terms
                return self._dictionary_translate(text, target_language)
                
        except Exception as e:
            logger.error(f"Translation failed: {e}")
            return text  # Return original if translation fails
    
    def _dictionary_translate(self, text: str, target_language: str) -> str:
        """Dictionary-based translation for oceanographic terms"""
        
        translated_text = text
        
        # Translate oceanographic terms
        for english_term, translations in self.term_translations.items():
            if english_term in text.lower() and target_language in translations:
                translated_text = translated_text.replace(
                    english_term, 
                    f"{english_term} ({translations[target_language]})"
                )
        
        # Translate region names
        for region_key, translations in self.region_translations.items():
            region_name = region_key.replace('_', ' ').title()
            if region_name in text and target_language in translations:
                translated_text = translated_text.replace(
                    region_name,
                    f"{region_name} ({translations[target_language]})"
                )
        
        return translated_text
    
    async def localize_response(self, response: str, language: str, context: Dict) -> str:
        """Localize response with cultural and linguistic adaptations"""
        
        if language == 'en':
            return response
        
        try:
            # Add language-specific formatting
            localized_response = await self._format_for_language(response, language)
            
            # Add cultural context if needed
            localized_response = self._add_cultural_context(localized_response, language, context)
            
            return localized_response
            
        except Exception as e:
            logger.error(f"Localization failed: {e}")
            return response
    
    async def _format_for_language(self, text: str, language: str) -> str:
        """Format text according to language conventions"""
        
        if language == 'hi':
            # Add Devanagari numerals option
            text = self._add_number_formatting(text, 'hi')
            
        elif language == 'bn':
            # Add Bengali formatting
            text = self._add_number_formatting(text, 'bn')
            
        elif language == 'ta':
            # Add Tamil formatting
            text = self._add_number_formatting(text, 'ta')
        
        return text
    
    def _add_number_formatting(self, text: str, language: str) -> str:
        """Add localized number formatting"""
        # Implementation would add native numerals alongside Arabic numerals
        # For now, keep Arabic numerals for scientific consistency
        return text
    
    def _add_cultural_context(self, text: str, language: str, context: Dict) -> str:
        """Add culturally relevant context"""
        
        # Add region-specific context
        if context.get('region') == 'bay_of_bengal':
            if language in ['hi', 'bn']:
                text += "\n\n(बंगाल की खाड़ी/বঙ্গোপসাগর একটি গুরুত্বপূর্ণ সমুদ্র অঞ্চল)"
        
        return text
    
    def get_language_name(self, language_code: str) -> str:
        """Get display name for language code"""
        return self.supported_languages.get(language_code, language_code)
    
    def is_supported(self, language_code: str) -> bool:
        """Check if language is supported"""
        return language_code in self.supported_languages

# Global instance
multilingual_processor = MultilingualProcessor()

async def detect_and_translate(text: str, target_lang: str = 'en') -> Tuple[str, str]:
    """
    Detect language and translate text
    Returns: (detected_language, translated_text)
    """
    if not multilingual_processor.translator:
        await multilingual_processor.initialize()
    
    detected_lang = await multilingual_processor.detect_language(text)
    translated_text = await multilingual_processor.translate_text(text, target_lang, detected_lang)
    
    return detected_lang, translated_text

async def localize_oceanographic_response(response: str, language: str, context: Dict = None) -> str:
    """Localize oceanographic response for specific language"""
    if not multilingual_processor.translator:
        await multilingual_processor.initialize()
    
    return await multilingual_processor.localize_response(response, language, context or {})
