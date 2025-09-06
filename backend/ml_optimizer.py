"""
Machine Learning powered task priority prediction and optimization
"""

import re
import pickle
import numpy as np
from typing import List, Optional
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from models import TaskPriority

class TaskPriorityPredictor:
    """ML model for predicting optimal task priorities"""
    
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2)
        )
        self.classifier = RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            max_depth=10
        )
        self.is_trained = False
        self.accuracy = 0.0
        
        # Initialize with synthetic training data
        self._initialize_with_synthetic_data()
    
    def _initialize_with_synthetic_data(self):
        """Initialize model with synthetic training data"""
        
        # Synthetic training data - in production, this would come from historical data
        training_data = [
            # Critical priority patterns
            ("urgent bug fix production down", "critical system failure database", 30, TaskPriority.CRITICAL),
            ("security vulnerability patch", "critical security breach user data", 45, TaskPriority.CRITICAL),
            ("server crash investigation", "critical production outage customer impact", 60, TaskPriority.CRITICAL),
            ("emergency deployment hotfix", "critical bug causing revenue loss", 90, TaskPriority.CRITICAL),
            ("data breach response", "critical security incident immediate action", 120, TaskPriority.CRITICAL),
            
            # High priority patterns
            ("feature release deadline", "high priority customer request important", 180, TaskPriority.HIGH),
            ("performance optimization slow", "high impact user experience bottleneck", 240, TaskPriority.HIGH),
            ("client demo preparation", "high visibility presentation stakeholder", 150, TaskPriority.HIGH),
            ("api integration deadline", "high priority third party service", 200, TaskPriority.HIGH),
            ("database migration important", "high impact system upgrade required", 300, TaskPriority.HIGH),
            
            # Medium priority patterns
            ("code review refactoring", "medium priority code quality improvement", 120, TaskPriority.MEDIUM),
            ("documentation update", "medium priority technical documentation", 90, TaskPriority.MEDIUM),
            ("unit test coverage", "medium priority testing automation", 150, TaskPriority.MEDIUM),
            ("ui enhancement request", "medium priority user interface improvement", 180, TaskPriority.MEDIUM),
            ("monitoring setup", "medium priority system observability", 200, TaskPriority.MEDIUM),
            
            # Low priority patterns
            ("research new technology", "low priority investigation future planning", 480, TaskPriority.LOW),
            ("cleanup old code", "low priority technical debt maintenance", 360, TaskPriority.LOW),
            ("explore automation tools", "low priority process improvement research", 300, TaskPriority.LOW),
            ("update dependencies", "low priority library upgrades maintenance", 240, TaskPriority.LOW),
            ("optimize build process", "low priority development workflow improvement", 400, TaskPriority.LOW),
        ]
        
        # Extract features and labels
        texts = []
        durations = []
        labels = []
        
        for title, description, duration, priority in training_data:
            combined_text = f"{title} {description}"
            texts.append(combined_text)
            durations.append(duration)
            labels.append(priority.value)
        
        # Train the model
        self._train_model(texts, durations, labels)
    
    def _extract_features(self, texts: List[str], durations: List[float]) -> np.ndarray:
        """Extract features from text and duration"""
        
        # Text features using TF-IDF
        text_features = self.vectorizer.fit_transform(texts).toarray()
        
        # Duration features (normalized)
        duration_features = np.array(durations).reshape(-1, 1)
        duration_features = duration_features / 480.0  # Normalize by 8 hours
        
        # Combine features
        features = np.hstack([text_features, duration_features])
        return features
    
    def _train_model(self, texts: List[str], durations: List[float], labels: List[str]):
        """Train the ML model"""
        
        # Extract features
        X = self._extract_features(texts, durations)
        y = np.array(labels)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Train classifier
        self.classifier.fit(X_train, y_train)
        
        # Evaluate
        y_pred = self.classifier.predict(X_test)
        self.accuracy = accuracy_score(y_test, y_pred)
        self.is_trained = True
        
        print(f"✅ ML Model trained with accuracy: {self.accuracy:.2%}")
        print("\nClassification Report:")
        print(classification_report(y_test, y_pred))
    
    def predict_priority(
        self, 
        title: str, 
        description: Optional[str] = None, 
        estimated_duration: Optional[float] = None
    ) -> TaskPriority:
        """Predict optimal priority for a new task"""
        
        if not self.is_trained:
            return TaskPriority.MEDIUM
        
        # Prepare text
        combined_text = title
        if description:
            combined_text += f" {description}"
        
        # Use default duration if not provided
        if estimated_duration is None:
            estimated_duration = 120.0  # 2 hours default
        
        # Extract features
        text_features = self.vectorizer.transform([combined_text]).toarray()
        duration_feature = np.array([[estimated_duration / 480.0]])  # Normalize
        features = np.hstack([text_features, duration_feature])
        
        # Predict
        predicted_label = self.classifier.predict(features)[0]
        
        # Get prediction confidence
        probabilities = self.classifier.predict_proba(features)[0]
        confidence = max(probabilities)
        
        print(f"🤖 ML Prediction: {predicted_label} (confidence: {confidence:.2%})")
        
        return TaskPriority(predicted_label)
    
    def get_feature_importance(self) -> dict:
        """Get feature importance for model interpretation"""
        
        if not self.is_trained:
            return {}
        
        # Get feature names
        feature_names = list(self.vectorizer.get_feature_names_out()) + ['duration']
        
        # Get importance scores
        importance_scores = self.classifier.feature_importances_
        
        # Create feature importance dict
        feature_importance = dict(zip(feature_names, importance_scores))
        
        # Sort by importance
        sorted_features = sorted(
            feature_importance.items(), 
            key=lambda x: x[1], 
            reverse=True
        )
        
        return dict(sorted_features[:20])  # Top 20 features
    
    def retrain_with_feedback(self, task_data: List[tuple]):
        """Retrain model with new task data and feedback"""
        
        if not task_data:
            return
        
        texts, durations, labels = zip(*task_data)
        self._train_model(list(texts), list(durations), list(labels))
    
    def get_accuracy(self) -> float:
        """Get current model accuracy"""
        return self.accuracy
    
    def save_model(self, filepath: str):
        """Save trained model to disk"""
        
        model_data = {
            'vectorizer': self.vectorizer,
            'classifier': self.classifier,
            'accuracy': self.accuracy,
            'is_trained': self.is_trained
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
    
    def load_model(self, filepath: str):
        """Load trained model from disk"""
        
        try:
            with open(filepath, 'rb') as f:
                model_data = pickle.load(f)
            
            self.vectorizer = model_data['vectorizer']
            self.classifier = model_data['classifier']
            self.accuracy = model_data['accuracy']
            self.is_trained = model_data['is_trained']
            
            print(f"✅ Model loaded with accuracy: {self.accuracy:.2%}")
            
        except FileNotFoundError:
            print("⚠️ Model file not found, using default initialization")
            self._initialize_with_synthetic_data()

class TaskOptimizer:
    """Advanced task optimization algorithms"""
    
    @staticmethod
    def optimize_task_ordering(tasks: List[dict]) -> List[dict]:
        """Optimize task execution order using priority and dependencies"""
        
        # Sort by priority (critical > high > medium > low) and estimated duration
        priority_weights = {
            'critical': 1000,
            'high': 100,
            'medium': 10,
            'low': 1
        }
        
        def task_score(task):
            priority_score = priority_weights.get(task.get('priority', 'medium'), 10)
            duration = task.get('estimated_duration', 120)
            
            # Shorter tasks with higher priority get higher scores
            return priority_score / max(duration / 60, 1)  # Normalize by hours
        
        return sorted(tasks, key=task_score, reverse=True)
    
    @staticmethod
    def suggest_batch_processing(tasks: List[dict]) -> List[List[dict]]:
        """Suggest optimal batching of similar tasks"""
        
        # Group tasks by similarity (for now, by priority and estimated duration)
        batches = {}
        
        for task in tasks:
            priority = task.get('priority', 'medium')
            duration_bucket = int(task.get('estimated_duration', 120) // 60)  # Hour buckets
            
            key = f"{priority}_{duration_bucket}h"
            
            if key not in batches:
                batches[key] = []
            
            batches[key].append(task)
        
        return list(batches.values())
