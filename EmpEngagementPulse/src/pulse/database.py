"""Database operations for Employee Engagement Pulse using local MongoDB."""

import os
from typing import Dict, Any, List, Optional
from datetime import datetime
from pymongo import MongoClient, UpdateOne
from pymongo.collection import Collection
from pymongo.database import Database
import logging

from .settings import settings

logger = logging.getLogger(__name__)


class PulseDatabase:
    """Database manager for Employee Engagement Pulse."""
    
    def __init__(self):
        """Initialize database connection to local MongoDB."""
        self.client: Optional[MongoClient] = None
        self.db: Optional[Database] = None
        self.messages: Optional[Collection] = None
        self.daily_agg: Optional[Collection] = None
        self.weekly_agg: Optional[Collection] = None
        self.emoji_lexicon: Optional[Collection] = None
    
    def connect(self) -> bool:
        """Connect to local MongoDB and initialize collections."""
        try:
            # Connect to local MongoDB
            self.client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
            
            # Test connection
            self.client.server_info()
            
            # Get database
            self.db = self.client[settings.MONGO_DB]
            
            # Initialize collections
            self.messages = self.db["messages"]
            self.daily_agg = self.db["daily_agg"]
            self.weekly_agg = self.db["weekly_agg"]
            self.emoji_lexicon = self.db["emoji_lexicon"]
            
            # Create indexes for better performance
            self._create_indexes()
            
            # Initialize emoji lexicon
            self._init_emoji_lexicon()
            
            logger.info(f"Connected to MongoDB: {settings.MONGODB_URI}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            return False
    
    def _create_indexes(self):
        """Create database indexes for better query performance."""
        if not self.messages:
            return
            
        # Index for messages collection
        self.messages.create_index("timestamp")
        self.messages.create_index("user_id")
        self.messages.create_index("channel")
        
        # Index for aggregations
        self.daily_agg.create_index([("date", 1), ("channel", 1)])
        self.weekly_agg.create_index([("week_start", 1), ("channel", 1)])
    
    def _init_emoji_lexicon(self):
        """Initialize basic emoji sentiment lexicon."""
        if not self.emoji_lexicon:
            return
            
        # Basic emoji sentiment mapping
        emoji_data = [
            {"emoji": "+1", "sentiment": 0.6, "name": "thumbs_up"},
            {"emoji": "thumbsup", "sentiment": 0.6, "name": "thumbs_up"},
            {"emoji": "tada", "sentiment": 0.8, "name": "celebration"},
            {"emoji": "smile", "sentiment": 0.7, "name": "happy"},
            {"emoji": "grinning", "sentiment": 0.7, "name": "happy"},
            {"emoji": "heart", "sentiment": 0.8, "name": "love"},
            {"emoji": "fire", "sentiment": 0.6, "name": "excited"},
            {"emoji": "neutral_face", "sentiment": 0.0, "name": "neutral"},
            {"emoji": "thinking_face", "sentiment": -0.1, "name": "confused"},
            {"emoji": "confused", "sentiment": -0.2, "name": "confused"},
            {"emoji": "cry", "sentiment": -0.8, "name": "sad"},
            {"emoji": "sob", "sentiment": -0.8, "name": "very_sad"},
            {"emoji": "angry", "sentiment": -0.9, "name": "angry"},
            {"emoji": "rage", "sentiment": -0.9, "name": "very_angry"},
            {"emoji": "frowning", "sentiment": -0.6, "name": "unhappy"},
            {"emoji": "disappointed", "sentiment": -0.5, "name": "disappointed"},
        ]
        
        # Insert emoji lexicon (update if exists)
        operations = []
        for emoji_doc in emoji_data:
            operations.append(
                UpdateOne(
                    {"emoji": emoji_doc["emoji"]},
                    {"$set": emoji_doc},
                    upsert=True
                )
            )
        
        if operations:
            self.emoji_lexicon.bulk_write(operations)
            logger.info(f"Initialized emoji lexicon with {len(emoji_data)} entries")
    
    def insert_message(self, message: Dict[str, Any]) -> bool:
        """Insert or update a message in the database."""
        if not self.messages:
            return False
            
        try:
            # Add timestamp if not present
            if "timestamp" not in message:
                message["timestamp"] = datetime.utcnow()
            
            # Upsert message
            result = self.messages.update_one(
                {"_id": message.get("_id", message.get("message_id"))},
                {"$set": message},
                upsert=True
            )
            
            return True
        except Exception as e:
            logger.error(f"Failed to insert message: {e}")
            return False
    
    def get_messages(self, limit: int = 100, channel: Optional[str] = None) -> List[Dict[str, Any]]:
        """Retrieve messages from the database."""
        if not self.messages:
            return []
        
        try:
            query = {}
            if channel:
                query["channel"] = channel
            
            cursor = self.messages.find(query).sort("timestamp", -1).limit(limit)
            return list(cursor)
        except Exception as e:
            logger.error(f"Failed to get messages: {e}")
            return []
    
    def get_emoji_sentiment(self, emoji: str) -> float:
        """Get sentiment score for an emoji."""
        if not self.emoji_lexicon:
            return 0.0
        
        try:
            result = self.emoji_lexicon.find_one({"emoji": emoji})
            return result.get("sentiment", 0.0) if result else 0.0
        except Exception as e:
            logger.error(f"Failed to get emoji sentiment: {e}")
            return 0.0
    
    def insert_daily_agg(self, agg_data: Dict[str, Any]) -> bool:
        """Insert daily aggregation data."""
        if not self.daily_agg:
            return False
            
        try:
            result = self.daily_agg.update_one(
                {
                    "date": agg_data["date"],
                    "channel": agg_data["channel"]
                },
                {"$set": agg_data},
                upsert=True
            )
            return True
        except Exception as e:
            logger.error(f"Failed to insert daily aggregation: {e}")
            return False
    
    def get_daily_agg(self, days: int = 30, channel: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get daily aggregation data."""
        if not self.daily_agg:
            return []
        
        try:
            query = {}
            if channel:
                query["channel"] = channel
            
            cursor = self.daily_agg.find(query).sort("date", -1).limit(days)
            return list(cursor)
        except Exception as e:
            logger.error(f"Failed to get daily aggregation: {e}")
            return []
    
    def close(self):
        """Close database connection."""
        if self.client:
            self.client.close()
            logger.info("MongoDB connection closed")


# Global database instance
db = PulseDatabase()