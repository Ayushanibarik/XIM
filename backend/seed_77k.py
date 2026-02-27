import json
import os
import sys
from datetime import datetime
from sqlalchemy.orm import Session

# Ensure we're in the right directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db.database import SessionLocal, init_db
from db.models import RegisteredTitle
from core.normalizer import normalize_title

def load_data():
    db: Session = SessionLocal()
    
    with open('data/prgi_scraped.json', 'r', encoding='utf-8') as f:
        titles = json.load(f)
        
    print(f"Loaded {len(titles)} titles from JSON.")
    
    # We will do bulk inserts for speed
    batch_size = 5000
    objects = []
    
    print("Emptying existing pure-seed registered titles to avoid duplicates...")
    # Optionally, we can delete existing ones or just keep them. We'll keep them but ignore exact duplicates.
    # To be safe, let's just insert all and rely on the DB. 
    # Actually, normalized_title is NOT unique in the schema, but we should avoid inserting completely identical ones if script is run twice.
    # Let's just clear the table for a pristine 77k dataset:
    db.query(RegisteredTitle).delete()
    db.commit()
    
    print("Normalizing and preparing objects...")
    count = 0
    for item in titles:
        raw_title = item.get("title", "")
        if not raw_title:
            continue
            
        try:
            norm_title = normalize_title(raw_title)
        except Exception:
            norm_title = raw_title.lower().strip()
            
        rt = RegisteredTitle(
            title=raw_title,
            normalized_title=norm_title,
            language=item.get("language", ""),
            script_type="Unknown",
            periodicity=item.get("periodicity", ""),
            state=item.get("state", ""),
            registration_number=item.get("registration_number", ""),
            title_status=item.get("status", "registered"),
            registration_date=datetime(2024, 1, 1), # Default fallback
            normalization_confidence=1.0,
            duplicate_probability=0.0,
            embedding_reliability=1.0,
            quality_score=1.0
        )
        objects.append(rt)
        count += 1
        
        if count % batch_size == 0:
            db.bulk_save_objects(objects)
            db.commit()
            print(f"Inserted {count}...")
            objects = []
            
    if objects:
        db.bulk_save_objects(objects)
        db.commit()
        print(f"Inserted final batch up to {count}.")
        
    print("Database seeding with 77k titles complete.")
    db.close()

if __name__ == "__main__":
    init_db()
    load_data()
