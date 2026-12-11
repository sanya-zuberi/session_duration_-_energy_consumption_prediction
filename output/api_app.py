
import os
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from predictor import EVPredictor

app = FastAPI(title='EV session prediction API (mockup)', version=EVPredictor.VERSION)
predictor = EVPredictor(os.environ.get('MODEL_DIR', '.'))

class SessionRequest(BaseModel):
    charger_id: str
    start_time: str
    user_type: str
    payment_method: str
    customer_id: Optional[str] = None
    price_per_kwh: Optional[float] = None

@app.get('/health')
def health():
    return {'status': 'ok', 'model_version': EVPredictor.VERSION}

@app.post('/predict')
def predict(req: SessionRequest):
    try:
        return predictor.predict(req.dict())
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

# Run locally:  MODEL_DIR=. uvicorn api_app:app --reload
# Then POST a JSON request to http://127.0.0.1:8000/predict
