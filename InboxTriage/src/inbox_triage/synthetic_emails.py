"""Synthetic email generator for Inbox Triage demo.

Generates exactly 200 realistic emails with various categories
suitable for clustering demonstration.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from faker import Faker
import logging

logger = logging.getLogger(__name__)


class SyntheticEmailGenerator:
    """Generate synthetic emails for demo purposes."""
    
    def __init__(self):
        """Initialize the synthetic email generator."""
        self.fake = Faker()
        
        # Email categories with templates
        self.email_categories = {
            "newsletters": {
                "weight": 0.25,  # 25% of emails
                "senders": [
                    "newsletter@techcrunch.com",
                    "digest@hacker-news.com", 
                    "updates@github.com",
                    "newsletter@medium.com",
                    "weekly@dev.to"
                ],
                "subject_templates": [
                    "Weekly Tech Digest - {topic}",
                    "The Daily Brief: {topic}",
                    "{company} Newsletter - {date}",
                    "Tech Updates: {topic}",
                    "Weekly Roundup - {topic}"
                ],
                "body_templates": [
                    "Here's your weekly roundup of {topic} news...",
                    "This week in {topic}: the latest updates and trends...",
                    "Don't miss these important updates about {topic}...",
                    "Your curated selection of {topic} articles..."
                ],
                "topics": ["AI", "Web Development", "Startups", "Cybersecurity", "Cloud Computing"]
            },
            "work_updates": {
                "weight": 0.20,  # 20% of emails
                "senders": [
                    "manager@company.com",
                    "team@acmecorp.com",
                    "hr@workplace.com", 
                    "project@company.com",
                    "admin@office.com"
                ],
                "subject_templates": [
                    "Project {project} Status Update",
                    "Team Meeting - {date}",
                    "Q{quarter} Planning Session",
                    "Action Items from {meeting}",
                    "Weekly Standup Notes"
                ],
                "body_templates": [
                    "Here's the latest update on project {project}...",
                    "Team meeting scheduled for {date}. Please review...",
                    "Following up on our discussion about {topic}...",
                    "Please find attached the {document} for review..."
                ],
                "topics": ["Alpha", "Beta", "Integration", "Launch", "Review"]
            },
            "social_media": {
                "weight": 0.15,  # 15% of emails
                "senders": [
                    "notifications@linkedin.com",
                    "notify@twitter.com",
                    "updates@facebook.com",
                    "digest@reddit.com",
                    "social@instagram.com"
                ],
                "subject_templates": [
                    "You have {count} new notifications",
                    "{person} shared an update",
                    "Weekly activity summary",
                    "{person} commented on your post",
                    "New follower: {person}"
                ],
                "body_templates": [
                    "You have {count} new notifications from your network...",
                    "{person} shared an update that might interest you...", 
                    "Here's your weekly activity summary...",
                    "Your post received {count} new interactions..."
                ],
                "topics": ["LinkedIn", "Twitter", "Facebook", "Instagram", "Reddit"]
            },
            "shopping": {
                "weight": 0.15,  # 15% of emails
                "senders": [
                    "deals@amazon.com",
                    "offers@bestbuy.com",
                    "sales@target.com",
                    "promo@walmart.com",
                    "discounts@ebay.com"
                ],
                "subject_templates": [
                    "🔥 {discount}% Off {product}",
                    "Limited Time: {product} Deal",
                    "Your order #{order} has shipped",
                    "Flash Sale: {category} Items",
                    "Don't Miss: {product} Back in Stock"
                ],
                "body_templates": [
                    "Great news! {product} is now {discount}% off...",
                    "Your recent order #{order} has been shipped...",
                    "Limited time offer on {category} items...",
                    "The {product} you viewed is back in stock..."
                ],
                "topics": ["Electronics", "Clothing", "Books", "Home", "Garden"]
            },
            "financial": {
                "weight": 0.10,  # 10% of emails
                "senders": [
                    "alerts@chase.com",
                    "statements@bank.com",
                    "security@paypal.com",
                    "billing@creditcard.com",
                    "invest@broker.com"
                ],
                "subject_templates": [
                    "Your {account} statement is ready",
                    "Transaction alert: ${amount}",
                    "Monthly account summary",
                    "Security alert for your account",
                    "Bill due: {company} - ${amount}"
                ],
                "body_templates": [
                    "Your {account} statement for {month} is now available...",
                    "We detected a transaction of ${amount} on your account...",
                    "Your monthly account summary is ready for review...",
                    "Please review this security alert for your account..."
                ],
                "topics": ["Checking", "Savings", "Credit Card", "Investment", "Insurance"]
            },
            "personal": {
                "weight": 0.15,  # 15% of emails
                "senders": [
                    f"{self.fake.first_name().lower()}@gmail.com" for _ in range(10)
                ],
                "subject_templates": [
                    "Re: {topic}",
                    "Quick question about {topic}",
                    "Let's catch up!",
                    "Plans for {event}",
                    "Thanks for {favor}"
                ],
                "body_templates": [
                    "Hey! Hope you're doing well. I wanted to ask about {topic}...",
                    "Thanks so much for {favor}. Really appreciate it!",
                    "Are you free for {event} this weekend?",
                    "Just wanted to catch up and see how things are going..."
                ],
                "topics": ["dinner", "coffee", "weekend plans", "the project", "your help"]
            }
        }
        
        # Priority levels
        self.priorities = ["high", "normal", "low"]
        self.priority_weights = [0.1, 0.8, 0.1]  # 10% high, 80% normal, 10% low
        
    def _generate_email_content(self, category: str) -> Dict[str, str]:
        """Generate content for a specific email category."""
        cat_data = self.email_categories[category]
        
        # Choose random elements
        sender = random.choice(cat_data["senders"])
        subject_template = random.choice(cat_data["subject_templates"])
        body_template = random.choice(cat_data["body_templates"])
        topic = random.choice(cat_data["topics"])
        
        # Fill in template variables
        template_vars = {
            "topic": topic,
            "company": self.fake.company(),
            "date": self.fake.date(),
            "project": topic,
            "quarter": random.randint(1, 4),
            "meeting": f"{topic} Review",
            "document": f"{topic} Report",
            "person": self.fake.name(),
            "count": random.randint(1, 15),
            "discount": random.randint(10, 50),
            "product": self.fake.catch_phrase(),
            "order": random.randint(100000, 999999),
            "category": topic,
            "account": f"{topic} Account",
            "amount": random.randint(10, 500),
            "month": self.fake.month_name(),
            "event": random.choice(["dinner", "lunch", "coffee", "party"]),
            "favor": random.choice(["your help", "the recommendation", "lending me"])
        }
        
        # Format templates
        try:
            subject = subject_template.format(**template_vars)
            body = body_template.format(**template_vars)
        except KeyError:
            # Fallback if template variables don't match
            subject = subject_template.replace("{", "").replace("}", "")
            body = body_template.replace("{", "").replace("}", "")
        
        return {
            "sender": sender,
            "subject": subject,
            "body": body,
            "category": category
        }
    
    def _generate_timestamp(self, base_date: datetime = None) -> datetime:
        """Generate a realistic timestamp for emails (last 30 days)."""
        if base_date is None:
            base_date = datetime.now()
        
        # Generate timestamp within last 30 days
        days_ago = random.randint(0, 30)
        hours_ago = random.randint(0, 23)
        minutes_ago = random.randint(0, 59)
        
        timestamp = base_date - timedelta(
            days=days_ago,
            hours=hours_ago, 
            minutes=minutes_ago
        )
        
        return timestamp
    
    def generate_emails(self, count: int = 200) -> List[Dict[str, Any]]:
        """Generate the specified number of synthetic emails."""
        logger.info(f"Generating {count} synthetic emails...")
        
        emails = []
        email_id = 1
        
        # Determine how many emails per category
        for category, cat_data in self.email_categories.items():
            category_count = int(count * cat_data["weight"])
            logger.info(f"Generating {category_count} {category} emails")
            
            for i in range(category_count):
                # Generate email content
                content = self._generate_email_content(category)
                
                # Generate metadata
                timestamp = self._generate_timestamp()
                priority = random.choices(
                    self.priorities, 
                    weights=self.priority_weights
                )[0]
                
                # Create email document
                email = {
                    "id": f"email_{email_id:03d}",
                    "sender": content["sender"],
                    "subject": content["subject"],
                    "body": content["body"],
                    "timestamp": timestamp,
                    "priority": priority,
                    "category": content["category"],  # Ground truth for validation
                    "is_read": random.choice([True, False]),
                    "is_archived": False,  # All start unarchived
                    "is_synthetic": True,
                    "thread_count": random.choices([1, 2, 3, 4], weights=[0.7, 0.2, 0.08, 0.02])[0]
                }
                
                emails.append(email)
                email_id += 1
        
        # Fill remaining slots with random categories if needed
        remaining = count - len(emails)
        if remaining > 0:
            logger.info(f"Filling {remaining} remaining slots with random emails")
            
            for i in range(remaining):
                category = random.choices(
                    list(self.email_categories.keys()),
                    weights=[cat["weight"] for cat in self.email_categories.values()]
                )[0]
                
                content = self._generate_email_content(category)
                timestamp = self._generate_timestamp()
                priority = random.choices(self.priorities, weights=self.priority_weights)[0]
                
                email = {
                    "id": f"email_{email_id:03d}",
                    "sender": content["sender"],
                    "subject": content["subject"], 
                    "body": content["body"],
                    "timestamp": timestamp,
                    "priority": priority,
                    "category": content["category"],
                    "is_read": random.choice([True, False]),
                    "is_archived": False,
                    "is_synthetic": True,
                    "thread_count": random.choices([1, 2, 3, 4], weights=[0.7, 0.2, 0.08, 0.02])[0]
                }
                
                emails.append(email)
                email_id += 1
        
        # Sort by timestamp (newest first)
        emails.sort(key=lambda x: x["timestamp"], reverse=True)
        
        logger.info(f"Generated {len(emails)} synthetic emails")
        return emails
    
    def get_category_info(self) -> Dict[str, Dict[str, Any]]:
        """Return information about email categories for display."""
        return self.email_categories
    
    def get_statistics(self, emails: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate statistics about the generated emails."""
        if not emails:
            return {}
        
        # Count by category
        category_counts = {}
        priority_counts = {"high": 0, "normal": 0, "low": 0}
        read_count = 0
        
        for email in emails:
            category = email.get("category", "unknown")
            category_counts[category] = category_counts.get(category, 0) + 1
            
            priority = email.get("priority", "normal")
            priority_counts[priority] += 1
            
            if email.get("is_read", False):
                read_count += 1
        
        return {
            "total_emails": len(emails),
            "category_distribution": category_counts,
            "priority_distribution": priority_counts,
            "read_ratio": read_count / len(emails) if emails else 0,
            "time_span": {
                "newest": max(email["timestamp"] for email in emails).isoformat(),
                "oldest": min(email["timestamp"] for email in emails).isoformat()
            }
        }


# Global instance
synthetic_email_generator = SyntheticEmailGenerator()