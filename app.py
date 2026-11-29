import streamlit as st
from fastapi import FastAPI

streamlit_app = st.App("streamlit_app.py")
app = FastAPI(lifespan=streamlit_app.lifespan())
app.mount("/", streamlit_app)
