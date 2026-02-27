import os
import sys
import logging
import numpy as np
from sklearn.model_selection import cross_validate, StratifiedKFold
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Ensure backend path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import SessionLocal
from train_custom_models import extract_data_for_ml
from core.model import get_model

def evaluate_model_accuracy():
    logging.info("Connecting to database to extract evaluation dataset...")
    db = SessionLocal()
    try:
        X, y = extract_data_for_ml(db)
        
        if len(y) < 10:
            logging.error("Not enough data to perform a meaningful accuracy evaluation. Need more labeled examples.")
            return

        logging.info(f"Dataset extracted: {len(y)} samples.")
        
        # 1. Evaluate CURRENT model on the entire dataset (Training Accuracy)
        model = get_model()
        if not model.is_fitted:
            logging.error("Model is not currently fitted. Please run train_custom_models.py first.")
            return
            
        y_pred = model._calibrated_model.predict(X)
        
        train_acc = accuracy_score(y, y_pred)
        train_prec = precision_score(y, y_pred, zero_division=0)
        train_rec = recall_score(y, y_pred, zero_division=0)
        train_f1 = f1_score(y, y_pred, zero_division=0)
        
        print("\n" + "="*50)
        print("CURRENT MODEL METRICS (Evaluated on all available data)")
        print("="*50)
        print(f"Accuracy:  {train_acc * 100:.2f}%")
        print(f"Precision: {train_prec * 100:.2f}%")
        print(f"Recall:    {train_rec * 100:.2f}%")
        print(f"F1-Score:  {train_f1 * 100:.2f}%")
        
        # 2. Perform 5-Fold Cross-Validation for generalized performance
        logging.info("\nPerforming 5-Fold Cross-Validation to estimate real-world accuracy...")
        
        from sklearn.linear_model import LogisticRegression
        from sklearn.calibration import CalibratedClassifierCV
        from config import CALIBRATION_METHOD
        
        base_clf = LogisticRegression(C=1.0, max_iter=1000, solver="lbfgs", random_state=42)
        clf = CalibratedClassifierCV(base_clf, method=CALIBRATION_METHOD, cv=3)
        
        # Determine number of splits based on data size (min 2, max 5)
        n_splits = min(5, len(np.unique(y)) * min(np.bincount(y))) 
        if n_splits < 2:
            print("\nCannot perform cross-validation: Not enough samples for both classes (Safe vs Conflict).")
            return
            
        cv_strategy = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        
        scoring = ['accuracy', 'precision', 'recall', 'f1']
        cv_results = cross_validate(clf, X, y, cv=cv_strategy, scoring=scoring)
        
        print("\n" + "="*50)
        print(f"CROSS-VALIDATION METRICS ({n_splits}-Fold)")
        print("="*50)
        print(f"Average Accuracy:  {np.mean(cv_results['test_accuracy']) * 100:.2f}% (+/- {np.std(cv_results['test_accuracy']) * 100:.2f}%)")
        print(f"Average Precision: {np.mean(cv_results['test_precision']) * 100:.2f}%")
        print(f"Average Recall:    {np.mean(cv_results['test_recall']) * 100:.2f}%")
        print(f"Average F1-Score:  {np.mean(cv_results['test_f1']) * 100:.2f}%")
        print("="*50 + "\n")

    finally:
        db.close()

if __name__ == "__main__":
    import warnings
    warnings.filterwarnings('ignore')
    evaluate_model_accuracy()
