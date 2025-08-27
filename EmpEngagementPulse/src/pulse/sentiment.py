"""Sentiment analysis pipeline for Employee Engagement Pulse.

Combines emoji sentiment scoring with OpenAI text analysis to provide
simple positive/negative sentiment classification for Slack messages.
"""

import json
import logging
from typing import Dict, Any, List, Optional
from openai import OpenAI

from .settings import settings
from .database import db

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """Sentiment analyzer combining emoji and text analysis."""
    
    def __init__(self):
        """Initialize sentiment analyzer with OpenAI client."""
        self.openai_client = None
        if settings.OPENAI_API_KEY:
            try:
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                logger.info("OpenAI client initialized for sentiment analysis")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
        else:
            logger.warning("OpenAI API key not configured - text sentiment analysis disabled")
    
    def calculate_emoji_sentiment(self, reactions: List[Dict[str, Any]]) -> float:
        """Calculate sentiment score from emoji reactions."""
        if not reactions:
            return 0.0
        
        total_score = 0.0
        total_weight = 0.0
        
        for reaction in reactions:
            emoji_name = reaction.get("name", "")
            count = float(reaction.get("count", 0))
            
            if count == 0:
                continue
            
            # Get sentiment score from database
            sentiment_score = db.get_emoji_sentiment(emoji_name)
            
            # Weight by reaction count
            total_score += sentiment_score * count
            total_weight += count
        
        if total_weight == 0:
            return 0.0
        
        # Return weighted average sentiment
        final_score = total_score / total_weight
        
        # Clamp to [-1, 1] range
        return max(-1.0, min(1.0, final_score))
    
    def analyze_text_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze text sentiment using OpenAI API."""
        if not text or not text.strip():
            return {
                "score": 0.0,
                "label": "neutral",
                "confidence": 0.0,
                "error": "empty_text"
            }
        
        if not self.openai_client:
            return {
                "score": 0.0,
                "label": "neutral", 
                "confidence": 0.0,
                "error": "openai_not_configured"
            }
        
        try:
            # System prompt for sentiment analysis
            system_prompt = (
                "You are a sentiment analyzer for workplace communication. "
                "Analyze the sentiment of the given text and respond with JSON containing: "
                "score (float from -1.0 to 1.0), label (positive/negative/neutral), "
                "and confidence (float from 0.0 to 1.0). "
                "Consider workplace context - be sensitive to stress indicators and celebration."
            )
            
            user_prompt = f"Analyze the sentiment of this workplace message: '{text}'"
            
            response = self.openai_client.chat.completions.create(
                model=settings.OPENAI_CHAT_MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0,
                response_format={"type": "json_object"},
                max_tokens=150
            )
            
            # Parse response
            response_text = response.choices[0].message.content
            result = json.loads(response_text)
            
            # Validate and normalize response
            score = float(result.get("score", 0.0))
            score = max(-1.0, min(1.0, score))  # Clamp to valid range
            
            confidence = float(result.get("confidence", 0.0))
            confidence = max(0.0, min(1.0, confidence))  # Clamp to valid range
            
            label = str(result.get("label", "neutral")).lower()
            if label not in ["positive", "negative", "neutral"]:
                label = "neutral"
            
            return {
                "score": score,
                "label": label,
                "confidence": confidence,
                "raw_response": result
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse OpenAI response as JSON: {e}")
            return {
                "score": 0.0,
                "label": "neutral",
                "confidence": 0.0,
                "error": "json_parse_error"
            }
        except Exception as e:
            logger.error(f"OpenAI sentiment analysis failed: {e}")
            return {
                "score": 0.0,
                "label": "neutral",
                "confidence": 0.0,
                "error": str(e)
            }
    
    def analyze_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze sentiment for a complete message (text + reactions)."""
        text = message.get("text", "")
        reactions = message.get("reactions", [])
        
        # Analyze emoji sentiment
        emoji_sentiment = self.calculate_emoji_sentiment(reactions)
        
        # Analyze text sentiment
        text_analysis = self.analyze_text_sentiment(text)
        text_sentiment = text_analysis["score"]
        
        # Combine sentiments (60% text, 40% emoji)
        if emoji_sentiment == 0.0:
            # No reactions, use text sentiment only
            final_sentiment = text_sentiment
            weight_explanation = "text_only"
        else:
            # Combine text and emoji sentiment
            final_sentiment = (text_sentiment * 0.6) + (emoji_sentiment * 0.4)
            weight_explanation = "combined_60_40"
        
        # Determine final label
        if final_sentiment > 0.2:
            final_label = "positive"
        elif final_sentiment < -0.2:
            final_label = "negative"
        else:
            final_label = "neutral"
        
        return {
            "final_sentiment": final_sentiment,
            "final_label": final_label,
            "emoji_sentiment": emoji_sentiment,
            "text_sentiment": text_sentiment,
            "text_analysis": text_analysis,
            "weight_explanation": weight_explanation,
            "reaction_count": len(reactions)
        }
    
    def batch_analyze_messages(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze sentiment for a batch of messages."""
        analyzed_messages = []
        
        for i, message in enumerate(messages):
            logger.info(f"Analyzing sentiment for message {i+1}/{len(messages)}")
            
            # Analyze sentiment
            sentiment_result = self.analyze_message(message)
            
            # Create enriched message
            enriched_message = message.copy()
            enriched_message.update({
                "sentiment_analysis": sentiment_result,
                "final_sentiment": sentiment_result["final_sentiment"],
                "sentiment_label": sentiment_result["final_label"],
                "processed_timestamp": logger.info.__globals__.get('datetime', __import__('datetime')).datetime.utcnow()
            })
            
            analyzed_messages.append(enriched_message)
        
        logger.info(f"Completed sentiment analysis for {len(analyzed_messages)} messages")
        return analyzed_messages
    
    def get_sentiment_statistics(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate sentiment statistics for a set of messages."""
        if not messages:
            return {}
        
        sentiments = []
        labels = {"positive": 0, "negative": 0, "neutral": 0}
        text_vs_emoji = {"text_only": 0, "combined_60_40": 0}
        
        for msg in messages:
            sentiment_analysis = msg.get("sentiment_analysis", {})
            if sentiment_analysis:
                sentiments.append(sentiment_analysis["final_sentiment"])
                labels[sentiment_analysis["final_label"]] += 1
                text_vs_emoji[sentiment_analysis.get("weight_explanation", "text_only")] += 1
        
        if not sentiments:
            return {}
        
        return {
            "total_messages": len(messages),
            "average_sentiment": sum(sentiments) / len(sentiments),
            "sentiment_distribution": labels,
            "analysis_method_distribution": text_vs_emoji,
            "sentiment_range": {
                "min": min(sentiments),
                "max": max(sentiments)
            }
        }


# Global sentiment analyzer instance
sentiment_analyzer = SentimentAnalyzer()