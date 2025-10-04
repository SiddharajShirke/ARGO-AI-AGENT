"""
app/core/vector_db.py - PRODUCTION-READY DOCKER-COMPATIBLE VECTOR DATABASE
🐳 Docker ChromaDB integration with HTTP client and persistent storage
🧠 Gemini AI embeddings for ARGO profiles with semantic search capabilities
🔧 Production-grade error handling, connection management, and performance monitoring
🏆 Competition-ready with comprehensive analytics and health monitoring
"""

import asyncio
import logging
import time
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Union
from contextlib import asynccontextmanager
import uuid

# HTTP client for Docker ChromaDB
import aiohttp
import requests

# Import settings and Gemini
from app.core.config import settings
import google.generativeai as genai

logger = logging.getLogger("ARGO-VECTOR-DB")

# ==================== DOCKER-COMPATIBLE CHROMADB CLIENT ====================

class DockerChromaClient:
    """
    🐳 Docker-compatible ChromaDB HTTP client
    Supports both sync and async operations for different use cases
    """
    
    def __init__(self, host: str = None, port: int = None):
        self.host = host or settings.CHROMA_HOST
        self.port = port or settings.CHROMA_PORT
        self.base_url = f"http://{self.host}:{self.port}"
        
        # Session for sync requests
        self.session = requests.Session()
        self.session.timeout = 30
        
        # Async session (initialized when needed)
        self.async_session = None
        
        # Connection state
        self._last_heartbeat = None
        self._connection_failures = 0
        
        logger.info(f"🐳 Docker ChromaDB client initialized: {self.base_url}")
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self._initialize_async_session()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self._cleanup_async_session()
    
    async def _initialize_async_session(self):
        """Initialize async HTTP session"""
        connector = aiohttp.TCPConnector(
            limit=20,
            ttl_dns_cache=300,
            use_dns_cache=True
        )
        
        timeout = aiohttp.ClientTimeout(total=30)
        
        self.async_session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={'Content-Type': 'application/json'}
        )
    
    async def _cleanup_async_session(self):
        """Cleanup async HTTP session"""
        if self.async_session:
            await self.async_session.close()
            self.async_session = None
    
    def heartbeat(self) -> bool:
        """Check ChromaDB server health (sync)"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/heartbeat", timeout=5)
            
            if response.status_code == 200:
                self._last_heartbeat = datetime.utcnow()
                self._connection_failures = 0
                return True
            else:
                self._connection_failures += 1
                return False
                
        except Exception as e:
            self._connection_failures += 1
            logger.error(f"❌ ChromaDB heartbeat failed: {e}")
            return False
    
    async def async_heartbeat(self) -> bool:
        """Check ChromaDB server health (async)"""
        try:
            if not self.async_session:
                await self._initialize_async_session()
            
            async with self.async_session.get(f"{self.base_url}/api/v1/heartbeat") as response:
                if response.status == 200:
                    self._last_heartbeat = datetime.utcnow()
                    self._connection_failures = 0
                    return True
                else:
                    self._connection_failures += 1
                    return False
                    
        except Exception as e:
            self._connection_failures += 1
            logger.error(f"❌ Async ChromaDB heartbeat failed: {e}")
            return False
    
    def get_version(self) -> Optional[str]:
        """Get ChromaDB server version"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/version", timeout=5)
            if response.status_code == 200:
                return response.json().get("version", "unknown")
        except Exception as e:
            logger.error(f"❌ Failed to get ChromaDB version: {e}")
        return None
    
    def list_collections(self) -> List[Dict[str, Any]]:
        """List all collections"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/collections", timeout=10)
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"❌ Failed to list collections: {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Error listing collections: {e}")
        return []
    
    def get_collection(self, name: str) -> Optional[Dict[str, Any]]:
        """Get collection by name"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/collections/{name}", timeout=10)
            if response.status_code == 200:
                return response.json()
            elif response.status_code == 404:
                return None  # Collection doesn't exist
            else:
                logger.error(f"❌ Error getting collection {name}: {response.status_code}")
        except Exception as e:
            logger.error(f"❌ Error getting collection {name}: {e}")
        return None
    
    def create_collection(self, name: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """Create collection if it doesn't exist"""
        # Check if collection already exists
        existing = self.get_collection(name)
        if existing:
            logger.info(f"✅ Collection already exists: {name}")
            return True
        
        try:
            data = {
                "name": name,
                "metadata": metadata or {
                    "description": f"ARGO profiles collection: {name}",
                    "created_at": datetime.utcnow().isoformat(),
                    "collection_type": "argo_oceanographic_data"
                }
            }
            
            response = self.session.post(
                f"{self.base_url}/api/v1/collections",
                json=data,
                timeout=15
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"✅ Collection created successfully: {name}")
                return True
            else:
                logger.error(f"❌ Failed to create collection {name}: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error creating collection {name}: {e}")
            return False
    
    def add_documents(self, collection_name: str, documents: List[str], 
                     metadatas: Optional[List[Dict[str, Any]]] = None,
                     ids: Optional[List[str]] = None,
                     embeddings: Optional[List[List[float]]] = None) -> bool:
        """Add documents to collection with optional embeddings"""
        try:
            # Validate collection exists
            if not self.get_collection(collection_name):
                logger.error(f"❌ Collection {collection_name} does not exist")
                return False
            
            # Prepare data
            data = {
                "documents": documents,
                "metadatas": metadatas or [{} for _ in documents],
                "ids": ids or [f"doc_{uuid.uuid4().hex[:8]}" for _ in documents]
            }
            
            # Add embeddings if provided
            if embeddings:
                data["embeddings"] = embeddings
            
            response = self.session.post(
                f"{self.base_url}/api/v1/collections/{collection_name}/add",
                json=data,
                timeout=60  # Longer timeout for embedding operations
            )
            
            if response.status_code in [200, 201]:
                logger.info(f"✅ Added {len(documents)} documents to {collection_name}")
                return True
            else:
                logger.error(f"❌ Failed to add documents: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error adding documents to {collection_name}: {e}")
            return False
    
    def query_collection(self, collection_name: str, query_texts: List[str], 
                        n_results: int = 10, 
                        where: Optional[Dict[str, Any]] = None,
                        include: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """Query collection for similar documents"""
        try:
            data = {
                "query_texts": query_texts,
                "n_results": n_results
            }
            
            if where:
                data["where"] = where
            
            if include:
                data["include"] = include
            else:
                data["include"] = ["metadatas", "documents", "distances"]
            
            response = self.session.post(
                f"{self.base_url}/api/v1/collections/{collection_name}/query",
                json=data,
                timeout=30
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.error(f"❌ Query failed: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error querying collection {collection_name}: {e}")
            return None
    
    def get_collection_count(self, collection_name: str) -> int:
        """Get number of documents in collection"""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/collections/{collection_name}/count")
            if response.status_code == 200:
                return response.json().get("count", 0)
        except Exception as e:
            logger.error(f"❌ Error getting collection count: {e}")
        return 0
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete collection"""
        try:
            response = self.session.delete(f"{self.base_url}/api/v1/collections/{collection_name}")
            if response.status_code in [200, 204]:
                logger.info(f"✅ Collection deleted: {collection_name}")
                return True
            else:
                logger.error(f"❌ Failed to delete collection: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Error deleting collection {collection_name}: {e}")
            return False

# ==================== GEMINI AI EMBEDDINGS MANAGER ====================

class GeminiEmbeddingsManager:
    """
    🧠 Gemini AI embeddings manager for ARGO profiles
    Handles text processing and embedding generation with batching
    """
    
    def __init__(self):
        self.client = None
        self.model_name = settings.EMBEDDING_MODEL_NAME
        self.batch_size = settings.EMBEDDING_BATCH_SIZE
        self.embedding_dimension = settings.EMBEDDING_DIMENSION
        
        # Performance tracking
        self._embeddings_generated = 0
        self._total_embedding_time = 0.0
        self._last_embedding_time = None
        
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Gemini client"""
        try:
            if settings.GEMINI_API_KEY:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.client = genai
                logger.info("✅ Gemini embeddings client initialized")
            else:
                logger.error("❌ GEMINI_API_KEY not configured")
                self.client = None
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini client: {e}")
            self.client = None
    
    def is_available(self) -> bool:
        """Check if Gemini embeddings are available"""
        return self.client is not None
    
    async def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts with batching"""
        if not self.client:
            raise RuntimeError("Gemini client not initialized")
        
        embeddings = []
        start_time = time.time()
        
        try:
            # Process in batches to respect API limits
            for i in range(0, len(texts), self.batch_size):
                batch = texts[i:i + self.batch_size]
                
                # Generate embeddings for batch
                batch_embeddings = []
                for text in batch:
                    try:
                        response = self.client.embed_content(
                            model=f"models/{self.model_name}",
                            content=text,
                            task_type="retrieval_document"
                        )
                        batch_embeddings.append(response['embedding'])
                        self._embeddings_generated += 1
                        
                    except Exception as e:
                        logger.error(f"❌ Failed to generate embedding for text: {e}")
                        # Use zero vector as fallback
                        batch_embeddings.append([0.0] * self.embedding_dimension)
                
                embeddings.extend(batch_embeddings)
                
                # Rate limiting between batches
                if i + self.batch_size < len(texts):
                    await asyncio.sleep(0.5)  # 500ms delay between batches
            
            processing_time = time.time() - start_time
            self._total_embedding_time += processing_time
            self._last_embedding_time = datetime.utcnow()
            
            logger.info(f"✅ Generated {len(embeddings)} embeddings in {processing_time:.2f}s")
            return embeddings
            
        except Exception as e:
            logger.error(f"❌ Batch embedding generation failed: {e}")
            raise
    
    def create_profile_text(self, profile: Dict[str, Any]) -> str:
        """Create rich text representation of ARGO profile for embedding"""
        
        # Extract key information
        float_id = profile.get('float_id', 'unknown')
        cycle_number = profile.get('cycle_number', 0)
        latitude = profile.get('latitude', 0.0)
        longitude = profile.get('longitude', 0.0)
        profile_date = profile.get('profile_date', 'unknown')
        ocean_region = profile.get('ocean_region', 'Indian Ocean')
        
        # Surface conditions
        surface_temp = profile.get('surface_temperature', 'N/A')
        surface_sal = profile.get('surface_salinity', 'N/A')
        max_depth = profile.get('max_depth', 'N/A')
        
        # Quality metrics
        quality_score = profile.get('quality_score', 0.0)
        data_completeness = profile.get('profile_completeness', 0.0)
        
        # Regional characteristics
        regional_chars = profile.get('regional_characteristics', '')
        seasonal_context = profile.get('seasonal_context', '')
        
        # Build comprehensive text representation
        profile_text = f"""
ARGO Ocean Profile {float_id} Cycle {cycle_number}

LOCATION & TIME:
- Position: {latitude:.3f}°N, {longitude:.3f}°E
- Ocean Region: {ocean_region}
- Profile Date: {profile_date}

OCEANOGRAPHIC CONDITIONS:
- Surface Temperature: {surface_temp}°C
- Surface Salinity: {surface_sal} PSU
- Maximum Depth: {max_depth} meters

DATA QUALITY:
- Quality Score: {quality_score:.2f}/1.0
- Data Completeness: {data_completeness:.1%}

REGIONAL CONTEXT:
{regional_chars}

SEASONAL CONTEXT:
{seasonal_context}

SCIENTIFIC KEYWORDS:
oceanographic profile, ARGO float, {ocean_region.lower()}, seawater temperature, 
salinity, ocean density, water column structure, marine observations, 
ocean monitoring, climate research, Indian Ocean oceanography
        """.strip()
        
        return profile_text
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get embedding performance statistics"""
        avg_time = (
            self._total_embedding_time / self._embeddings_generated 
            if self._embeddings_generated > 0 else 0
        )
        
        return {
            "embeddings_generated": self._embeddings_generated,
            "total_processing_time": self._total_embedding_time,
            "average_time_per_embedding": avg_time,
            "last_embedding_time": self._last_embedding_time.isoformat() if self._last_embedding_time else None,
            "batch_size": self.batch_size,
            "embedding_dimension": self.embedding_dimension
        }

# ==================== PRODUCTION VECTOR DATABASE MANAGER ====================

class ProductionVectorDBManager:
    """
    🏆 Production-ready vector database manager
    Integrates Docker ChromaDB with Gemini AI embeddings for ARGO profiles
    """
    
    def __init__(self):
        self.chroma_client = DockerChromaClient()
        self.embeddings_manager = GeminiEmbeddingsManager()
        self.collection_name = settings.COLLECTION_NAME
        
        # Performance tracking
        self._documents_added = 0
        self._queries_executed = 0
        self._last_operation_time = None
        
        # Health status
        self._last_health_check = None
        self._consecutive_failures = 0
        
        logger.info("🏆 Production Vector DB Manager initialized")
    
    async def initialize(self) -> bool:
        """Initialize vector database and ensure collections exist"""
        try:
            # Check ChromaDB connection
            if not self.chroma_client.heartbeat():
                logger.error("❌ ChromaDB not accessible during initialization")
                return False
            
            # Create main collection
            if not self.chroma_client.create_collection(
                self.collection_name,
                metadata={
                    "description": "ARGO oceanographic profiles with Gemini embeddings",
                    "embedding_model": self.embeddings_manager.model_name,
                    "embedding_dimension": self.embeddings_manager.embedding_dimension,
                    "collection_type": "argo_profiles",
                    "created_at": datetime.utcnow().isoformat()
                }
            ):
                logger.error(f"❌ Failed to create collection: {self.collection_name}")
                return False
            
            # Verify Gemini embeddings
            if not self.embeddings_manager.is_available():
                logger.warning("⚠️ Gemini embeddings not available")
            
            logger.info("✅ Vector database initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Vector database initialization failed: {e}")
            return False
    
    async def add_profiles(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Add ARGO profiles to vector database with embeddings"""
        start_time = time.time()
        
        result = {
            "profiles_processed": len(profiles),
            "profiles_added": 0,
            "embeddings_generated": 0,
            "processing_time_seconds": 0.0,
            "errors": [],
            "success": False
        }
        
        try:
            if not profiles:
                result["success"] = True
                return result
            
            # Create text representations
            documents = []
            metadatas = []
            ids = []
            
            for profile in profiles:
                try:
                    # Generate profile text
                    profile_text = self.embeddings_manager.create_profile_text(profile)
                    documents.append(profile_text)
                    
                    # Create metadata
                    metadata = {
                        "profile_id": str(profile.get('id', '')),
                        "float_id": profile.get('float_id', ''),
                        "cycle_number": profile.get('cycle_number', 0),
                        "latitude": profile.get('latitude', 0.0),
                        "longitude": profile.get('longitude', 0.0),
                        "ocean_region": profile.get('ocean_region', ''),
                        "profile_date": str(profile.get('profile_date', '')),
                        "quality_score": profile.get('quality_score', 0.0),
                        "surface_temperature": profile.get('surface_temperature'),
                        "surface_salinity": profile.get('surface_salinity'),
                        "max_depth": profile.get('max_depth'),
                        "data_mode": profile.get('data_mode', 'R'),
                        "embedding_generated": True,
                        "added_at": datetime.utcnow().isoformat()
                    }
                    metadatas.append(metadata)
                    
                    # Create unique ID
                    profile_id = f"{profile.get('float_id', 'unknown')}_{profile.get('cycle_number', 0)}"
                    ids.append(profile_id)
                    
                except Exception as e:
                    result["errors"].append(f"Error processing profile: {e}")
                    continue
            
            if not documents:
                result["errors"].append("No valid documents to process")
                return result
            
            # Generate embeddings using Gemini
            embeddings = None
            if self.embeddings_manager.is_available():
                try:
                    embeddings = await self.embeddings_manager.generate_embeddings(documents)
                    result["embeddings_generated"] = len(embeddings)
                except Exception as e:
                    result["errors"].append(f"Embedding generation failed: {e}")
                    # Continue without embeddings - ChromaDB can generate them server-side
            
            # Add to ChromaDB
            if self.chroma_client.add_documents(
                collection_name=self.collection_name,
                documents=documents,
                metadatas=metadatas,
                ids=ids,
                embeddings=embeddings
            ):
                result["profiles_added"] = len(documents)
                result["success"] = True
                self._documents_added += len(documents)
                
                logger.info(f"✅ Added {len(documents)} profiles to vector database")
            else:
                result["errors"].append("Failed to add documents to ChromaDB")
            
        except Exception as e:
            result["errors"].append(f"Add profiles failed: {e}")
            logger.error(f"❌ Add profiles failed: {e}")
        
        result["processing_time_seconds"] = time.time() - start_time
        self._last_operation_time = datetime.utcnow()
        
        return result
    
    async def search_profiles(self, query: str, n_results: int = 10, 
                            filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Search for similar profiles using semantic search"""
        try:
            self._queries_executed += 1
            
            # Prepare query
            query_result = self.chroma_client.query_collection(
                collection_name=self.collection_name,
                query_texts=[query],
                n_results=n_results,
                where=filters,
                include=["metadatas", "documents", "distances"]
            )
            
            if not query_result:
                return []
            
            # Process results
            results = []
            metadatas = query_result.get("metadatas", [[]])[0]
            documents = query_result.get("documents", [[]])[0]
            distances = query_result.get("distances", [[]])[0]
            
            for i, metadata in enumerate(metadatas):
                result = {
                    "metadata": metadata,
                    "document": documents[i] if i < len(documents) else "",
                    "similarity_score": 1.0 - distances[i] if i < len(distances) else 0.0,
                    "distance": distances[i] if i < len(distances) else 1.0
                }
                results.append(result)
            
            logger.info(f"✅ Search completed: {len(results)} results for query '{query[:50]}...'")
            return results
            
        except Exception as e:
            logger.error(f"❌ Search failed: {e}")
            return []
    
    def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check of vector database system"""
        health_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "chromadb_connected": False,
            "collection_exists": False,
            "embeddings_available": False,
            "collection_count": 0,
            "performance_stats": {},
            "errors": []
        }
        
        try:
            # ChromaDB connection
            health_data["chromadb_connected"] = self.chroma_client.heartbeat()
            
            if health_data["chromadb_connected"]:
                # Collection status
                collection_info = self.chroma_client.get_collection(self.collection_name)
                health_data["collection_exists"] = collection_info is not None
                
                if health_data["collection_exists"]:
                    health_data["collection_count"] = self.chroma_client.get_collection_count(self.collection_name)
                
                # ChromaDB version
                health_data["chromadb_version"] = self.chroma_client.get_version()
                
                # Connection info
                health_data["connection_info"] = {
                    "host": self.chroma_client.host,
                    "port": self.chroma_client.port,
                    "base_url": self.chroma_client.base_url,
                    "last_heartbeat": self.chroma_client._last_heartbeat.isoformat() if self.chroma_client._last_heartbeat else None,
                    "connection_failures": self.chroma_client._connection_failures
                }
            
            # Embeddings status
            health_data["embeddings_available"] = self.embeddings_manager.is_available()
            
            if health_data["embeddings_available"]:
                health_data["embeddings_stats"] = self.embeddings_manager.get_performance_stats()
            
            # Performance statistics
            health_data["performance_stats"] = {
                "documents_added": self._documents_added,
                "queries_executed": self._queries_executed,
                "last_operation": self._last_operation_time.isoformat() if self._last_operation_time else None
            }
            
            # Overall health determination
            if health_data["chromadb_connected"] and health_data["collection_exists"]:
                health_data["overall_status"] = "healthy"
                self._consecutive_failures = 0
            else:
                health_data["overall_status"] = "degraded"
                self._consecutive_failures += 1
                
        except Exception as e:
            health_data["errors"].append(str(e))
            health_data["overall_status"] = "failed"
            self._consecutive_failures += 1
            logger.error(f"❌ Vector DB health check failed: {e}")
        
        self._last_health_check = datetime.utcnow()
        return health_data
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """Get detailed collection statistics"""
        try:
            collection_info = self.chroma_client.get_collection(self.collection_name)
            if not collection_info:
                return {"error": "Collection not found"}
            
            # Query recent documents for analysis
            recent_query = self.chroma_client.query_collection(
                collection_name=self.collection_name,
                query_texts=["ARGO profile oceanographic data"],
                n_results=100,
                include=["metadatas"]
            )
            
            stats = {
                "collection_name": self.collection_name,
                "total_documents": self.chroma_client.get_collection_count(self.collection_name),
                "collection_info": collection_info,
                "recent_documents_analyzed": 0,
                "regional_distribution": {},
                "quality_distribution": {"high": 0, "medium": 0, "low": 0},
                "data_mode_distribution": {}
            }
            
            if recent_query and "metadatas" in recent_query:
                metadatas = recent_query["metadatas"][0] if recent_query["metadatas"] else []
                stats["recent_documents_analyzed"] = len(metadatas)
                
                # Analyze metadata
                for metadata in metadatas:
                    # Regional distribution
                    region = metadata.get("ocean_region", "Unknown")
                    stats["regional_distribution"][region] = stats["regional_distribution"].get(region, 0) + 1
                    
                    # Quality distribution
                    quality = float(metadata.get("quality_score", 0))
                    if quality >= 0.8:
                        stats["quality_distribution"]["high"] += 1
                    elif quality >= 0.5:
                        stats["quality_distribution"]["medium"] += 1
                    else:
                        stats["quality_distribution"]["low"] += 1
                    
                    # Data mode distribution
                    data_mode = metadata.get("data_mode", "Unknown")
                    stats["data_mode_distribution"][data_mode] = stats["data_mode_distribution"].get(data_mode, 0) + 1
            
            return stats
            
        except Exception as e:
            logger.error(f"❌ Collection stats failed: {e}")
            return {"error": str(e)}
    
    async def reset_collection(self) -> bool:
        """Reset collection (delete and recreate)"""
        try:
            logger.warning(f"⚠️ Resetting collection: {self.collection_name}")
            
            # Delete existing collection
            self.chroma_client.delete_collection(self.collection_name)
            
            # Recreate collection
            success = await self.initialize()
            
            if success:
                # Reset counters
                self._documents_added = 0
                self._queries_executed = 0
                logger.info(f"✅ Collection reset successfully: {self.collection_name}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Collection reset failed: {e}")
            return False

# ==================== GLOBAL INSTANCES & UTILITY FUNCTIONS ====================

# Global vector database manager instance
vector_db = ProductionVectorDBManager()

async def initialize_vector_db() -> bool:
    """Initialize vector database system"""
    return await vector_db.initialize()

def check_vector_db_connection() -> bool:
    """Check vector database connection"""
    return vector_db.chroma_client.heartbeat()

async def add_profiles_to_vector_db(profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Add profiles to vector database"""
    return await vector_db.add_profiles(profiles)

async def search_vector_db(query: str, n_results: int = 10, 
                          filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Search vector database"""
    return await vector_db.search_profiles(query, n_results, filters)

def get_vector_db_health() -> Dict[str, Any]:
    """Get vector database health status"""
    return vector_db.health_check()

def get_vector_db_stats() -> Dict[str, Any]:
    """Get vector database statistics"""
    return vector_db.get_collection_stats()

# Legacy compatibility
def get_collection():
    """Legacy compatibility - return collection-like interface"""
    class CollectionInterface:
        def add(self, embeddings=None, metadatas=None, documents=None, ids=None):
            # This is a sync wrapper - in production, use async methods
            return vector_db.chroma_client.add_documents(
                collection_name=vector_db.collection_name,
                documents=documents or [],
                metadatas=metadatas or [],
                ids=ids or [],
                embeddings=embeddings
            )
        
        def query(self, query_texts, n_results=10, where=None):
            return vector_db.chroma_client.query_collection(
                collection_name=vector_db.collection_name,
                query_texts=query_texts,
                n_results=n_results,
                where=where
            )
    
    return CollectionInterface()

# ==================== INITIALIZATION ====================

logger.info("🧠 Production Vector Database module loaded")
logger.info(f"🐳 ChromaDB: {settings.CHROMA_HOST}:{settings.CHROMA_PORT}")
logger.info(f"🤖 Embeddings: {settings.EMBEDDING_PROVIDER} ({settings.EMBEDDING_DIMENSION}D)")
logger.info(f"📚 Collection: {settings.COLLECTION_NAME}")
logger.info("✅ Vector database infrastructure ready")
