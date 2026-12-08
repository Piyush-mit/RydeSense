conda activate price-pred
cd C:\System\project\TripEstimator\ml-service
uvicorn main:app --host 127.0.0.1 --port 8000 --reload