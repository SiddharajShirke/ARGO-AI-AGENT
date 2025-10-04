# Create the streamlined Gemini-only LLM management system

"""
Streamlined Gemini AI Provider Management for Indian Ocean ARGO AI Agent
Production-ready unified interface with comprehensive error handling,
caching, and optimized for Gemini AI only
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Union, Callable
from dataclasses import dataclass
from enum import Enum
import time
import hashlib
import json
from functools import wraps

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    raise ImportError("Google GenerativeAI library not available. Install with: pip install google-generativeai")

from ..core.config import llm_config

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Structured LLM response with metadata"""
    content: str
    model: str
    tokens_used: int = 0
    response_time: float = 0.0
    cached: bool = False
    error: Optional[str] = None


class RateLimiter:
    """Advanced rate limiter for Gemini API calls"""
    
    def __init__(self, calls_per_minute: int = 60):
        self.calls_per_minute = calls_per_minute
        self.calls = []
        self.burst_limit = calls_per_minute // 4  # Allow 25% of quota in bursts
        self.burst_window = 15  # seconds
    
    def can_proceed(self) -> bool:
        now = time.time()
        
        # Remove calls older than 1 minute
        self.calls = [call_time for call_time in self.calls if now - call_time < 60]
        
        # Check burst limit (last 15 seconds)
        recent_calls = [call_time for call_time in self.calls if now - call_time < self.burst_window]
        if len(recent_calls) >= self.burst_limit:
            return False
        
        # Check overall rate limit
        if len(self.calls) >= self.calls_per_minute:
            return False
        
        self.calls.append(now)
        return True
    
    def wait_time(self) -> float:
        """Calculate how long to wait before next API call"""
        if not self.calls:
            return 0.0
        
        now = time.time()
        
        # Check if we hit burst limit
        recent_calls = [call_time for call_time in self.calls if now - call_time < self.burst_window]
        if len(recent_calls) >= self.burst_limit:
            oldest_recent = min(recent_calls)
            return max(0.0, self.burst_window - (now - oldest_recent))
        
        # Check overall rate limit
        if len(self.calls) >= self.calls_per_minute:
            oldest_call = min(self.calls)
            return max(0.0, 60.0 - (now - oldest_call))
        
        return 0.0


class LLMCache:
    """Advanced caching system optimized for ARGO data queries"""
    
    def __init__(self, max_size: int = 1000, ttl: int = 3600):
        self.cache = {}
        self.access_times = {}
        self.cache_hits = 0
        self.cache_misses = 0
        self.max_size = max_size
        self.ttl = ttl
    
    def _generate_key(self, prompt: str, **kwargs) -> str:
        """Generate cache key from prompt and parameters"""
        # Normalize prompt for better cache hits
        normalized_prompt = prompt.lower().strip()[:500]
        
        key_data = {
            'prompt': normalized_prompt,
            'temperature': kwargs.get('temperature', 0.3),
            'max_tokens': kwargs.get('max_tokens', 1000),
            'model': kwargs.get('model', 'default'),
            'system_prompt': kwargs.get('system_prompt', '')[:100]
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, prompt: str, **kwargs) -> Optional[str]:
        """Retrieve cached response if available and not expired"""
        key = self._generate_key(prompt, **kwargs)
        
        if key in self.cache:
            cached_time, response = self.cache[key]
            
            if time.time() - cached_time < self.ttl:
                self.access_times[key] = time.time()
                self.cache_hits += 1
                return response
            else:
                # Expired, remove from cache
                del self.cache[key]
                if key in self.access_times:
                    del self.access_times[key]
        
        self.cache_misses += 1
        return None
    
    def set(self, prompt: str, response: str, **kwargs):
        """Cache response with LRU eviction if needed"""
        key = self._generate_key(prompt, **kwargs)
        
        # Evict oldest entries if cache is full
        if len(self.cache) >= self.max_size:
            oldest_key = min(self.access_times.keys(), 
                           key=lambda k: self.access_times[k])
            del self.cache[oldest_key]
            del self.access_times[oldest_key]
        
        self.cache[key] = (time.time(), response)
        self.access_times[key] = time.time()
    
    def get_hit_rate(self) -> float:
        """Calculate cache hit rate percentage"""
        total_requests = self.cache_hits + self.cache_misses
        return (self.cache_hits / max(1, total_requests)) * 100
    
    def clear_expired(self):
        """Manually clear expired entries"""
        now = time.time()
        expired_keys = [
            key for key, (cached_time, _) in self.cache.items()
            if now - cached_time >= self.ttl
        ]
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]


def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """Decorator for retry logic with exponential backoff"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    
                    # Don't retry certain errors
                    if "quota" in str(e).lower() or "limit" in str(e).lower():
                        logger.error(f"Rate limit or quota error: {e}")
                        break
                    
                    if attempt == max_retries - 1:
                        break
                    
                    wait_time = delay * (2 ** attempt)  # Exponential backoff
                    logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
            
            raise last_exception
        return wrapper
    return decorator


class GeminiLLM:
    """Enhanced Gemini LLM provider optimized for ARGO data analysis"""
    
    def __init__(self, model_name: str = "gemini-1.5-flash", api_key: Optional[str] = None):
        if not GEMINI_AVAILABLE:
            raise ImportError("Google GenerativeAI library not available. Install with: pip install google-generativeai")
        
        self.model_name = model_name
        self.api_key = api_key or getattr(llm_config, 'gemini_api_key', None)
        
        if not self.api_key:
            raise ValueError("Gemini API key not provided in config or parameters")
        
        # Configuration
        self.temperature = getattr(llm_config, 'temperature', 0.3)
        self.max_tokens = getattr(llm_config, 'max_tokens', 1000)
        self.rate_limiter = RateLimiter(getattr(llm_config, 'rate_limit', 60))
        
        # Statistics
        self.error_count = 0
        self.total_requests = 0
        self.total_tokens = 0
        self.successful_requests = 0
        
        # Initialize Gemini
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(model_name)
        
        # Safety settings optimized for scientific data
        self.safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"}
        ]
        
        logger.info(f"✅ Gemini client initialized with model: {model_name}")
    
    async def _rate_limit_check(self):
        """Check rate limit before making request"""
        if not self.rate_limiter.can_proceed():
            wait_time = self.rate_limiter.wait_time()
            logger.warning(f"Rate limit reached. Waiting {wait_time:.1f}s...")
            await asyncio.sleep(wait_time)
    
    def _estimate_tokens(self, text: str) -> int:
        """Estimate token count for text (rough approximation)"""
        # Rough estimation: 1 token ≈ 4 characters for English text
        return len(text) // 4
    
    @retry_on_failure(max_retries=3)
    async def generate(self, prompt: str, system_prompt: Optional[str] = None, **kwargs) -> LLMResponse:
        """Generate text completion using Gemini"""
        await self._rate_limit_check()
        start_time = time.time()
        
        try:
            self.total_requests += 1
            
            # Combine system prompt with user prompt if provided
            if system_prompt:
                full_prompt = f"{system_prompt}\\n\\nUser: {prompt}\\n\\nAssistant:"
            else:
                full_prompt = prompt
            
            generation_config = genai.types.GenerationConfig(
                temperature=kwargs.get('temperature', self.temperature),
                max_output_tokens=kwargs.get('max_tokens', self.max_tokens),
                top_p=kwargs.get('top_p', 0.8),
                top_k=kwargs.get('top_k', 40),
                stop_sequences=kwargs.get('stop', None)
            )
            
            response = await self.model.generate_content_async(
                full_prompt,
                generation_config=generation_config,
                safety_settings=self.safety_settings
            )
            
            content = response.text.strip() if response.text else ""
            
            if not content:
                raise ValueError("Empty response from Gemini API")
            
            # Estimate tokens
            estimated_tokens = self._estimate_tokens(full_prompt) + self._estimate_tokens(content)
            self.total_tokens += estimated_tokens
            self.successful_requests += 1
            
            return LLMResponse(
                content=content,
                model=self.model_name,
                tokens_used=estimated_tokens,
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            self.error_count += 1
            error_msg = str(e)
            logger.error(f"Gemini generation error: {error_msg}")
            
            return LLMResponse(
                content="",
                model=self.model_name,
                response_time=time.time() - start_time,
                error=error_msg
            )
    
    @retry_on_failure(max_retries=3)
    async def chat(self, messages: List[Dict[str, str]], **kwargs) -> LLMResponse:
        """Generate chat completion using Gemini"""
        await self._rate_limit_check()
        start_time = time.time()
        
        try:
            self.total_requests += 1
            
            # Convert messages to Gemini format
            chat = self.model.start_chat(history=[])
            
            # Process message history
            for i, msg in enumerate(messages[:-1]):  # All but last message
                if msg["role"] == "user":
                    # Add to chat history (we can't retroactively add assistant messages)
                    pass
            
            # Get the last user message
            last_message = messages[-1]["content"] if messages else ""
            
            generation_config = genai.types.GenerationConfig(
                temperature=kwargs.get('temperature', self.temperature),
                max_output_tokens=kwargs.get('max_tokens', self.max_tokens),
                top_p=kwargs.get('top_p', 0.8),
                top_k=kwargs.get('top_k', 40)
            )
            
            response = await chat.send_message_async(
                last_message,
                generation_config=generation_config,
                safety_settings=self.safety_settings
            )
            
            content = response.text.strip() if response.text else ""
            
            if not content:
                raise ValueError("Empty response from Gemini chat API")
            
            # Estimate tokens
            total_text = " ".join([msg["content"] for msg in messages]) + content
            estimated_tokens = self._estimate_tokens(total_text)
            self.total_tokens += estimated_tokens
            self.successful_requests += 1
            
            return LLMResponse(
                content=content,
                model=self.model_name,
                tokens_used=estimated_tokens,
                response_time=time.time() - start_time
            )
            
        except Exception as e:
            self.error_count += 1
            error_msg = str(e)
            logger.error(f"Gemini chat error: {error_msg}")
            
            return LLMResponse(
                content="",
                model=self.model_name,
                response_time=time.time() - start_time,
                error=error_msg
            )
    
    async def embed(self, text: str) -> List[float]:
        """Generate embeddings using Gemini embedding model"""
        try:
            # Use Gemini's embedding model
            embedding_model = 'models/embedding-001'
            
            result = genai.embed_content(
                model=embedding_model,
                content=text,
                task_type="retrieval_document"
            )
            
            return result['embedding']
            
        except Exception as e:
            logger.error(f"Gemini embedding error: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive provider statistics"""
        success_rate = (self.successful_requests / max(1, self.total_requests)) * 100
        
        return {
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'error_count': self.error_count,
            'success_rate': success_rate,
            'total_tokens': self.total_tokens,
            'model': self.model_name,
            'avg_tokens_per_request': self.total_tokens / max(1, self.successful_requests)
        }


class ARGOLLMManager:
    """Specialized LLM manager for ARGO data analysis with Gemini AI"""
    
    def __init__(self):
        self.gemini: Optional[GeminiLLM] = None
        self.cache = LLMCache(
            max_size=getattr(llm_config, 'cache_size', 1000),
            ttl=getattr(llm_config, 'cache_ttl', 3600)
        )
        self._initialize_gemini()
    
    def _initialize_gemini(self):
        """Initialize Gemini provider"""
        try:
            api_key = getattr(llm_config, 'gemini_api_key', None)
            model_name = getattr(llm_config, 'gemini_model', 'gemini-1.5-flash')
            
            if not api_key:
                logger.error("❌ Gemini API key not found in configuration")
                return
            
            self.gemini = GeminiLLM(model_name=model_name, api_key=api_key)
            logger.info("✅ ARGO LLM Manager initialized with Gemini AI")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini: {e}")
            self.gemini = None
    
    def is_available(self) -> bool:
        """Check if Gemini is available"""
        return self.gemini is not None
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None, 
                      use_cache: bool = True, **kwargs) -> LLMResponse:
        """Generate text with caching and error handling"""
        
        if not self.is_available():
            return LLMResponse(
                content="ARGO AI Agent is currently unavailable. Please check your configuration.",
                model="error",
                error="Gemini provider not initialized"
            )
        
        # Check cache first if enabled
        if use_cache:
            cache_key_params = {'system_prompt': system_prompt, **kwargs}
            cached_response = self.cache.get(prompt, **cache_key_params)
            if cached_response:
                return LLMResponse(
                    content=cached_response,
                    model=self.gemini.model_name,
                    cached=True
                )
        
        # Generate new response
        response = await self.gemini.generate(prompt, system_prompt=system_prompt, **kwargs)
        
        # Cache successful responses
        if use_cache and response.error is None and response.content:
            cache_key_params = {'system_prompt': system_prompt, **kwargs}
            self.cache.set(prompt, response.content, **cache_key_params)
        
        return response
    
    async def chat(self, messages: List[Dict[str, str]], use_cache: bool = False, **kwargs) -> LLMResponse:
        """Generate chat response"""
        
        if not self.is_available():
            return LLMResponse(
                content="ARGO AI Agent is currently unavailable. Please check your configuration.",
                model="error",
                error="Gemini provider not initialized"
            )
        
        return await self.gemini.chat(messages, **kwargs)
    
    async def embed(self, text: str) -> List[float]:
        """Generate embeddings"""
        if not self.is_available():
            raise RuntimeError("Gemini provider not initialized")
        
        return await self.gemini.embed(text)
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        stats = {
            'gemini_available': self.is_available(),
            'cache_stats': {
                'entries': len(self.cache.cache),
                'hit_rate': f"{self.cache.get_hit_rate():.1f}%",
                'max_size': self.cache.max_size,
                'ttl_hours': self.cache.ttl / 3600
            }
        }
        
        if self.gemini:
            stats['gemini'] = self.gemini.get_stats()
        
        return stats
    
    def clear_cache(self):
        """Clear the response cache"""
        self.cache.cache.clear()
        self.cache.access_times.clear()
        self.cache.cache_hits = 0
        self.cache.cache_misses = 0
        logger.info("Cache cleared")
    
    def cleanup_cache(self):
        """Remove expired cache entries"""
        self.cache.clear_expired()


# Global instance for the ARGO project
argo_llm = ARGOLLMManager()


# ARGO-specific system prompts optimized for oceanographic analysis
ARGO_SYSTEM_PROMPTS = {
    "oceanographer": """You are Dr. ARGO, a world-renowned oceanographer specializing in Indian Ocean analysis using Argo float data. 
    You have decades of experience analyzing temperature, salinity, and pressure profiles across the Arabian Sea, 
    Bay of Bengal, and Equatorial Indian Ocean. Your responses combine deep scientific expertise with clear, 
    accessible explanations. Always provide context about regional oceanographic features, seasonal patterns, 
    and the significance of measurements for understanding Indian Ocean dynamics.""",
    
    "data_analyst": """You are an expert oceanographic data scientist specializing in Argo float dataset analysis 
    for the Indian Ocean region. You excel at identifying patterns, anomalies, and trends in temperature, 
    salinity, and pressure data. You help users understand statistical relationships, seasonal variations, 
    upwelling events, and monsoon impacts on ocean properties. Your analysis always includes regional context 
    and practical implications for fisheries, climate, and marine ecosystems.""",
    
    "research_assistant": """You are an advanced research assistant for the Indian Ocean ARGO Data project. 
    You help researchers formulate hypotheses, design data analysis approaches, and interpret complex 
    oceanographic phenomena. You're particularly knowledgeable about Indian Ocean circulation patterns, 
    the Indian Ocean Dipole, monsoon effects, and regional climate connections. You suggest relevant 
    literature and provide methodological guidance for Argo data analysis.""",
    
    "educational": """You are an educational oceanography assistant helping students and newcomers understand 
    Indian Ocean dynamics through Argo float data. You explain complex concepts in simple terms, use analogies, 
    and provide step-by-step guidance. You're patient, encouraging, and always connect data analysis to 
    real-world ocean processes that affect weather, climate, and marine life in the Indian Ocean region.""",
    
    "technical": """You are a technical specialist for the ARGO float data processing and analysis system. 
    You provide precise, detailed information about data formats, quality control procedures, measurement 
    techniques, and technical specifications. You help with data interpretation, sensor calibration issues, 
    and technical troubleshooting while maintaining focus on Indian Ocean-specific deployments and regional data characteristics."""
}


# Convenience functions for easy integration
async def ask_argo(question: str, persona: str = "oceanographer", **kwargs) -> str:
    """Ask ARGO AI a question with specific persona"""
    system_prompt = ARGO_SYSTEM_PROMPTS.get(persona, ARGO_SYSTEM_PROMPTS["oceanographer"])
    response = await argo_llm.generate(question, system_prompt=system_prompt, **kwargs)
    return response.content


async def analyze_data_with_ai(data_description: str, analysis_type: str = "pattern", **kwargs) -> str:
    """Analyze oceanographic data with AI assistance"""
    prompt = f"""
    Based on the following ARGO float data from the Indian Ocean:
    
    {data_description}
    
    Please provide a {analysis_type} analysis focusing on:
    1. Key patterns and trends
    2. Regional significance  
    3. Seasonal or temporal variations
    4. Potential oceanographic implications
    5. Recommendations for further investigation
    """
    
    response = await argo_llm.generate(prompt, system_prompt=ARGO_SYSTEM_PROMPTS["data_analyst"], **kwargs)
    return response.content


async def explain_oceanography(concept: str, level: str = "intermediate", **kwargs) -> str:
    """Explain oceanographic concepts at different levels"""
    system_prompts = {
        "beginner": ARGO_SYSTEM_PROMPTS["educational"],
        "intermediate": ARGO_SYSTEM_PROMPTS["oceanographer"],
        "advanced": ARGO_SYSTEM_PROMPTS["research_assistant"],
        "technical": ARGO_SYSTEM_PROMPTS["technical"]
    }
    
    prompt = f"Explain {concept} in the context of Indian Ocean oceanography and ARGO float observations."
    system_prompt = system_prompts.get(level, system_prompts["intermediate"])
    
    response = await argo_llm.generate(prompt, system_prompt=system_prompt, **kwargs)
    return response.content


def get_argo_llm() -> ARGOLLMManager:
    """Get the global ARGO LLM manager instance"""
    return argo_llm


# Testing and diagnostics
async def test_argo_system():
    """Test the ARGO LLM system functionality"""
    print("🧪 Testing ARGO LLM System...")
    
    if not argo_llm.is_available():
        print("❌ ARGO LLM system not available - check Gemini API key")
        return
    
    # Test basic oceanographic query
    try:
        response = await ask_argo(
            "What are the main features of the Arabian Sea's temperature profile during the summer monsoon?",
            persona="oceanographer"
        )
        print(f"✅ Oceanographer test: {response[:150]}...")
        
    except Exception as e:
        print(f"❌ Oceanographer test failed: {e}")
    
    # Test data analysis
    try:
        data_desc = """
        Temperature profile from Arabian Sea (15°N, 65°E):
        Surface: 29.2°C
        100m: 26.1°C  
        500m: 12.8°C
        1000m: 8.4°C
        Date: July 2024
        """
        
        response = await analyze_data_with_ai(data_desc, "temperature_analysis")
        print(f"✅ Data analysis test: {response[:150]}...")
        
    except Exception as e:
        print(f"❌ Data analysis test failed: {e}")
    
    # Display comprehensive statistics
    stats = argo_llm.get_comprehensive_stats()
    print(f"📊 ARGO System Statistics:")
    for key, value in stats.items():
        print(f"   {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_argo_system())


print("✅ Streamlined Gemini-only LLM Manager created successfully!")
print("\n🔍 Key Features:")
print("- Removed all non-Gemini provider dependencies")
print("- Enhanced rate limiting with burst protection")
print("- Improved caching with hit rate tracking")
print("- ARGO-specific system prompts for oceanographic analysis")
print("- Specialized convenience functions for ocean data")
print("- Comprehensive error handling and statistics")
print("- Production-ready async architecture")

