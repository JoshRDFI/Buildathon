"""Email clustering system for Inbox Triage.

Implements smart email clustering using text similarity and sender patterns
to automatically group emails into meaningful clusters with descriptive names.
"""

import logging
import re
from typing import List, Dict, Any, Tuple
from collections import Counter, defaultdict
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans
from sklearn.metrics.pairwise import cosine_similarity
import nltk
from nltk.corpus import stopwords
from nltk.tokenize import word_tokenize
from nltk.stem import PorterStemmer

from .settings import settings

logger = logging.getLogger(__name__)

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')


class EmailClusterer:
    """Intelligent email clustering system."""
    
    def __init__(self):
        """Initialize the email clusterer."""
        self.stop_words = set(stopwords.words('english'))
        self.stemmer = PorterStemmer()
        self.vectorizer = None
        self.clusters = []
        self.feature_matrix = None
        
        # Predefined cluster patterns for better naming
        self.cluster_patterns = {
            "newsletters": {
                "keywords": ["newsletter", "digest", "weekly", "daily", "roundup", "updates"],
                "domains": ["newsletter", "digest", "updates", "weekly", "daily"],
                "name": "📰 Newsletters & Digests"
            },
            "work": {
                "keywords": ["meeting", "project", "team", "standup", "status", "review", "planning"],
                "domains": ["company", "corp", "work", "office", "team"],
                "name": "💼 Work & Meetings"
            },
            "social": {
                "keywords": ["notification", "friend", "follower", "shared", "commented", "liked"],
                "domains": ["linkedin", "twitter", "facebook", "instagram", "social"],
                "name": "👥 Social Media"
            },
            "shopping": {
                "keywords": ["order", "shipped", "deal", "sale", "discount", "offer", "cart"],
                "domains": ["amazon", "shop", "store", "retail", "buy"],
                "name": "🛒 Shopping & Deals"
            },
            "financial": {
                "keywords": ["statement", "bill", "payment", "account", "transaction", "alert"],
                "domains": ["bank", "paypal", "billing", "finance", "credit"],
                "name": "💳 Financial & Bills"
            },
            "personal": {
                "keywords": ["catch up", "coffee", "dinner", "plans", "weekend", "thanks"],
                "domains": ["gmail", "personal", "friend"],
                "name": "👋 Personal & Friends"
            }
        }
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for clustering."""
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove email addresses and URLs
        text = re.sub(r'\S+@\S+', '', text)
        text = re.sub(r'http[s]?://\S+', '', text)
        text = re.sub(r'www\.\S+', '', text)
        
        # Remove special characters and numbers
        text = re.sub(r'[^a-zA-Z\s]', ' ', text)
        
        # Tokenize
        tokens = word_tokenize(text)
        
        # Remove stopwords and short words
        tokens = [
            self.stemmer.stem(token) 
            for token in tokens 
            if token not in self.stop_words and len(token) > 2
        ]
        
        return ' '.join(tokens)
    
    def _extract_features(self, emails: List[Dict[str, Any]]) -> Tuple[List[str], np.ndarray]:
        """Extract features from emails for clustering."""
        logger.info("Extracting features from emails...")
        
        # Combine subject and body for feature extraction
        texts = []
        for email in emails:
            subject = email.get("subject", "")
            body = email.get("body", "")
            sender = email.get("sender", "")
            
            # Extract domain from sender
            domain = sender.split("@")[-1] if "@" in sender else sender
            
            # Combine text features
            combined_text = f"{subject} {body} {domain}"
            preprocessed = self._preprocess_text(combined_text)
            texts.append(preprocessed)
        
        # Create TF-IDF vectors
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            min_df=2,
            max_df=0.8,
            ngram_range=(1, 2)
        )
        
        feature_matrix = self.vectorizer.fit_transform(texts)
        self.feature_matrix = feature_matrix.toarray()
        
        logger.info(f"Extracted {feature_matrix.shape[1]} features from {len(emails)} emails")
        return texts, self.feature_matrix
    
    def _determine_optimal_clusters(self, feature_matrix: np.ndarray) -> int:
        """Determine optimal number of clusters using elbow method."""
        n_samples = feature_matrix.shape[0]
        
        # Limit cluster range based on data size
        max_clusters = min(settings.MAX_CLUSTERS, n_samples // 10)
        min_clusters = settings.MIN_CLUSTERS
        
        if max_clusters <= min_clusters:
            return min_clusters
        
        # Test different cluster numbers
        inertias = []
        cluster_range = range(min_clusters, max_clusters + 1)
        
        for k in cluster_range:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(feature_matrix)
            inertias.append(kmeans.inertia_)
        
        # Simple elbow detection - find the point where improvement slows
        improvements = []
        for i in range(1, len(inertias)):
            improvement = inertias[i-1] - inertias[i]
            improvements.append(improvement)
        
        # Find elbow (where improvement drops significantly)
        if len(improvements) >= 2:
            avg_improvement = sum(improvements) / len(improvements)
            for i, improvement in enumerate(improvements):
                if improvement < avg_improvement * 0.5:
                    optimal_k = min_clusters + i
                    break
            else:
                optimal_k = min_clusters + len(improvements) // 2
        else:
            optimal_k = min_clusters
        
        logger.info(f"Determined optimal clusters: {optimal_k}")
        return optimal_k
    
    def _perform_clustering(self, feature_matrix: np.ndarray, n_clusters: int) -> np.ndarray:
        """Perform K-means clustering."""
        logger.info(f"Performing clustering with {n_clusters} clusters...")
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        cluster_labels = kmeans.fit_predict(feature_matrix)
        
        return cluster_labels
    
    def _name_cluster(self, emails: List[Dict[str, Any]]) -> str:
        """Generate a descriptive name for a cluster."""
        if not emails:
            return "📁 Empty Cluster"
        
        # Extract subjects, senders, and other features
        subjects = [email.get("subject", "").lower() for email in emails]
        senders = [email.get("sender", "").lower() for email in emails]
        bodies = [email.get("body", "").lower() for email in emails if email.get("body")]
        
        # Combine all text for analysis
        all_text = " ".join(subjects + bodies)
        
        # Check against predefined patterns
        for pattern_name, pattern_data in self.cluster_patterns.items():
            keyword_matches = sum(1 for keyword in pattern_data["keywords"] if keyword in all_text)
            domain_matches = sum(1 for domain in pattern_data["domains"] if any(domain in sender for sender in senders))
            
            total_matches = keyword_matches + domain_matches
            if total_matches >= 2:  # Threshold for pattern match
                return pattern_data["name"]
        
        # Fallback: analyze most common words in subjects
        subject_words = []
        for subject in subjects:
            words = re.findall(r'\b\w+\b', subject)
            subject_words.extend([w for w in words if len(w) > 3 and w not in self.stop_words])
        
        if subject_words:
            common_words = Counter(subject_words).most_common(3)
            if common_words:
                top_word = common_words[0][0].title()
                return f"📁 {top_word} Related"
        
        # Final fallback: use sender domain
        sender_domains = [sender.split("@")[-1].split(".")[0] for sender in senders if "@" in sender]
        if sender_domains:
            common_domain = Counter(sender_domains).most_common(1)[0][0].title()
            return f"📧 {common_domain} Emails"
        
        return "📁 Mixed Messages"
    
    def _calculate_cluster_stats(self, emails: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate statistics for a cluster."""
        if not emails:
            return {"size": 0, "unread_count": 0, "priority_high": 0}
        
        unread_count = sum(1 for email in emails if not email.get("is_read", False))
        high_priority = sum(1 for email in emails if email.get("priority") == "high")
        
        # Calculate date range
        timestamps = [email.get("timestamp") for email in emails if email.get("timestamp")]
        if timestamps:
            newest = max(timestamps)
            oldest = min(timestamps)
        else:
            newest = oldest = None
        
        return {
            "size": len(emails),
            "unread_count": unread_count,
            "priority_high": high_priority,
            "newest_email": newest,
            "oldest_email": oldest
        }
    
    def cluster_emails(self, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Cluster emails into meaningful groups."""
        if len(emails) < settings.MIN_CLUSTERS:
            logger.warning(f"Too few emails ({len(emails)}) for clustering")
            return [{
                "name": "📁 All Emails",
                "emails": emails,
                "stats": self._calculate_cluster_stats(emails),
                "id": "cluster_all"
            }]
        
        logger.info(f"Clustering {len(emails)} emails...")
        
        # Extract features
        texts, feature_matrix = self._extract_features(emails)
        
        # Determine optimal number of clusters
        n_clusters = self._determine_optimal_clusters(feature_matrix)
        
        # Perform clustering
        cluster_labels = self._perform_clustering(feature_matrix, n_clusters)
        
        # Group emails by cluster
        clusters_data = defaultdict(list)
        for i, email in enumerate(emails):
            cluster_id = cluster_labels[i]
            clusters_data[cluster_id].append(email)
        
        # Create cluster objects with names and stats
        clusters = []
        for cluster_id, cluster_emails in clusters_data.items():
            cluster_name = self._name_cluster(cluster_emails)
            cluster_stats = self._calculate_cluster_stats(cluster_emails)
            
            cluster = {
                "name": cluster_name,
                "emails": cluster_emails,
                "stats": cluster_stats,
                "id": f"cluster_{cluster_id}"
            }
            clusters.append(cluster)
        
        # Sort clusters by size (largest first)
        clusters.sort(key=lambda x: x["stats"]["size"], reverse=True)
        
        logger.info(f"Created {len(clusters)} email clusters")
        for i, cluster in enumerate(clusters):
            logger.info(f"  Cluster {i+1}: {cluster['name']} ({cluster['stats']['size']} emails)")
        
        self.clusters = clusters
        return clusters
    
    def get_clustering_stats(self) -> Dict[str, Any]:
        """Get statistics about the clustering results."""
        if not self.clusters:
            return {"error": "No clustering performed yet"}
        
        total_emails = sum(cluster["stats"]["size"] for cluster in self.clusters)
        total_unread = sum(cluster["stats"]["unread_count"] for cluster in self.clusters)
        total_high_priority = sum(cluster["stats"]["priority_high"] for cluster in self.clusters)
        
        cluster_sizes = [cluster["stats"]["size"] for cluster in self.clusters]
        
        return {
            "total_clusters": len(self.clusters),
            "total_emails": total_emails,
            "total_unread": total_unread,
            "total_high_priority": total_high_priority,
            "avg_cluster_size": sum(cluster_sizes) / len(cluster_sizes) if cluster_sizes else 0,
            "largest_cluster_size": max(cluster_sizes) if cluster_sizes else 0,
            "smallest_cluster_size": min(cluster_sizes) if cluster_sizes else 0,
            "cluster_distribution": {
                cluster["name"]: cluster["stats"]["size"] 
                for cluster in self.clusters
            }
        }


# Global clusterer instance
email_clusterer = EmailClusterer()