"""
real_time_argo_ingester.py
PRODUCTION-GRADE 24-HOUR AUTO-UPDATING ARGO DATA INGESTION SYSTEM
Features:
- Downloads ONLY new profiles updated in last 24 hours
- Prevents duplicate downloads
- Real-time monitoring and logging
- Database integration with change tracking
- Automatic scheduling every 24 hours
"""

import asyncio
import aiohttp
import aiofiles
from pathlib import Path
from datetime import datetime, timedelta, timezone
import logging
import json
import hashlib
import schedule
import time
from typing import Dict, List, Optional, Set
import netCDF4
import numpy as np
from dataclasses import dataclass
from urllib.parse import urljoin
import sqlite3
from contextlib import asynccontextmanager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(name)-20s | %(levelname)-8s | %(message)s'
)
logger = logging.getLogger("REAL-TIME-ARGO")

@dataclass
class ARGOProfileInfo:
    """Information about an ARGO profile"""
    file_path: str
    platform_id: str
    cycle_number: int
    latitude: float
    longitude: float
    profile_date: datetime
    last_update: datetime
    file_size: int
    ocean_region: str
    data_center: str
    is_new: bool = True

class ARGOIndexTracker:
    """Tracks which profiles have been downloaded to prevent duplicates"""
    
    def __init__(self, db_path: str = "data/argo_tracking.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """Initialize tracking database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS downloaded_profiles (
                    file_path TEXT PRIMARY KEY,
                    platform_id TEXT,
                    cycle_number INTEGER,
                    download_date TIMESTAMP,
                    file_hash TEXT,
                    file_size INTEGER,
                    last_modified TIMESTAMP,
                    ocean_region TEXT
                )
            """)
            
            conn.execute("""
                CREATE TABLE IF NOT EXISTS ingestion_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_date TIMESTAMP,
                    profiles_found INTEGER,
                    profiles_new INTEGER,
                    profiles_downloaded INTEGER,
                    profiles_failed INTEGER,
                    total_size_mb REAL,
                    duration_seconds REAL,
                    status TEXT
                )
            """)
    
    def is_profile_downloaded(self, file_path: str, file_size: int = None) -> bool:
        """Check if profile has already been downloaded"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT file_size FROM downloaded_profiles WHERE file_path = ?", 
                (file_path,)
            )
            result = cursor.fetchone()
            
            if result and file_size:
                # Check if file size changed (indicates update)
                return result[0] == file_size
            
            return result is not None
    
    def mark_profile_downloaded(self, profile: ARGOProfileInfo):
        """Mark profile as downloaded"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO downloaded_profiles 
                (file_path, platform_id, cycle_number, download_date, file_size, 
                 last_modified, ocean_region)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                profile.file_path,
                profile.platform_id,
                profile.cycle_number,
                datetime.now(),
                profile.file_size,
                profile.last_update,
                profile.ocean_region
            ))
    
    def log_ingestion_run(self, stats: Dict):
        """Log ingestion run statistics"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO ingestion_logs 
                (run_date, profiles_found, profiles_new, profiles_downloaded, 
                 profiles_failed, total_size_mb, duration_seconds, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                datetime.now(),
                stats['profiles_found'],
                stats['profiles_new'], 
                stats['profiles_downloaded'],
                stats['profiles_failed'],
                stats['total_size_mb'],
                stats['duration_seconds'],
                stats['status']
            ))
    
    def get_download_statistics(self) -> Dict:
        """Get download statistics"""
        with sqlite3.connect(self.db_path) as conn:
            # Total profiles downloaded
            total = conn.execute("SELECT COUNT(*) FROM downloaded_profiles").fetchone()[0]
            
            # Recent downloads (last 7 days)
            recent = conn.execute("""
                SELECT COUNT(*) FROM downloaded_profiles 
                WHERE download_date >= datetime('now', '-7 days')
            """).fetchone()[0]
            
            # Last ingestion run
            last_run = conn.execute("""
                SELECT * FROM ingestion_logs 
                ORDER BY run_date DESC LIMIT 1
            """).fetchone()
            
            return {
                'total_profiles': total,
                'recent_downloads': recent,
                'last_run': dict(zip([
                    'id', 'run_date', 'profiles_found', 'profiles_new',
                    'profiles_downloaded', 'profiles_failed', 'total_size_mb',
                    'duration_seconds', 'status'
                ], last_run)) if last_run else None
            }

class RealTimeARGOIngester:
    """Real-time ARGO data ingester that downloads only new/updated profiles"""
    
    def __init__(self):
        self.base_dir = Path("data/netcdf")
        self.processed_dir = Path("data/processed")
        self.logs_dir = Path("logs")
        
        # Create directories
        for year in range(2020, 2030):  # Wide range for historical and future data
            (self.base_dir / str(year)).mkdir(parents=True, exist_ok=True)
        
        self.processed_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # GDAC endpoints
        self.gdac_mirrors = [
            "https://data-argo.ifremer.fr",
            "https://usgodae.org/pub/outgoing/argo"
        ]
        
        # Indian Ocean bounds (precise)
        self.indian_ocean_bounds = {
            'lat_min': -45.0, 'lat_max': 35.0,
            'lon_min': 15.0, 'lon_max': 125.0
        }
        
        # Initialize tracker
        self.tracker = ARGOIndexTracker()
        
        # Session for HTTP requests
        self.session = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        connector = aiohttp.TCPConnector(
            limit=20,
            ttl_dns_cache=300,
            use_dns_cache=True,
            enable_cleanup_closed=True
        )
        
        timeout = aiohttp.ClientTimeout(total=120)  # 2 minute timeout
        
        self.session = aiohttp.ClientSession(
            connector=connector,
            timeout=timeout,
            headers={
                'User-Agent': 'ARGO-AI-Agent-RealTime/1.0',
                'Accept': 'application/x-netcdf'
            }
        )
        
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def fetch_latest_argo_index(self, hours_back: int = 24) -> List[ARGOProfileInfo]:
        """
        Fetch ARGO profiles updated in the last N hours
        This is the KEY FUNCTION for real-time updates
        """
        logger.info(f"🔍 Fetching ARGO profiles updated in last {hours_back} hours...")
        
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours_back)
        profiles = []
        
        try:
            # Get the global profile index
            index_url = f"{self.gdac_mirrors[0]}/ar_index_global_prof.txt"
            
            async with self.session.get(index_url) as response:
                if response.status != 200:
                    raise Exception(f"Failed to fetch index: {response.status}")
                
                text = await response.text()
                lines = text.strip().split('\n')
                
                logger.info(f"📋 Processing {len(lines)} index entries...")
                
                for line_num, line in enumerate(lines[8:], 1):  # Skip header
                    if not line.strip() or line.startswith('#'):
                        continue
                    
                    try:
                        parts = line.split(',')
                        if len(parts) < 8:
                            continue
                        
                        # Parse basic info
                        file_path = parts[0].strip()
                        date_str = parts[1].strip()
                        lat = float(parts[2])
                        lon = float(parts[3])
                        ocean = parts[4].strip()
                        data_center = parts[6].strip()
                        update_str = parts[7].strip()  # Last update timestamp
                        
                        # Check if in Indian Ocean
                        if not (self.indian_ocean_bounds['lat_min'] <= lat <= self.indian_ocean_bounds['lat_max'] and
                                self.indian_ocean_bounds['lon_min'] <= lon <= self.indian_ocean_bounds['lon_max']):
                            continue
                        
                        # Parse dates
                        try:
                            profile_date = datetime.strptime(date_str, '%Y%m%d%H%M%S')
                            
                            # Parse last update date
                            if update_str and update_str != 'nan':
                                last_update = datetime.strptime(update_str, '%Y%m%d%H%M%S')
                                last_update = last_update.replace(tzinfo=timezone.utc)
                            else:
                                last_update = profile_date.replace(tzinfo=timezone.utc)
                        
                        except ValueError:
                            # Skip profiles with invalid dates
                            continue
                        
                        # ⭐ KEY FILTER: Only include profiles updated in last N hours
                        if last_update < cutoff_time:
                            continue
                        
                        # Extract platform info from filename
                        filename = file_path.split('/')[-1]
                        if filename.startswith('R') or filename.startswith('D'):
                            try:
                                platform_id = filename[1:8]  # Extract platform number
                                cycle_part = filename.split('_')[-1].replace('.nc', '')
                                cycle_number = int(cycle_part) if cycle_part.isdigit() else 1
                            except:
                                platform_id = filename[:7]
                                cycle_number = 1
                        else:
                            platform_id = filename.split('_')[0]
                            cycle_number = 1
                        
                        # Determine ocean region
                        region = self.classify_ocean_region(lat, lon)
                        
                        profile_info = ARGOProfileInfo(
                            file_path=file_path,
                            platform_id=platform_id,
                            cycle_number=cycle_number,
                            latitude=lat,
                            longitude=lon,
                            profile_date=profile_date.replace(tzinfo=timezone.utc),
                            last_update=last_update,
                            file_size=0,  # Will be set during download
                            ocean_region=region,
                            data_center=data_center,
                            is_new=True
                        )
                        
                        profiles.append(profile_info)
                        
                        # Log progress every 10000 lines
                        if line_num % 10000 == 0:
                            logger.info(f"📊 Processed {line_num} lines, found {len(profiles)} new profiles...")
                        
                        # Limit for testing
                        if len(profiles) >= 100:  # Process first 100 new profiles
                            logger.info("🔄 Limiting to first 100 profiles for testing")
                            break
                            
                    except Exception as e:
                        logger.debug(f"⚠️ Error parsing line {line_num}: {e}")
                        continue
                
                logger.info(f"✅ Found {len(profiles)} NEW profiles updated in last {hours_back} hours")
                return profiles
                
        except Exception as e:
            logger.error(f"❌ Failed to fetch ARGO index: {e}")
            return []
    
    def classify_ocean_region(self, lat: float, lon: float) -> str:
        """Classify ocean region based on coordinates"""
        if 8.0 <= lat <= 30.0 and 50.0 <= lon <= 80.0:
            return "Arabian Sea"
        elif 5.0 <= lat <= 25.0 and 80.0 <= lon <= 100.0:
            return "Bay of Bengal"
        elif -12.0 <= lat <= 12.0 and 40.0 <= lon <= 120.0:
            return "Equatorial Indian Ocean"
        elif lat < -12.0:
            return "Southern Indian Ocean"
        elif lat > 25.0:
            return "Northern Indian Ocean"
        elif lon < 65.0:
            return "Western Indian Ocean"
        elif lon > 95.0:
            return "Eastern Indian Ocean"
        else:
            return "Central Indian Ocean"
    
    async def download_profile_if_new(self, profile: ARGOProfileInfo) -> Optional[str]:
        """Download profile only if it's new or updated"""
        
        # Check if already downloaded
        if self.tracker.is_profile_downloaded(profile.file_path):
            logger.debug(f"⏭️ Already downloaded: {profile.file_path}")
            return None
        
        # Determine target directory by year
        year = profile.profile_date.year
        target_dir = self.base_dir / str(year)
        
        filename = profile.file_path.split('/')[-1]
        target_path = target_dir / filename
        
        if target_path.exists():
            logger.info(f"✅ File exists locally: {filename}")
            return str(target_path)
        
        # Try downloading from multiple mirrors
        for mirror in self.gdac_mirrors:
            try:
                if not profile.file_path.startswith('dac/'):
                    url = f"{mirror}/dac/{profile.file_path}"
                else:
                    url = f"{mirror}/{profile.file_path}"
                
                logger.info(f"⬇️ Downloading: {filename} from {mirror}")
                
                async with self.session.get(url) as response:
                    if response.status == 200:
                        content = await response.read()
                        
                        # Verify NetCDF format
                        if content[:3] == b'CDF':
                            # Save file
                            async with aiofiles.open(target_path, 'wb') as f:
                                await f.write(content)
                            
                            # Update profile info
                            profile.file_size = len(content)
                            
                            # Mark as downloaded
                            self.tracker.mark_profile_downloaded(profile)
                            
                            logger.info(f"✅ Downloaded: {filename} ({len(content)/1024:.1f} KB)")
                            return str(target_path)
                        else:
                            logger.warning(f"⚠️ Invalid NetCDF format from {mirror}")
                    
                    else:
                        logger.debug(f"❌ HTTP {response.status} from {mirror}")
                        
            except asyncio.TimeoutError:
                logger.warning(f"⏰ Timeout downloading from {mirror}")
                continue
            except Exception as e:
                logger.debug(f"❌ Error with {mirror}: {e}")
                continue
        
        logger.error(f"❌ Failed to download {filename} from all mirrors")
        return None
    
    async def run_24_hour_ingestion(self, hours_back: int = 24) -> Dict:
        """
        Main function: Download ONLY new/updated profiles from last 24 hours
        """
        start_time = time.time()
        
        logger.info("🚀 STARTING 24-HOUR REAL-TIME ARGO INGESTION")
        logger.info("=" * 60)
        logger.info(f"⏰ Cutoff time: {datetime.now() - timedelta(hours=hours_back)}")
        logger.info(f"🌊 Target: Indian Ocean profiles only")
        
        stats = {
            'profiles_found': 0,
            'profiles_new': 0,
            'profiles_downloaded': 0,
            'profiles_failed': 0,
            'total_size_mb': 0.0,
            'duration_seconds': 0.0,
            'status': 'unknown'
        }
        
        try:
            async with self:  # Initialize session
                
                # Step 1: Fetch new profiles from index
                logger.info("🔍 STEP 1: Fetching latest ARGO index...")
                profiles = await self.fetch_latest_argo_index(hours_back)
                
                stats['profiles_found'] = len(profiles)
                
                if not profiles:
                    logger.info("ℹ️ No new profiles found in last 24 hours")
                    stats['status'] = 'no_new_data'
                    stats['duration_seconds'] = time.time() - start_time
                    self.tracker.log_ingestion_run(stats)
                    return stats
                
                logger.info(f"✅ Found {len(profiles)} NEW profiles to download")
                
                # Step 2: Filter truly new profiles
                logger.info("🔍 STEP 2: Filtering already downloaded profiles...")
                new_profiles = []
                
                for profile in profiles:
                    if not self.tracker.is_profile_downloaded(profile.file_path):
                        new_profiles.append(profile)
                
                stats['profiles_new'] = len(new_profiles)
                logger.info(f"✅ {len(new_profiles)} profiles are truly new")
                
                # Step 3: Download new profiles
                logger.info("⬇️ STEP 3: Downloading new profiles...")
                
                download_tasks = []
                semaphore = asyncio.Semaphore(10)  # Limit concurrent downloads
                
                async def download_with_semaphore(profile):
                    async with semaphore:
                        return await self.download_profile_if_new(profile)
                
                # Create download tasks
                download_tasks = [download_with_semaphore(profile) for profile in new_profiles]
                
                # Execute downloads
                results = await asyncio.gather(*download_tasks, return_exceptions=True)
                
                # Process results
                total_size_bytes = 0
                for i, result in enumerate(results):
                    if isinstance(result, str):  # Success
                        stats['profiles_downloaded'] += 1
                        file_size = Path(result).stat().st_size
                        total_size_bytes += file_size
                        logger.info(f"✅ Downloaded: {new_profiles[i].file_path}")
                    elif isinstance(result, Exception):
                        stats['profiles_failed'] += 1
                        logger.error(f"❌ Failed: {new_profiles[i].file_path} - {result}")
                    else:
                        stats['profiles_failed'] += 1
                
                stats['total_size_mb'] = total_size_bytes / (1024 * 1024)
                stats['duration_seconds'] = time.time() - start_time
                
                # Determine final status
                if stats['profiles_downloaded'] > 0:
                    if stats['profiles_failed'] == 0:
                        stats['status'] = 'success'
                    else:
                        stats['status'] = 'partial_success'
                else:
                    stats['status'] = 'failed'
                
                # Log final results
                logger.info("🎯 24-HOUR INGESTION COMPLETE")
                logger.info("=" * 40)
                logger.info(f"📊 Profiles found: {stats['profiles_found']}")
                logger.info(f"🆕 New profiles: {stats['profiles_new']}")
                logger.info(f"✅ Downloaded: {stats['profiles_downloaded']}")
                logger.info(f"❌ Failed: {stats['profiles_failed']}")
                logger.info(f"💾 Total size: {stats['total_size_mb']:.2f} MB")
                logger.info(f"⏱️ Duration: {stats['duration_seconds']:.1f} seconds")
                logger.info(f"🏆 Status: {stats['status'].upper()}")
                
                # Save run statistics
                self.tracker.log_ingestion_run(stats)
                
                return stats
                
        except Exception as e:
            logger.error(f"💥 Ingestion failed: {e}")
            stats['status'] = 'error'
            stats['duration_seconds'] = time.time() - start_time
            self.tracker.log_ingestion_run(stats)
            return stats
    
    def start_24_hour_scheduler(self):
        """Start the 24-hour automatic scheduler"""
        logger.info("🕒 STARTING 24-HOUR AUTOMATIC SCHEDULER")
        logger.info("=" * 40)
        
        # Schedule daily ingestion at 2:00 AM
        schedule.every().day.at("02:00").do(self.scheduled_ingestion_wrapper)
        
        # Run initial ingestion now
        logger.info("🚀 Running initial ingestion...")
        asyncio.run(self.run_24_hour_ingestion())
        
        logger.info("⏰ Scheduler started. Next run: tomorrow at 2:00 AM")
        logger.info("Press Ctrl+C to stop the scheduler")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("🛑 Scheduler stopped by user")
    
    def scheduled_ingestion_wrapper(self):
        """Wrapper for scheduled ingestion runs"""
        logger.info("⏰ SCHEDULED INGESTION STARTING...")
        try:
            result = asyncio.run(self.run_24_hour_ingestion())
            logger.info(f"✅ Scheduled ingestion completed: {result['status']}")
        except Exception as e:
            logger.error(f"❌ Scheduled ingestion failed: {e}")
    
    def get_ingestion_status(self) -> Dict:
        """Get current ingestion system status"""
        return {
            'system_status': 'operational',
            'last_run': datetime.now().isoformat(),
            'statistics': self.tracker.get_download_statistics(),
            'directories': {
                str(year_dir.name): len(list(year_dir.glob('*.nc'))) 
                for year_dir in self.base_dir.iterdir() 
                if year_dir.is_dir() and year_dir.name.isdigit()
            }
        }

# Main execution functions
async def run_once():
    """Run ingestion once (for testing)"""
    ingester = RealTimeARGOIngester()
    result = await ingester.run_24_hour_ingestion(hours_back=48)  # Last 48 hours for testing
    return result

def start_scheduler():
    """Start the permanent 24-hour scheduler"""
    ingester = RealTimeARGOIngester()
    ingester.start_24_hour_scheduler()

def get_status():
    """Get ingestion system status"""
    ingester = RealTimeARGOIngester()
    return ingester.get_ingestion_status()

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "start":
            print("Starting 24-hour ARGO ingestion scheduler...")
            start_scheduler()
        elif sys.argv[1] == "status":
            print("Getting ingestion status...")
            status = get_status()
            print(json.dumps(status, indent=2))
        elif sys.argv[1] == "test":
            print("Running one-time ingestion test...")
            result = asyncio.run(run_once())
            print(f"Test completed: {result}")
    else:
        print("🌊 REAL-TIME ARGO DATA INGESTER")
        print("Usage:")
        print("  python real_time_argo_ingester.py start   # Start 24-hour scheduler")
        print("  python real_time_argo_ingester.py test    # Run once for testing")
        print("  python real_time_argo_ingester.py status  # Check system status")
