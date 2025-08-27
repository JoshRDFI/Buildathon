"""Synthetic Slack message generator for demo purposes.

Generates exactly 40 messages (4 people × 10 messages each) with realistic
sentiment patterns for testing the Employee Engagement Pulse system.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


class SyntheticDataGenerator:
    """Generate synthetic Slack messages for demo purposes."""
    
    def __init__(self):
        """Initialize the synthetic data generator."""
        self.personas = {
            "U001": {
                "name": "Alex Chen",
                "role": "Optimistic Team Lead",
                "sentiment_bias": 0.6,  # Tends toward positive
                "channels": ["#engineering", "#general", "#standup"]
            },
            "U002": {
                "name": "Morgan Rodriguez", 
                "role": "Stressed Developer",
                "sentiment_bias": -0.4,  # Tends toward negative
                "channels": ["#engineering", "#incidents", "#general"]
            },
            "U003": {
                "name": "Jordan Kim",
                "role": "Neutral Contributor",
                "sentiment_bias": 0.0,  # Balanced
                "channels": ["#engineering", "#general", "#standup"]
            },
            "U004": {
                "name": "Casey Johnson",
                "role": "Enthusiastic Junior",
                "sentiment_bias": 0.5,  # Quite positive
                "channels": ["#engineering", "#general", "#random"]
            }
        }
        
        self.channels = ["#engineering", "#general", "#standup", "#incidents", "#random"]
        
        # Message templates by sentiment
        self.positive_messages = [
            "Great job on the release! 🎉",
            "Thanks for the help with that bug fix!",
            "Excited about this new feature we're building",
            "The deployment went smoothly today 👍",
            "Love working with this team!",
            "Just shipped a major improvement",
            "Code review was super helpful, thanks!",
            "Happy Friday everyone! 🌟",
            "Awesome work on the optimization",
            "This sprint is going really well"
        ]
        
        self.negative_messages = [
            "Struggling with this integration bug 😞",
            "Deadline is getting really tight",
            "This is more complex than expected",
            "Having issues with the test environment",
            "Blocked on this API issue",
            "The build keeps failing",
            "Feeling overwhelmed with the workload",
            "This legacy code is frustrating",
            "Can't seem to reproduce this bug",
            "Working late again tonight"
        ]
        
        self.neutral_messages = [
            "Stand-up meeting in 10 minutes",
            "Code review ready for main branch",
            "Updated the documentation",
            "Meeting notes are in the shared folder",
            "Deployed to staging environment",
            "Created ticket for the new feature",
            "Database backup completed",
            "Updated dependencies in package.json",
            "Merged PR #1234",
            "Environment variables updated"
        ]
        
        self.reactions_pool = [
            {"name": "+1", "count": random.randint(1, 3)},
            {"name": "thumbsup", "count": random.randint(1, 2)},
            {"name": "heart", "count": random.randint(1, 4)},
            {"name": "fire", "count": random.randint(1, 2)},
            {"name": "smile", "count": random.randint(1, 3)},
            {"name": "thinking_face", "count": 1},
            {"name": "eyes", "count": random.randint(1, 2)},
        ]
        
        self.negative_reactions = [
            {"name": "confused", "count": 1},
            {"name": "frowning", "count": 1},
            {"name": "cry", "count": 1},
        ]
    
    def _select_message_by_sentiment(self, sentiment_bias: float) -> tuple[str, str]:
        """Select a message based on sentiment bias."""
        # Add some randomness to the bias
        actual_sentiment = sentiment_bias + random.uniform(-0.3, 0.3)
        
        if actual_sentiment > 0.2:
            message = random.choice(self.positive_messages)
            sentiment_type = "positive"
        elif actual_sentiment < -0.2:
            message = random.choice(self.negative_messages)
            sentiment_type = "negative"
        else:
            message = random.choice(self.neutral_messages)
            sentiment_type = "neutral"
        
        return message, sentiment_type
    
    def _generate_reactions(self, sentiment_type: str) -> List[Dict[str, Any]]:
        """Generate realistic reactions based on message sentiment."""
        if random.random() > 0.7:  # 30% chance of no reactions
            return []
        
        if sentiment_type == "positive":
            # Positive messages get more positive reactions
            num_reactions = random.randint(1, 3)
            reactions = random.sample(self.reactions_pool, min(num_reactions, len(self.reactions_pool)))
        elif sentiment_type == "negative":
            # Negative messages might get supportive or concerned reactions
            if random.random() > 0.5:
                reactions = random.sample(self.negative_reactions, 1)
            else:
                reactions = [{"name": "heart", "count": 1}]  # Supportive reaction
        else:
            # Neutral messages get fewer, simpler reactions
            if random.random() > 0.8:
                reactions = [{"name": "+1", "count": 1}]
            else:
                reactions = []
        
        return reactions
    
    def _generate_timestamp(self, base_date: datetime, hour_bias: int = 10) -> datetime:
        """Generate a realistic timestamp during work hours."""
        # Add random minutes and hours around the base time
        random_hours = random.randint(8, 18)  # Business hours
        random_minutes = random.randint(0, 59)
        
        return base_date.replace(hour=random_hours, minute=random_minutes, second=0, microsecond=0)
    
    def generate_messages(self) -> List[Dict[str, Any]]:
        """Generate exactly 40 synthetic messages (4 people × 10 messages each)."""
        messages = []
        base_date = datetime.now() - timedelta(days=7)  # Start from a week ago
        
        message_id = 1
        
        for user_id, persona in self.personas.items():
            logger.info(f"Generating 10 messages for {persona['name']} ({persona['role']})")
            
            for i in range(10):  # Exactly 10 messages per person
                # Generate timestamp (spread over the week)
                days_offset = i * 0.7  # Spread messages across ~7 days
                message_date = base_date + timedelta(days=days_offset)
                timestamp = self._generate_timestamp(message_date)
                
                # Select message and sentiment
                message_text, sentiment_type = self._select_message_by_sentiment(persona["sentiment_bias"])
                
                # Select channel
                channel = random.choice(persona["channels"])
                
                # Generate reactions
                reactions = self._generate_reactions(sentiment_type)
                
                # Create message document
                message_doc = {
                    "_id": f"{channel}:{timestamp.timestamp()}",
                    "message_id": f"msg_{message_id:03d}",
                    "user_id": user_id,
                    "user_name": persona["name"],
                    "user_role": persona["role"],
                    "channel": channel,
                    "text": message_text,
                    "timestamp": timestamp,
                    "reactions": reactions,
                    "sentiment_type": sentiment_type,  # For validation
                    "expected_sentiment": persona["sentiment_bias"],  # For testing
                    "is_synthetic": True
                }
                
                messages.append(message_doc)
                message_id += 1
        
        # Sort messages by timestamp
        messages.sort(key=lambda x: x["timestamp"])
        
        logger.info(f"Generated {len(messages)} synthetic messages")
        return messages
    
    def get_personas_info(self) -> Dict[str, Dict[str, Any]]:
        """Return information about the personas for display."""
        return self.personas
    
    def get_statistics(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate statistics about the generated messages."""
        if not messages:
            return {}
        
        # Count by sentiment type
        sentiment_counts = {"positive": 0, "negative": 0, "neutral": 0}
        user_counts = {}
        channel_counts = {}
        total_reactions = 0
        
        for msg in messages:
            sentiment_counts[msg["sentiment_type"]] += 1
            
            user_id = msg["user_id"]
            user_counts[user_id] = user_counts.get(user_id, 0) + 1
            
            channel = msg["channel"]
            channel_counts[channel] = channel_counts.get(channel, 0) + 1
            
            total_reactions += len(msg.get("reactions", []))
        
        return {
            "total_messages": len(messages),
            "sentiment_distribution": sentiment_counts,
            "messages_per_user": user_counts,
            "messages_per_channel": channel_counts,
            "total_reactions": total_reactions,
            "time_span": {
                "start": min(msg["timestamp"] for msg in messages).isoformat(),
                "end": max(msg["timestamp"] for msg in messages).isoformat()
            }
        }


# Global instance
synthetic_generator = SyntheticDataGenerator()