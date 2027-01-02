import streamlit as st
from sqlalchemy import create_engine, text
import pandas as pd

@st.cache_resource
def get_engine():
    db_url = st.secrets["DATABASE_URL"]
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)
    return create_engine(db_url, pool_pre_ping=True)

def run_query(query, params=None):
    engine = get_engine()
    with engine.connect() as conn:
        return pd.read_sql(text(query), conn, params=params)

def execute_query(query, params=None):
    engine = get_engine()
    with engine.begin() as conn:
        result = conn.execute(text(query), params or {})
        return result
