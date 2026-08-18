import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score
import json

def generate_dummy_data(n_samples=2000):
    """
    Generates dummy time-series data representing machine telemetry.
    """
    # Simulate continuous features
    temperature = np.random.normal(loc=80.0, scale=10.0, size=n_samples)
    spindle_speed = np.random.normal(loc=1500.0, scale=200.0, size=n_samples)
    vibration = np.random.normal(loc=2.0, scale=1.0, size=n_samples)
    pressure = np.random.normal(loc=30.0, scale=5.0, size=n_samples)
    humidity = np.random.normal(loc=45.0, scale=15.0, size=n_samples)
    motor_current = np.random.normal(loc=12.0, scale=2.5, size=n_samples)
    coolant_flow = np.random.normal(loc=5.0, scale=1.2, size=n_samples)
    
    data = pd.DataFrame({
        'temperature': temperature,
        'spindle_speed': spindle_speed,
        'vibration': vibration,
        'pressure': pressure,
        'humidity': humidity,
        'motor_current': motor_current,
        'coolant_flow': coolant_flow
    })
    
    # Simulate defect logic: Defects triggered by multiple factors to make feature importance interesting
    probabilities = np.where(
        ((data['temperature'] > 90) & (data['vibration'] > 3.0)) |
        ((data['motor_current'] > 15.0) & (data['coolant_flow'] < 4.0)),
        0.95,  # 95% chance of defect if condition met
        0.05   # 5% baseline chance of defect
    )
    
    data['defect'] = np.random.binomial(1, probabilities)
    return data

def train_model(data):
    """
    Trains a Random Forest Classifier to predict defects based on telemetry data.
    """
    features = ['temperature', 'spindle_speed', 'vibration', 'pressure', 'humidity', 'motor_current', 'coolant_flow']
    X = data[features]
    y = data['defect']
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Added class_weight='balanced' so the model doesn't just predict 0 all the time
    model = RandomForestClassifier(n_estimators=100, max_depth=6, min_samples_leaf=3, class_weight='balanced', random_state=42)
    
    print("Training Random Forest Classifier...")
    model.fit(X_train, y_train)
    
    print("Evaluating model...")
    y_pred = model.predict(X_test)
    
    print("\n--- Evaluation Metrics ---")
    print("Model Accuracy:", accuracy_score(y_test, y_pred))
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, target_names=['Pass (0)', 'Defect (1)']))
    
    # Extract feature importance
    importance = {f: float(imp) for f, imp in zip(features, model.feature_importances_)}
    
    return model, importance

if __name__ == "__main__":
    import joblib
    import os

    print("Generating simulated manufacturing telemetry data...")
    dataset = generate_dummy_data(n_samples=5000)
    
    print("\nClass distribution:")
    print(dataset['defect'].value_counts())
    
    trained_model, feature_importance = train_model(dataset)
    
    base_dir = os.path.dirname(__file__)
    # Save the model
    model_path = os.path.join(base_dir, 'random_forest_model.pkl')
    joblib.dump(trained_model, model_path)
    print(f"\nModel saved to {model_path}.")
    
    # Save feature importance
    importance_path = os.path.join(base_dir, 'feature_importance.json')
    with open(importance_path, 'w') as f:
        json.dump(feature_importance, f, indent=4)
    print(f"Feature importance saved to {importance_path}.")
