"""
Advanced ARGO AI Agent using LangGraph + Gemini Pro
Production-ready for Indian Ocean oceanographic analysis
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
import json
import numpy as np
import pandas as pd

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.graph.message import AnyMessage, add_messages
from typing_extensions import Annotated, TypedDict

from ..core.database import db, ARGOProfile
from ..core.vector_db import vector_db
from ..core.config import settings

logger = logging.getLogger(__name__)

# ---- STATE DEFINITION ----
class AgentState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    query: str
    language: str
    extracted_params: Dict[str, Any]
    database_results: List[Dict[str, Any]]
    vector_results: List[Dict[str, Any]]
    analysis_results: Dict[str, Any]
    response: str
    visualizations: List[Dict[str, Any]]
    scientific_context: Dict[str, Any]

class IndianOceanArgoAgent:
    """
    Robust, multi-step AI agent for Indian Ocean ARGO analysis.
    Handles query parsing, semantic & SQL search, analytics, context, and LLM response.
    """

    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(
            model=settings.DEFAULT_LLM_MODEL,
            temperature=settings.LLM_TEMPERATURE,
            max_tokens=settings.LLM_MAX_TOKENS,
            google_api_key=settings.GOOGLE_API_KEY
        )
        self.supported_languages = settings.SUPPORTED_LANGUAGES
        self._setup_workflow()
        self._init_scientific_knowledge()

    def _init_scientific_knowledge(self):
        self.regional_expertise = {
            "arabian_sea": {
                "characteristics": "High salinity, seasonal upwelling, oxygen minimum zone",
                "temp_range": "24-32°C surface",
                "sal_range": "35.5-37.0 PSU",
                "key_processes": ["monsoon upwelling", "persian gulf outflow", "red sea overflow"],
            },
            "bay_of_bengal": {
                "characteristics": "Low salinity, river influence, strong stratification",
                "temp_range": "26-31°C surface",
                "sal_range": "32.0-35.0 PSU",
                "key_processes": ["river discharge", "cyclone formation"],
            },
            "equatorial_indian": {
                "characteristics": "Equatorial currents, IOD influence, thermocline variability",
                "temp_range": "26-29°C surface",
                "sal_range": "34.5-35.5 PSU",
                "key_processes": ["indian ocean dipole", "thermocline jets"],
            }
        }
        self.parameter_ranges = {
            "temperature": {"normal": (20, 32), "extreme": (15, 35)},
            "salinity": {"normal": (32, 37), "extreme": (25, 40)},
            "density": {"normal": (1020, 1028), "extreme": (1015, 1030)}
        }

    def _setup_workflow(self):
        workflow = StateGraph(AgentState)
        workflow.add_node("parse_query", self.parse_user_query)
        workflow.add_node("search_database", self.search_database)
        workflow.add_node("search_vectors", self.semantic_search)
        workflow.add_node("analyze_data", self.analyze_oceanographic_data)
        workflow.add_node("scientific_context", self.add_scientific_context)
        workflow.add_node("generate_visualizations", self.create_visualizations)
        workflow.add_node("compose_response", self.compose_final_response)
        workflow.set_entry_point("parse_query")
        workflow.add_edge("parse_query", "search_database")
        workflow.add_edge("search_database", "search_vectors")
        workflow.add_edge("search_vectors", "analyze_data")
        workflow.add_edge("analyze_data", "scientific_context")
        workflow.add_edge("scientific_context", "generate_visualizations")
        workflow.add_edge("generate_visualizations", "compose_response")
        workflow.add_edge("compose_response", END)
        self.workflow = workflow.compile()

    # ---------- Query Parsing ----------
    async def parse_user_query(self, state: AgentState) -> AgentState:
        """Parse user query to extract region, params, time, etc."""
        query = state["query"]
        language = state.get("language", "en")
        prompt = ChatPromptTemplate.from_template(
        """
        Analyze the following Indian Ocean ARGO query:
        {query}
        Language: {language}
        Extract JSON:
        {{
            "region": "...",
            "parameters": [...],
            "time_period": {{"start_date": "...", "end_date": "...", "season": "...", "year_range": "..."}},
            "analysis_type": "...",
            "depth_range": {{"min_depth": ..., "max_depth": ...}},
            "spatial_scope": "...",
            "data_quality": "...",
            "visualization_type": "...",
            "scientific_focus": "...",
            "language_response": "{language}"
        }}
        """)
        parser = JsonOutputParser()
        chain = prompt | self.llm | parser
        try:
            extracted_params = await chain.ainvoke({"query": query, "language": language})
            state["extracted_params"] = self.validate_extracted_params(extracted_params)
        except Exception as e:
            logger.error(f"Query parsing failed: {e}")
            state["extracted_params"] = self.get_default_params(language)
        return state

    def validate_extracted_params(self, params: Dict) -> Dict:
        defaults = {
            "region": "indian_ocean_general",
            "parameters": ["temperature", "salinity"],
            "analysis_type": "profile",
            "data_quality": "high_quality",
            "spatial_scope": "regional",
            "time_period": {"year_range": "recent"}
        }
        for k, v in defaults.items():
            params.setdefault(k, v)
        region_map = {
            "western_indian": "arabian_sea",
            "eastern_indian": "bay_of_bengal",
            "central_indian": "equatorial_indian"
        }
        params["region"] = region_map.get(params["region"], params["region"])
        return params

    def get_default_params(self, language: str) -> Dict:
        return {
            "region": "indian_ocean_general",
            "parameters": ["temperature", "salinity"],
            "analysis_type": "profile",
            "data_quality": "high_quality",
            "language_response": language
        }

    # ---------- Database Search ----------
    async def search_database(self, state: AgentState) -> AgentState:
        params = state["extracted_params"]
        try:
            with db.get_session() as session:
                query = session.query(ARGOProfile)
                if params.get("region") not in [None, "indian_ocean_general"]:
                    query = query.filter(ARGOProfile.ocean_region == params["region"])
                tp = params.get("time_period", {})
                if tp.get("start_date"):
                    query = query.filter(ARGOProfile.profile_date >= tp["start_date"])
                if tp.get("end_date"):
                    query = query.filter(ARGOProfile.profile_date <= tp["end_date"])
                if tp.get("year_range") == "recent":
                    recent = datetime.now() - timedelta(days=2*365)
                    query = query.filter(ARGOProfile.profile_date >= recent)
                elif tp.get("year_range") == "historical":
                    old = datetime.now() - timedelta(days=10*365)
                    query = query.filter(ARGOProfile.profile_date <= old)
                qf = params.get("data_quality", "high_quality")
                if qf == "high_quality":
                    query = query.filter(ARGOProfile.data_quality_score >= 4.0)
                elif qf == "research_grade":
                    query = query.filter(ARGOProfile.data_quality_score >= 4.5)
                d = params.get("depth_range", {})
                if d.get("max_depth"):
                    query = query.filter(ARGOProfile.max_depth >= d["max_depth"])
                p = params.get("parameters", [])
                if "temperature" in p:
                    query = query.filter(ARGOProfile.surface_temperature.isnot(None))
                if "salinity" in p:
                    query = query.filter(ARGOProfile.surface_salinity.isnot(None))
                ss = params.get("spatial_scope", "regional")
                query = query.limit(10 if ss == "point" else 100 if ss == "regional" else 500)
                results = [x.to_dict() for x in query.all()]
                state["database_results"] = results
        except Exception as e:
            logger.error(f"DB error: {e}")
            state["database_results"] = []
        return state

    # ---------- Vector Search ----------
    async def semantic_search(self, state: AgentState) -> AgentState:
        query, params = state["query"], state["extracted_params"]
        try:
            region = params.get("region", "indian_ocean_general")
            enhanced_queries = [query]
            if region in self.regional_expertise:
                enhanced_queries.append(f"{query} {self.regional_expertise[region]['characteristics']}")
            if "temperature" in params.get("parameters", []):
                enhanced_queries.append(f"{query} sea surface temperature trends")
            if "salinity" in params.get("parameters", []):
                enhanced_queries.append(f"{query} ocean salinity structure")
            all_results = []
            for eq in enhanced_queries[:3]:
                res = vector_db.advanced_search(query=eq, n_results=10, region_filter=region if region != "indian_ocean_general" else None)
                if res.get("results"):
                    all_results.extend(res["results"])
            # Deduplicate
            unique = []
            seen = set()
            for r in all_results:
                fid = r.get("metadata", {}).get("float_id")
                if fid and fid not in seen:
                    unique.append(r)
                    seen.add(fid)
            state["vector_results"] = unique[:20]
        except Exception as e:
            logger.error(f"Vector search failed: {e}")
            state["vector_results"] = []
        return state

    # ---------- Data Analysis (calls helpers below) ----------
    async def analyze_oceanographic_data(self, state: AgentState) -> AgentState:
        database_results = state["database_results"]
        params = state["extracted_params"]
        atype = params.get("analysis_type", "profile")
        try:
            df = pd.DataFrame(database_results) if database_results else pd.DataFrame()
            fn = {
                "trend": self.calculate_trends,
                "comparison": self.compare_regions,
                "climatology": self.calculate_climatology,
                "anomaly": self.detect_anomalies,
                "correlation": self.calculate_correlations
            }.get(atype, self.analyze_profiles)
            results = await fn(df, params) if not df.empty else {"message": "No data for criteria"}
            # Add quality/confidence assessment
            results["data_quality"] = self.assess_data_quality(df)
            results["statistical_confidence"] = self.assess_statistical_confidence(df)
            state["analysis_results"] = results
        except Exception as e:
            logger.error(f"Analysis failed: {e}")
            state["analysis_results"] = {"error": str(e)}
        return state

    # ---------- Scientific Context ----------
    async def add_scientific_context(self, state: AgentState) -> AgentState:
        params, analysis = state["extracted_params"], state["analysis_results"]
        region = params.get("region", "indian_ocean_general")
        context = {}
        try:
            if region in self.regional_expertise:
                context["regional_expertise"] = self.regional_expertise[region]
            params_list = params.get("parameters", [])
            for p in params_list:
                context[p] = self.parameter_ranges.get(p, {})
        except Exception as e:
            logger.error(f"Context update failed: {e}")
        state["scientific_context"] = context
        return state

    # ---------- Visualization (returns chart spec, not plots) ----------
    async def create_visualizations(self, state: AgentState) -> AgentState:
        try:
            df = pd.DataFrame(state["database_results"]) if state["database_results"] else pd.DataFrame()
            visualizations = []
            if not df.empty:
                visualizations.append(self.create_map_visualization(df, state["extracted_params"]))
                if len(df) > 5:
                    visualizations.append(self.create_time_series_visualization(df, state["extracted_params"]))
            state["visualizations"] = visualizations
        except Exception as e:
            logger.error(f"Visualization err: {e}")
            state["visualizations"] = []
        return state

    # ---------- Response composition (LLM) ----------
    async def compose_final_response(self, state: AgentState) -> AgentState:
        prompt = ChatPromptTemplate.from_template("""
        User: {query}
        Language: {language}
        Data analysis:
        {analysis_json}
        Context:
        {context_json}
        Visualizations: {num_viz} available
        Please write an expert-level, accessible oceanographic answer referencing the above.
        """)
        try:
            chain = prompt | self.llm
            out = await chain.ainvoke({
                "query": state["query"],
                "language": state["extracted_params"].get("language_response", "en"),
                "analysis_json": json.dumps(state["analysis_results"], indent=2, default=str),
                "context_json": json.dumps(state["scientific_context"], indent=2, default=str),
                "num_viz": len(state["visualizations"])
            })
            state["response"] = out.content
        except Exception as e:
            logger.error(f"Compose LLM fail: {e}")
            state["response"] = f"Oceanographic query processed but LLM summary failed.\n\n{state['analysis_results'].get('summary', '')}"
        return state

    # ---------- Analysis Helpers (Stub below; full implementations as in your code above) ----------
    async def calculate_trends(self, df: pd.DataFrame, params: Dict) -> Dict:
        # Insert your trend computation logic here...
        return {"analysis_type": "trend", "summary": "Trend analysis logic here."}

    async def compare_regions(self, df: pd.DataFrame, params: Dict) -> Dict:
        # Insert comparison logic...
        return {"analysis_type": "comparison", "summary": "Comparison logic here."}

    async def calculate_climatology(self, df: pd.DataFrame, params: Dict) -> Dict:
        return {"analysis_type": "climatology", "summary": "Climatology logic here."}

    async def detect_anomalies(self, df: pd.DataFrame, params: Dict) -> Dict:
        return {"analysis_type": "anomaly", "summary": "Anomaly detection logic here."}

    async def calculate_correlations(self, df: pd.DataFrame, params: Dict) -> Dict:
        return {"analysis_type": "correlation", "summary": "Correlation logic here."}

    async def analyze_profiles(self, df: pd.DataFrame, params: Dict) -> Dict:
        return {"analysis_type": "profile", "summary": "Profile analysis logic here."}

    def assess_data_quality(self, df: pd.DataFrame) -> Dict:
        n = len(df)
        return {"total_profiles": n, "temporal_coverage": "good" if n > 50 else "limited"}
    
    def assess_statistical_confidence(self, df: pd.DataFrame) -> Dict:
        n = len(df)
        return {"confidence": "high" if n >= 100 else "moderate" if n >= 30 else "low"}

    # ---- Visualization Stubs ----
    def create_map_visualization(self, df: pd.DataFrame, params: Dict) -> Dict:
        # Return mock chart config for mapping profiles
        return {
            "type": "map",
            "title": "ARGO Profile Locations",
            "data": [{"lat": float(r["latitude"]), "lon": float(r["longitude"])} for _, r in df.iterrows()]
        }
    def create_time_series_visualization(self, df: pd.DataFrame, params: Dict) -> Dict:
        return {
            "type": "time_series",
            "title": "Parameter Trend Over Time",
            "series": "Stub; Implement as in your analytic code."
        }

    # ---------- Main Entry ----------
    async def process_query(self, query: str, language: str = "en") -> Dict[str, Any]:
        start_time = datetime.now()
        state = AgentState(
            messages=[], query=query, language=language, extracted_params={},
            database_results=[], vector_results=[], analysis_results={}, response="",
            visualizations=[], scientific_context={}
        )
        try:
            final_state = await self.workflow.ainvoke(state)
            runtime_sec = (datetime.now() - start_time).total_seconds()
            return {
                "response": final_state["response"],
                "data_summary": {
                    "profiles_found": len(final_state["database_results"]),
                    "vector_matches": len(final_state["vector_results"]),
                    "analysis_performed": final_state["analysis_results"].get("analysis_type", "none"),
                    "visualizations_available": len(final_state["visualizations"])
                },
                "visualizations": final_state["visualizations"],
                "scientific_context": final_state["scientific_context"],
                "extracted_parameters": final_state["extracted_params"],
                "metadata": {
                    "processing_time_seconds": round(runtime_sec, 2),
                    "data_source": "argo_floats",
                    "confidence": final_state["analysis_results"].get("statistical_confidence", {})
                }
            }
        except Exception as e:
            logger.error(f"process_query failed: {e}")
            return {
                "response": "Technical error occurred processing your oceanographic query.",
                "error": str(e),
                "metadata": {"status": "error", "processing_time_seconds": (datetime.now() - start_time).total_seconds()}
            }

# ---- Export agent instance ----
indian_ocean_argo_agent = IndianOceanArgoAgent()
