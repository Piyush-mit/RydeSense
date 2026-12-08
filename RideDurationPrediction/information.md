The problem consumers face
Imagine someone visiting New York City who wants to travel from Times Square to JFK Airport.

Before starting the journey, they might have several questions:
- How much will this trip cost?
- How long will it take?
- Will travelling during rush hour increase the fare?
- Are there additional tolls or surcharges?
- Is the quoted fare reasonable?
Without historical information or an estimation tool, customers may have little idea what to expect.

So we could implement this for multiple cities , this would help tourists or visitors efficiently plan their travel
Also this could be given to the local government which could help them boost tourism

so we will be implementing all 3 parts Prediction , explanation and comparison of fares if customer leaves at some other time

since the owner of dataset has implemented pickup density prediction already we could add that later in our project

Rate code 1 dominates the dataset. Rate codes 2–5 have distinct fare distributions, so rate code should be an input feature if it is known or selected before the trip.
  ratecodeid
    1: 11,891,796
    2: 255,875
    5: 36,915
    3: 20,849
    4: 5,077
    6: 111

1. Trip Duration Prediction Model
    We will calculate the Estimated geographical distance from the trip_distance using the Haversine formula.
    Dataset     split	Period	      Sample size
    Training	  January–February	    500,000
    Validation	March 1–15	          100,000
    Testing	    March 16–31	          100,000

    Models included
    1. Linear Regression
    2. Random Forest
    3. XGBoost
    4. LightGBM
    5. CatBoost
    Graph-based comparisons
    The notebook generates separate comparison charts for:
    - MAE
    - MSE
    - RMSE
    - R²
Train on np.log1p(trip_duration_minutes) (and invert with np.expm1()). This prevents 3–4 hour outliers from dominating the loss function and aligns with RMSLE.

train on Jan + Feb (~22M rows) and validate on March (~11M rows), or hold out the last 2 weeks of March.

2. Fare Prediction Model


