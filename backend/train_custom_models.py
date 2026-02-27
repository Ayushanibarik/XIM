import os
import sys
import json
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Ensure backend path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import SessionLocal
from db.models import EvaluationResult, Application
from core.model import get_model
from core.features import features_to_vector
from config import MODEL_DIR

import numpy as np

def extract_data_for_ml(db):
    logging.info("Extracting data for ML model from database...")
    evals = db.query(EvaluationResult).all()
    
    X = []
    y = []
    
    for ev in evals:
        # Extract features
        features = ev.feature_vector
        vector = features_to_vector(features)
        
        # Determine label: Safe -> 0 (Negative/No Conflict), others -> 1 (Positive/Conflict)
        label = 0 if ev.decision == "Safe" else 1
        
        X.append(vector)
        y.append(label)
        
    return np.array(X), np.array(y)

def train_ml_model(X, y):
    logging.info(f"Training Custom ML Model on {len(y)} samples...")
    model = get_model()
    
    # Needs at least 2 classes (Safe vs Conflict)
    if len(np.unique(y)) < 2:
        logging.warning("Not enough variance in data (needs both Safe and Conflict decisions) to calibrate model. Skipping ML model training.")
        return
        
    model.train(X, y)
    
    # Save as the "latest" locally accessible form
    path = os.path.join(MODEL_DIR, "pramanika_model_latest.joblib")
    model.save(path)
    logging.info(f"ML Model saved to {path} with version {model.version}")

def extract_data_for_llm(db):
    logging.info("Extracting data for LLM fine-tuning from database...")
    evals = db.query(EvaluationResult).join(Application).all()
    
    examples = []
    for ev in evals:
        sub_title = ev.application.submitted_title
        conf_title = ev.primary_conflict_title
        
        if not sub_title or not conf_title:
            continue
            
        # Label: Safe -> 0.0 (Different), Conflict -> 1.0 (Similar)
        label = 0.0 if ev.decision == "Safe" else 1.0
        
        examples.append((sub_title.lower(), conf_title.lower(), label))
        
    return examples

def train_llm_model(examples):
    logging.info(f"Fine-tuning Custom LLM Model on {len(examples)} pairs...")
    
    try:
        from sentence_transformers import SentenceTransformer, InputExample, losses
        from torch.utils.data import DataLoader
    except ImportError:
        logging.error("Failed to import sentence_transformers or torch. Ensure they are installed.")
        return

    LLM_MODEL_PATH = os.path.join(MODEL_DIR, "custom_semantic_model")
    
    # Load base model
    model = SentenceTransformer('all-MiniLM-L6-v2')
    
    train_examples = []
    for sub, conf, label in examples:
        train_examples.append(InputExample(texts=[sub, conf], label=float(label)))
        
    if not train_examples:
        logging.warning("No training examples for LLM.")
        return
        
    train_dataloader = DataLoader(train_examples, shuffle=True, batch_size=16)
    train_loss = losses.CosineSimilarityLoss(model)
    
    logging.info("Starting epochs...")
    # Fine-tune the model
    # Note: Short training due to likely small dataset
    model.fit(
        train_objectives=[(train_dataloader, train_loss)],
        epochs=20,
        warmup_steps=10,
        show_progress_bar=True
    )
    
    model.save(LLM_MODEL_PATH)
    logging.info(f"LLM Model saved to {LLM_MODEL_PATH}")

def main():
    logging.info("Initiating Custom Model Training Protocol.")
    db = SessionLocal()
    try:
        # 1. Train ML Model
        X, y = extract_data_for_ml(db)
        if len(X) > 0:
            train_ml_model(X, y)
        else:
            logging.warning("No data found for ML model training.")
            
        # 2. Fine-tune LLM Model
        examples = extract_data_for_llm(db)
        if len(examples) > 0:
            train_llm_model(examples)
        else:
            logging.warning("No data found for LLM model training.")
            
    finally:
        db.close()
        
    logging.info("Training complete.")

if __name__ == "__main__":
    main()
