import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_squared_error, r2_score
import joblib
import django

# Setup Django environment
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'housing_platform.settings')
django.setup()

from housing.models import House

def train_prediction_model():
    print("Fetching data...")
    queryset = House.objects.all().values('region', 'size', 'year_built', 'total_price')
    df = pd.DataFrame(list(queryset))
    
    # Preprocessing
    df['year_built'] = pd.to_numeric(df['year_built'], errors='coerce').fillna(2000)
    
    X = df[['region', 'size', 'year_built']]
    y = df['total_price']
    
    print("Training model...")
    # Pipeline: Encode 'region', Pass through 'size' and 'year_built'
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), ['region']),
            ('num', 'passthrough', ['size', 'year_built'])
        ]
    )
    
    model = Pipeline(steps=[
        ('preprocessor', preprocessor),
        ('regressor', LinearRegression())
    ])
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model.fit(X_train, y_train)
    
    y_pred = model.predict(X_test)
    mse = mean_squared_error(y_test, y_pred)
    r2 = r2_score(y_test, y_pred)
    
    print(f"Model Trained. MSE: {mse:.2f}, R2: {r2:.2f}")
    
    # Save model
    model_path = os.path.join(os.path.dirname(__file__), 'house_price_model.pkl')
    joblib.dump(model, model_path)
    print(f"Model saved to {model_path}")

if __name__ == "__main__":
    train_prediction_model()
