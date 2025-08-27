#!/usr/bin/env python3
"""Demo setup script for Employee Engagement Pulse.

This script generates synthetic data, processes it through the sentiment
analysis pipeline, and prepares the database for the Streamlit demo.
"""

import sys
import os
import logging
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'src'))

from src.pulse.settings import settings
from src.pulse.database import db
from src.pulse.synthetic_data import synthetic_generator
from src.pulse.sentiment import sentiment_analyzer
from src.pulse.aggregator import pulse_aggregator

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def check_prerequisites():
    """Check if all prerequisites are met."""
    logger.info("Checking prerequisites...")
    
    issues = []
    
    # Check OpenAI API key
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY.startswith("sk-your-"):
        issues.append("OpenAI API key not configured in .env file")
    
    # Check MongoDB connection
    if not db.connect():
        issues.append("Cannot connect to local MongoDB - ensure MongoDB is running")
    
    if issues:
        logger.error("Prerequisites not met:")
        for issue in issues:
            logger.error(f"  - {issue}")
        return False
    
    logger.info("✅ All prerequisites met")
    return True


def generate_and_process_data():
    """Generate synthetic data and process through sentiment analysis."""
    logger.info("🎭 Generating synthetic Slack messages...")
    
    # Generate 40 synthetic messages (4 people × 10 messages each)
    synthetic_messages = synthetic_generator.generate_messages()
    
    logger.info(f"Generated {len(synthetic_messages)} synthetic messages")
    
    # Display personas info
    personas = synthetic_generator.get_personas_info()
    logger.info("Team personas:")
    for user_id, persona in personas.items():
        logger.info(f"  {user_id}: {persona['name']} - {persona['role']}")
    
    # Get statistics
    stats = synthetic_generator.get_statistics(synthetic_messages)
    logger.info(f"Message statistics: {stats}")
    
    return synthetic_messages


def analyze_sentiment(messages):
    """Process messages through sentiment analysis."""
    logger.info("🧠 Analyzing sentiment for all messages...")
    
    # Process messages through sentiment analysis
    analyzed_messages = sentiment_analyzer.batch_analyze_messages(messages)
    
    # Display sentiment statistics
    sentiment_stats = sentiment_analyzer.get_sentiment_statistics(analyzed_messages)
    logger.info(f"Sentiment analysis complete: {sentiment_stats}")
    
    return analyzed_messages


def store_in_database(messages):
    """Store analyzed messages in MongoDB."""
    logger.info("💾 Storing messages in MongoDB...")
    
    stored_count = 0
    for msg in messages:
        if db.insert_message(msg):
            stored_count += 1
        else:
            logger.warning(f"Failed to store message: {msg.get('message_id', 'unknown')}")
    
    logger.info(f"Stored {stored_count}/{len(messages)} messages in database")
    return stored_count


def process_aggregations():
    """Process daily and weekly aggregations."""
    logger.info("📊 Processing aggregations...")
    
    # Process daily aggregation
    daily_result = pulse_aggregator.process_daily_aggregation()
    logger.info(f"Daily aggregation result: {daily_result.get('status', 'unknown')}")
    
    # Process weekly aggregation
    weekly_result = pulse_aggregator.process_weekly_aggregation()
    logger.info(f"Weekly aggregation result: {weekly_result.get('status', 'unknown')}")
    
    # Generate summary report
    summary = pulse_aggregator.generate_summary_report()
    logger.info(f"Summary report: {summary}")
    
    return daily_result, weekly_result, summary


def display_demo_info():
    """Display information about the demo setup."""
    logger.info("📋 Demo Setup Complete!")
    logger.info("")
    logger.info("Demo includes:")
    logger.info("  • 4 team members with distinct sentiment patterns")
    logger.info("  • 40 synthetic Slack messages")
    logger.info("  • Multi-modal sentiment analysis (text + emoji)")
    logger.info("  • Daily and weekly aggregations")
    logger.info("  • Burnout risk assessment")
    logger.info("")
    logger.info("To run the dashboard:")
    logger.info("  streamlit run app.py")
    logger.info("")
    logger.info("To enable real Slack integration:")
    logger.info("  1. Set DEMO_MODE=false in .env")
    logger.info("  2. Add Slack API tokens to .env")
    logger.info("  3. Uncomment Slack SDK code in slack_connector.py")


def main():
    """Main setup function."""
    logger.info("🚀 Employee Engagement Pulse - Demo Setup")
    logger.info("=" * 50)
    
    # Check prerequisites
    if not check_prerequisites():
        logger.error("Setup failed - prerequisites not met")
        sys.exit(1)
    
    try:
        # Generate synthetic data
        synthetic_messages = generate_and_process_data()
        
        # Analyze sentiment
        analyzed_messages = analyze_sentiment(synthetic_messages)
        
        # Store in database
        stored_count = store_in_database(analyzed_messages)
        
        if stored_count == 0:
            logger.error("No messages were stored - setup failed")
            sys.exit(1)
        
        # Process aggregations
        process_aggregations()
        
        # Display demo information
        display_demo_info()
        
        logger.info("✅ Demo setup completed successfully!")
        
    except KeyboardInterrupt:
        logger.info("Setup interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Setup failed with error: {e}")
        raise
    finally:
        # Close database connection
        db.close()


if __name__ == "__main__":
    main()