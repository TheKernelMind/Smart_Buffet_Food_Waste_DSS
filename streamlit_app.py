"""Entry point: streamlit run streamlit_app.py"""
from dataclasses import dataclass
import logging
import streamlit as st
from core.constants import MODEL_PATH, DB_PATH, REFERENCE_CSV
from core.repository import PredictionRepository
from core.features import FeatureBuilder
from core.validator import InputValidator
from core.predictor import FoodWastePredictor
from core.recommendations import RecommendationEngine
from core.service import PredictionService
from core.analytics import AnalyticsService
from core.reports import ReportGenerator
from app_pages import dashboard, prediction, recommendations, analytics_reports

st.set_page_config(page_title="Smart Buffet | Food Waste DSS", page_icon="🍽️", layout="wide")
st.markdown("""
<style>
  .block-container { padding-top: 1.8rem; max-width: 1350px; }
  [data-testid="stMetric"] { background: rgba(120,120,120,0.06); padding: 1rem; border-radius: 12px; }
  [data-testid="stSidebar"] { border-right: 1px solid rgba(125,125,125,.15); }
  [data-testid="stAppDeployButton"], [data-testid="stMainMenu"], #MainMenu { display: none !important; }
  h1 { font-size: 2rem !important; }
</style>
""", unsafe_allow_html=True)


@dataclass
class AppContext:
    repository: PredictionRepository
    feature_builder: FeatureBuilder
    predictor: FoodWastePredictor
    service: PredictionService
    analytics: AnalyticsService
    reporter: ReportGenerator


@st.cache_resource(show_spinner="Loading application...")
def create_context() -> AppContext:
    repository = PredictionRepository(DB_PATH)
    builder = FeatureBuilder(repository, REFERENCE_CSV)
    validator = InputValidator(builder.valid_foods)
    predictor = FoodWastePredictor(MODEL_PATH)
    recommender = RecommendationEngine()
    service = PredictionService(validator, builder, predictor, recommender, repository)
    analytics = AnalyticsService(repository)
    return AppContext(repository, builder, predictor, service, analytics, ReportGenerator(analytics))


st.sidebar.title("🍽️ Smart Buffet")
st.sidebar.caption("Food Waste Decision Support System")
page = st.sidebar.radio("Navigate", [
    "Dashboard", "Waste Prediction", "Recommendations", "Analytics & Reports"
], label_visibility="collapsed")
st.sidebar.divider()
st.sidebar.caption("Prototype - trained on simulated data")
try:
    context = create_context()
except Exception as error:
    st.error("The application could not load the model or its data. Check the setup instructions and dependency versions.")
    logging.exception("Application initialization failed")
    st.stop()

if context.predictor.version_warnings:
    st.warning("Model compatibility warning: use the original training environment. Results are for testing only.")

pages = {
    "Dashboard": dashboard.render,
    "Waste Prediction": prediction.render,
    "Recommendations": recommendations.render,
    "Analytics & Reports": analytics_reports.render,
}
pages[page](context)
