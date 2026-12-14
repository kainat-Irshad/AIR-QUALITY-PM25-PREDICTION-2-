import streamlit as st
import joblib
import pandas as pd

st.set_page_config(page_title="PM2.5 Predictor", layout="wide")

@st.cache_resource
def load_model():
    return joblib.load("models/model.pkl")  # use your real model filename

model = load_model()

st.title("Air Quality PM2.5 Prediction")

temp = st.number_input("Temperature", value=25.0)
humidity = st.number_input("Humidity", value=50.0)
# ...add the other input features your model needs

if st.button("Predict"):
    X = pd.DataFrame([[temp, humidity]], columns=["temp", "humidity"])
    st.metric("Predicted PM2.5", f"{model.predict(X)[0]:.1f} µg/m³")
