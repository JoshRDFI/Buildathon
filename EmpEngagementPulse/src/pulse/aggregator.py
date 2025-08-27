"""Aggregation system for Employee Engagement Pulse.

Processes message data into daily and weekly rollups with basic
burnout detection suitable for the 40-message demo dataset.
"""

import logging
from datetime import datetime, timedelta, date
from typing import Dict, Any, List, Optional
from collections import defaultdict
import statistics

from .database import db

logger = logging.getLogger(__name__)


class PulseAggregator:
    """Aggregator for sentiment data and burnout detection."""
    
    def __init__(self):
        """Initialize the pulse aggregator."""
        self.burnout_thresholds = {
            "negative_sentiment_threshold": -0.3,  # Below this is concerning
            "consecutive_negative_days": 3,        # Days in a row
            "low_participation_threshold": 0.5,    # Relative to baseline
            "stress_keywords": [
                "struggling", "blocked", "frustrated", "overwhelmed", 
                "deadline", "late", "tired", "stressed", "difficult"
            ]
        }
    
    def process_daily_aggregation(self, target_date: Optional[date] = None) -> Dict[str, Any]:
        """Process daily aggregation for all channels."""
        if target_date is None:
            target_date = date.today()
        
        logger.info(f"Processing daily aggregation for {target_date}")
        
        # Get messages for the target date
        start_datetime = datetime.combine(target_date, datetime.min.time())
        end_datetime = start_datetime + timedelta(days=1)
        
        messages = db.get_messages(limit=1000)  # Get all messages
        
        # Filter messages for target date
        daily_messages = []
        for msg in messages:
            msg_date = msg.get("timestamp")
            if isinstance(msg_date, datetime):
                if start_datetime <= msg_date < end_datetime:
                    daily_messages.append(msg)
        
        if not daily_messages:
            logger.info(f"No messages found for {target_date}")
            return {"status": "no_data", "date": target_date.isoformat()}
        
        # Group messages by channel
        channel_groups = defaultdict(list)
        for msg in daily_messages:
            channel = msg.get("channel", "#unknown")
            channel_groups[channel].append(msg)
        
        # Process each channel
        daily_results = {}
        for channel, messages in channel_groups.items():
            channel_agg = self._aggregate_channel_day(channel, messages, target_date)
            daily_results[channel] = channel_agg
            
            # Store in database
            db.insert_daily_agg(channel_agg)
        
        logger.info(f"Processed daily aggregation for {len(daily_results)} channels")
        return {
            "status": "success",
            "date": target_date.isoformat(),
            "channels_processed": len(daily_results),
            "total_messages": len(daily_messages),
            "results": daily_results
        }
    
    def _aggregate_channel_day(self, channel: str, messages: List[Dict[str, Any]], target_date: date) -> Dict[str, Any]:
        """Aggregate data for a single channel for one day."""
        if not messages:
            return {
                "channel": channel,
                "date": target_date.isoformat(),
                "message_count": 0,
                "avg_sentiment": 0.0,
                "unique_users": 0
            }
        
        # Extract sentiment scores
        sentiments = []
        users = set()
        stress_indicators = 0
        reaction_count = 0
        
        for msg in messages:
            # Get sentiment score
            final_sentiment = msg.get("final_sentiment", 0.0)
            if isinstance(final_sentiment, (int, float)):
                sentiments.append(final_sentiment)
            
            # Track users
            user_id = msg.get("user_id")
            if user_id:
                users.add(user_id)
            
            # Count stress indicators
            text = msg.get("text", "").lower()
            for keyword in self.burnout_thresholds["stress_keywords"]:
                if keyword in text:
                    stress_indicators += 1
                    break  # Count each message only once
            
            # Count reactions
            reactions = msg.get("reactions", [])
            reaction_count += len(reactions)
        
        # Calculate aggregated metrics
        avg_sentiment = statistics.mean(sentiments) if sentiments else 0.0
        sentiment_variance = statistics.variance(sentiments) if len(sentiments) > 1 else 0.0
        
        # Burnout indicators
        negative_message_ratio = sum(1 for s in sentiments if s < -0.2) / len(sentiments) if sentiments else 0.0
        stress_message_ratio = stress_indicators / len(messages) if messages else 0.0
        
        return {
            "channel": channel,
            "date": target_date.isoformat(),
            "message_count": len(messages),
            "avg_sentiment": round(avg_sentiment, 3),
            "sentiment_variance": round(sentiment_variance, 3),
            "unique_users": len(users),
            "reaction_count": reaction_count,
            "negative_message_ratio": round(negative_message_ratio, 3),
            "stress_indicator_ratio": round(stress_message_ratio, 3),
            "burnout_signals": {
                "high_negative_ratio": negative_message_ratio > 0.4,
                "high_stress_keywords": stress_message_ratio > 0.3,
                "low_engagement": reaction_count / len(messages) < 0.2 if messages else False
            }
        }
    
    def process_weekly_aggregation(self, week_start: Optional[date] = None) -> Dict[str, Any]:
        """Process weekly aggregation across all channels."""
        if week_start is None:
            # Default to start of current week (Monday)
            today = date.today()
            week_start = today - timedelta(days=today.weekday())
        
        logger.info(f"Processing weekly aggregation starting {week_start}")
        
        # Get daily aggregations for the week
        week_end = week_start + timedelta(days=7)
        daily_aggs = db.get_daily_agg(days=30)  # Get recent data
        
        # Filter for target week
        week_daily_aggs = []
        for agg in daily_aggs:
            agg_date_str = agg.get("date")
            if agg_date_str:
                try:
                    agg_date = datetime.fromisoformat(agg_date_str).date()
                    if week_start <= agg_date < week_end:
                        week_daily_aggs.append(agg)
                except ValueError:
                    continue
        
        if not week_daily_aggs:
            logger.info(f"No daily aggregations found for week starting {week_start}")
            return {"status": "no_data", "week_start": week_start.isoformat()}
        
        # Group by channel
        channel_groups = defaultdict(list)
        for agg in week_daily_aggs:
            channel = agg.get("channel", "#unknown")
            channel_groups[channel].append(agg)
        
        # Process each channel
        weekly_results = {}
        for channel, daily_data in channel_groups.items():
            weekly_agg = self._aggregate_channel_week(channel, daily_data, week_start)
            weekly_results[channel] = weekly_agg
        
        logger.info(f"Processed weekly aggregation for {len(weekly_results)} channels")
        return {
            "status": "success",
            "week_start": week_start.isoformat(),
            "channels_processed": len(weekly_results),
            "days_with_data": len(set(agg.get("date") for agg in week_daily_aggs)),
            "results": weekly_results
        }
    
    def _aggregate_channel_week(self, channel: str, daily_data: List[Dict[str, Any]], week_start: date) -> Dict[str, Any]:
        """Aggregate weekly data for a single channel."""
        if not daily_data:
            return {
                "channel": channel,
                "week_start": week_start.isoformat(),
                "days_active": 0,
                "avg_sentiment": 0.0
            }
        
        # Extract metrics from daily data
        sentiments = []
        message_counts = []
        user_counts = []
        burnout_days = 0
        
        for day_agg in daily_data:
            avg_sentiment = day_agg.get("avg_sentiment", 0.0)
            if isinstance(avg_sentiment, (int, float)):
                sentiments.append(avg_sentiment)
            
            message_counts.append(day_agg.get("message_count", 0))
            user_counts.append(day_agg.get("unique_users", 0))
            
            # Check for burnout signals
            burnout_signals = day_agg.get("burnout_signals", {})
            if any(burnout_signals.values()):
                burnout_days += 1
        
        # Calculate weekly metrics
        avg_weekly_sentiment = statistics.mean(sentiments) if sentiments else 0.0
        sentiment_trend = self._calculate_trend(sentiments)
        
        total_messages = sum(message_counts)
        avg_daily_messages = statistics.mean(message_counts) if message_counts else 0.0
        
        max_users = max(user_counts) if user_counts else 0
        avg_users = statistics.mean(user_counts) if user_counts else 0.0
        
        # Burnout detection
        burnout_risk = self._assess_burnout_risk(
            avg_weekly_sentiment, 
            burnout_days, 
            len(daily_data),
            sentiment_trend
        )
        
        return {
            "channel": channel,
            "week_start": week_start.isoformat(),
            "days_active": len(daily_data),
            "avg_sentiment": round(avg_weekly_sentiment, 3),
            "sentiment_trend": sentiment_trend,
            "total_messages": total_messages,
            "avg_daily_messages": round(avg_daily_messages, 1),
            "max_unique_users": max_users,
            "avg_unique_users": round(avg_users, 1),
            "burnout_days": burnout_days,
            "burnout_risk": burnout_risk
        }
    
    def _calculate_trend(self, sentiments: List[float]) -> str:
        """Calculate sentiment trend (improving, declining, stable)."""
        if len(sentiments) < 2:
            return "insufficient_data"
        
        # Compare first half to second half
        mid_point = len(sentiments) // 2
        first_half = sentiments[:mid_point] if mid_point > 0 else [sentiments[0]]
        second_half = sentiments[mid_point:]
        
        first_avg = statistics.mean(first_half)
        second_avg = statistics.mean(second_half)
        
        difference = second_avg - first_avg
        
        if difference > 0.1:
            return "improving"
        elif difference < -0.1:
            return "declining"
        else:
            return "stable"
    
    def _assess_burnout_risk(self, avg_sentiment: float, burnout_days: int, total_days: int, trend: str) -> Dict[str, Any]:
        """Assess burnout risk based on multiple factors."""
        risk_factors = []
        risk_score = 0.0
        
        # Low sentiment
        if avg_sentiment < self.burnout_thresholds["negative_sentiment_threshold"]:
            risk_factors.append("low_sentiment")
            risk_score += 0.3
        
        # Multiple burnout days
        if burnout_days >= 2 and total_days >= 3:
            risk_factors.append("multiple_burnout_days")
            risk_score += 0.4
        
        # Declining trend
        if trend == "declining":
            risk_factors.append("declining_trend")
            risk_score += 0.3
        
        # Determine risk level
        if risk_score >= 0.6:
            risk_level = "high"
        elif risk_score >= 0.3:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            "risk_level": risk_level,
            "risk_score": round(risk_score, 2),
            "risk_factors": risk_factors,
            "recommendations": self._get_recommendations(risk_level, risk_factors)
        }
    
    def _get_recommendations(self, risk_level: str, risk_factors: List[str]) -> List[str]:
        """Get recommendations based on burnout risk."""
        recommendations = []
        
        if risk_level == "high":
            recommendations.append("Schedule a team check-in meeting")
            recommendations.append("Consider workload redistribution")
            
        if "low_sentiment" in risk_factors:
            recommendations.append("Investigate sources of team frustration")
            
        if "declining_trend" in risk_factors:
            recommendations.append("Monitor team morale closely")
            
        if "multiple_burnout_days" in risk_factors:
            recommendations.append("Review recent project pressures")
        
        if not recommendations:
            recommendations.append("Continue monitoring team sentiment")
        
        return recommendations
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """Generate a summary report of recent aggregations."""
        logger.info("Generating summary report")
        
        # Get recent daily data
        recent_daily = db.get_daily_agg(days=7)
        
        # Get recent weekly data (if any)
        # For demo, we'll calculate this from daily data
        
        if not recent_daily:
            return {"status": "no_data", "message": "No recent aggregation data found"}
        
        # Overall statistics
        all_sentiments = [agg.get("avg_sentiment", 0.0) for agg in recent_daily]
        all_messages = [agg.get("message_count", 0) for agg in recent_daily]
        
        channels = set(agg.get("channel", "#unknown") for agg in recent_daily)
        
        return {
            "status": "success",
            "report_date": datetime.now().isoformat(),
            "period": "last_7_days",
            "channels_active": len(channels),
            "total_daily_reports": len(recent_daily),
            "overall_sentiment": {
                "average": round(statistics.mean(all_sentiments) if all_sentiments else 0.0, 3),
                "range": {
                    "min": round(min(all_sentiments) if all_sentiments else 0.0, 3),
                    "max": round(max(all_sentiments) if all_sentiments else 0.0, 3)
                }
            },
            "message_activity": {
                "total_messages": sum(all_messages),
                "avg_daily_messages": round(statistics.mean(all_messages) if all_messages else 0.0, 1)
            },
            "channels": list(channels)
        }


# Global aggregator instance
pulse_aggregator = PulseAggregator()